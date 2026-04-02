"""
RefAMU RabbitMQ Consumer Service
=================================
Listens for data query requests via RabbitMQ and replies with
referential data from the PostgreSQL database.

Topology: 3-lane Topic Exchange (fast / normal / bulk)
  - fast_q   (prefetch=20) : single lookups, distinct values
  - normal_q (prefetch=10) : paginated lists, search, stats
  - bulk_q   (prefetch=2)  : large exports

Usage:
    python consumer_service.py
"""

import asyncio
import json
import logging
import os
import signal
import sys
import urllib.parse
from datetime import datetime, timezone
from functools import partial

import aio_pika
from aiohttp import web
from dotenv import load_dotenv

# Ensure parent dir is on path for app imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from consumer_config import ConsumerConfig
from data_provider import DataProvider
from publisher_service import RabbitMQPublisherService
from request_handler import RequestHandler
from subscriber_registry import SubscriberRegistry

load_dotenv()

logger = logging.getLogger(__name__)


class RabbitMQConsumerService:
    """
    Async consumer with 3-lane topology.

    Each lane gets its own AMQP channel with independent prefetch,
    so a slow bulk export never blocks a fast lookup.
    """

    def __init__(self, config: ConsumerConfig):
        self.config = config
        self._build_rabbitmq_url()

        # AMQP state
        self.connection = None
        self.channels = {}   # lane_name -> channel
        self.queues = {}     # lane_name -> queue

        # Components
        self.publisher = RabbitMQPublisherService()
        self.data_provider = DataProvider(
            database_url=config.DATABASE_URL,
            pool_size=config.DB_THREAD_POOL_SIZE,
        )
        self.request_handler = RequestHandler(self.data_provider)
        self.subscriber_registry = SubscriberRegistry()

        # Metrics per lane
        self.metrics = {
            lane.name: {"processed": 0, "errors": 0}
            for lane in config.LANES
        }
        self.start_time = None

    def _build_rabbitmq_url(self):
        cfg = self.config
        if cfg.RABBITMQ_HOST:
            vhost = cfg.RABBITMQ_VHOST.strip("/")
            vhost_enc = urllib.parse.quote(vhost, safe="") if vhost else "%2F"
            self.rabbitmq_url = (
                f"amqp://{cfg.RABBITMQ_USER}:{cfg.RABBITMQ_PASSWORD}"
                f"@{cfg.RABBITMQ_HOST}:{cfg.RABBITMQ_PORT}/{vhost_enc}"
            )
        else:
            self.rabbitmq_url = cfg.RABBITMQ_URL

    async def start(self):
        """Initialize all components and start consuming."""
        logger.info("Initializing RefAMU consumer service...")

        # 1. Flask app for SQLAlchemy
        self.data_provider.initialize()
        self.subscriber_registry.set_app(self.data_provider._app)
        logger.info("Database provider ready")

        # 2. Connect to RabbitMQ for consuming
        safe_url = self.rabbitmq_url.split("@")[-1] if "@" in self.rabbitmq_url else self.rabbitmq_url
        logger.info(f"Connecting consumer to RabbitMQ at: {safe_url}")
        self.connection = await aio_pika.connect_robust(self.rabbitmq_url)

        # 3. Declare Topic Exchange (shared across all lanes)
        setup_channel = await self.connection.channel()
        exchange = await setup_channel.declare_exchange(
            self.config.EXCHANGE_NAME,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        await setup_channel.close()
        logger.info(f"Exchange '{self.config.EXCHANGE_NAME}' declared (TOPIC, durable)")

        # 4. Set up each lane with its own channel + queue + binding
        for lane in self.config.LANES:
            channel = await self.connection.channel()
            await channel.set_qos(prefetch_count=lane.prefetch)

            queue = await channel.declare_queue(lane.queue, durable=True)
            await queue.bind(self.config.EXCHANGE_NAME, routing_key=lane.binding)

            await queue.consume(partial(self._on_message, lane.name))

            self.channels[lane.name] = channel
            self.queues[lane.name] = queue

            logger.info(
                f"  Lane '{lane.name}': queue={lane.queue} "
                f"binding={lane.binding} prefetch={lane.prefetch}"
            )

        # 5. Connect publisher for sending replies
        await self.publisher.connect()
        logger.info("Reply publisher connected")

        self.start_time = datetime.now(timezone.utc)
        logger.info(
            f"Consumer service STARTED — listening on "
            f"exchange='{self.config.EXCHANGE_NAME}' with "
            f"{len(self.config.LANES)} lanes"
        )

    async def _on_message(self, lane: str, message: aio_pika.IncomingMessage):
        """Callback for each incoming message on any lane."""
        async with message.process():
            routing_key = message.routing_key or ""
            try:
                body = json.loads(message.body.decode())
                request_id = body.get("request_id", "unknown")
                reply_exchange = body.get("reply_exchange")

                logger.info(
                    f"[{lane}] Received {routing_key} | "
                    f"request_id={request_id} reply_to={reply_exchange}"
                )

                # Process request
                response = await self.request_handler.handle(routing_key, body)

                status = response.get("status", "error")

                # Log received request
                self._log(
                    direction="received",
                    exchange=self.config.EXCHANGE_NAME,
                    routing_key=routing_key,
                    entity_type=self._entity_from_rk(routing_key),
                    action=self._action_from_rk(routing_key),
                    source_instance=reply_exchange or "unknown",
                    status=status,
                    message_id=request_id,
                    payload_summary=f"{routing_key} from {reply_exchange}",
                    error_message=response.get("error") if status == "error" else None,
                )

                # Auto-register subscriber on successful response
                if reply_exchange and status == "success":
                    self._register_subscriber(reply_exchange, routing_key)

                # Publish response (skip for fire-and-forget upserts)
                action_type = self._action_from_rk(routing_key)
                if reply_exchange:
                    await self._publish_reply(response, reply_exchange, request_id)
                    self._log(
                        direction="sent",
                        exchange=reply_exchange,
                        routing_key=routing_key,
                        entity_type=self._entity_from_rk(routing_key),
                        action="reply",
                        destination=reply_exchange,
                        status="success",
                        message_id=request_id,
                        payload_summary=f"reply to {routing_key}",
                    )
                elif action_type == "upsert":
                    logger.info(
                        f"[{request_id}] Upsert completed (fire-and-forget): {status}"
                    )
                else:
                    logger.warning(
                        f"[{request_id}] No reply_exchange — response discarded"
                    )

                self.metrics[lane]["processed"] += 1

            except json.JSONDecodeError as e:
                logger.error(f"[{lane}] Invalid JSON on {routing_key}: {e}")
                self.metrics[lane]["errors"] += 1
            except Exception as e:
                logger.exception(f"[{lane}] Error processing {routing_key}: {e}")
                self.metrics[lane]["errors"] += 1

    @staticmethod
    def _entity_from_rk(routing_key: str) -> str:
        """Extract entity type from routing key like 'refamu.fast.acte.get'."""
        parts = routing_key.split(".")
        return parts[2] if len(parts) >= 3 else routing_key

    @staticmethod
    def _action_from_rk(routing_key: str) -> str:
        """Extract action from routing key like 'refamu.fast.acte.get'."""
        parts = routing_key.split(".")
        return parts[3] if len(parts) >= 4 else "unknown"

    def _log(self, **kwargs):
        """Persist a message log entry."""
        app = getattr(self.data_provider, '_app', None)
        if not app:
            return
        try:
            from message_logger import log_message
            log_message(app, **kwargs)
        except Exception as e:
            logger.debug(f"Message log skipped: {e}")

    def _register_subscriber(self, reply_exchange: str, routing_key: str):
        """Extract entity from routing key and register the client as subscriber."""
        from message_protocol import parse_routing_key

        parsed = parse_routing_key(routing_key)
        if not parsed:
            return
        _lane, entity, _action = parsed
        try:
            self.subscriber_registry.register(reply_exchange, entity)
        except Exception as e:
            logger.warning(f"Failed to register subscriber {reply_exchange}: {e}")

    async def _publish_reply(self, response: dict, exchange_name: str, request_id: str):
        """Publish response to the client's reply exchange."""
        try:
            # The publisher's publish_to_exchanges will declare the exchange
            # if it doesn't exist yet (FANOUT, durable)
            result = await self.publisher.publish_to_exchanges(
                response, [exchange_name]
            )
            if result["success"]:
                logger.info(
                    f"[{request_id}] Reply published to '{exchange_name}'"
                )
            else:
                logger.error(
                    f"[{request_id}] Failed to publish reply to "
                    f"'{exchange_name}': {result['errors']}"
                )
        except Exception as e:
            logger.exception(
                f"[{request_id}] Error publishing reply to '{exchange_name}': {e}"
            )

    async def stop(self):
        """Graceful shutdown."""
        logger.info("Shutting down consumer service...")
        for lane_name, queue in self.queues.items():
            try:
                await queue.cancel("")
            except Exception:
                pass
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
        await self.publisher.close()
        self.data_provider.shutdown()
        logger.info("Consumer service stopped")

    def get_health(self) -> dict:
        connected = self.connection is not None and not self.connection.is_closed
        total_processed = sum(m["processed"] for m in self.metrics.values())
        total_errors = sum(m["errors"] for m in self.metrics.values())
        uptime = (
            (datetime.now(timezone.utc) - self.start_time).total_seconds()
            if self.start_time else 0
        )
        return {
            "status": "healthy" if connected else "unhealthy",
            "service": "refamu_consumer",
            "rabbitmq_connected": connected,
            "exchange": self.config.EXCHANGE_NAME,
            "lanes": {
                lane.name: {
                    "queue": lane.queue,
                    "prefetch": lane.prefetch,
                    "processed": self.metrics[lane.name]["processed"],
                    "errors": self.metrics[lane.name]["errors"],
                }
                for lane in self.config.LANES
            },
            "total_processed": total_processed,
            "total_errors": total_errors,
            "uptime_seconds": round(uptime, 1),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# -----------------------------------------------------------------------
# Health check HTTP server
# -----------------------------------------------------------------------

class ConsumerHealthAPI:
    """Lightweight aiohttp health + metrics server."""

    def __init__(self, consumer: RabbitMQConsumerService):
        self.consumer = consumer
        self.app = web.Application()
        self.app.router.add_get("/health", self.handle_health)
        self.app.router.add_get("/metrics", self.handle_metrics)

    async def handle_health(self, request):
        health = self.consumer.get_health()
        status = 200 if health["status"] == "healthy" else 503
        return web.json_response(health, status=status)

    async def handle_metrics(self, request):
        return web.json_response({
            "lanes": self.consumer.metrics,
            "total_processed": sum(
                m["processed"] for m in self.consumer.metrics.values()
            ),
            "total_errors": sum(
                m["errors"] for m in self.consumer.metrics.values()
            ),
        })


# -----------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------

async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    config = ConsumerConfig()
    consumer = RabbitMQConsumerService(config)

    await consumer.start()

    # Start health check HTTP server
    health_api = ConsumerHealthAPI(consumer)
    runner = web.AppRunner(health_api.app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.HEALTH_PORT)
    await site.start()
    logger.info(f"Health check running on port {config.HEALTH_PORT}")

    # Wait for shutdown signal
    loop = asyncio.get_event_loop()
    stop_event = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    await stop_event.wait()

    logger.info("Shutdown signal received...")
    await runner.cleanup()
    await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
