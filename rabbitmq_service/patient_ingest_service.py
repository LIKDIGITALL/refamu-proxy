"""
RefAMU Patient Ingest Service
===============================
Async RabbitMQ consumer that listens for patient data from CARDAMU instances
(TNS, CNSS, etc.) and upserts patients into the RefAMU database.

On successful ingestion, notifies downstream subscriber clients via the
existing notification system.

Topology: 2-lane Topic Exchange (ingest / bulk_ingest)
  - ingest_q      (prefetch=10) : single patient upsert/delete/compliance
  - bulk_ingest_q (prefetch=2)  : batch patient imports

Usage:
    python patient_ingest_service.py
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

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from patient_ingest_config import PatientIngestConfig
from patient_ingest_handler import PatientIngestHandler
from publisher_service import RabbitMQPublisherService
from subscriber_registry import SubscriberRegistry
from notification_service import NotificationService

load_dotenv()

logger = logging.getLogger(__name__)


class PatientIngestService:
    """
    Async consumer for patient data ingestion.

    Listens on a dedicated exchange (refamu.patient.ingest) with 2 lanes:
    - ingest: single patient operations (upsert/delete/compliance)
    - bulk_ingest: batch imports
    """

    def __init__(self, config: PatientIngestConfig):
        self.config = config
        self._build_rabbitmq_url()

        # AMQP state
        self.connection = None
        self.channels = {}
        self.queues = {}

        # Components
        self.handler = PatientIngestHandler(
            database_url=config.DATABASE_URL,
            pool_size=config.DB_THREAD_POOL_SIZE,
        )
        self.publisher = RabbitMQPublisherService()
        self.subscriber_registry = SubscriberRegistry()
        self.notification_service = None  # initialized after Flask app

        # Metrics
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
        logger.info("Initializing patient ingest service...")

        # 1. Flask app for SQLAlchemy
        self.handler.initialize()
        self.subscriber_registry.set_app(self.handler._app)
        self.notification_service = NotificationService(
            self.publisher, self.subscriber_registry, app=self.handler._app
        )
        logger.info("Database handler ready")

        # 2. Connect to RabbitMQ
        safe_url = (
            self.rabbitmq_url.split("@")[-1]
            if "@" in self.rabbitmq_url
            else self.rabbitmq_url
        )
        logger.info(f"Connecting to RabbitMQ at: {safe_url}")
        self.connection = await aio_pika.connect_robust(self.rabbitmq_url)

        # 3. Declare Topic Exchange
        setup_channel = await self.connection.channel()
        await setup_channel.declare_exchange(
            self.config.EXCHANGE_NAME,
            aio_pika.ExchangeType.TOPIC,
            durable=True,
        )
        await setup_channel.close()
        logger.info(
            f"Exchange '{self.config.EXCHANGE_NAME}' declared (TOPIC, durable)"
        )

        # 4. Set up each lane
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

        # 5. Connect publisher for ACK replies and notifications
        await self.publisher.connect()
        logger.info("Reply publisher connected")

        self.start_time = datetime.now(timezone.utc)
        logger.info(
            f"Patient ingest service STARTED — listening on "
            f"exchange='{self.config.EXCHANGE_NAME}' with "
            f"{len(self.config.LANES)} lanes"
        )

    async def _on_message(self, lane: str, message: aio_pika.IncomingMessage):
        """Process an incoming patient message."""
        async with message.process():
            routing_key = message.routing_key or ""
            try:
                body = json.loads(message.body.decode())
                message_id = body.get("message_id", "unknown")
                reply_exchange = body.get("reply_exchange")
                source_instance = body.get("source_instance", "unknown")

                logger.info(
                    f"[{lane}] Received {routing_key} | "
                    f"message_id={message_id} source={source_instance}"
                )

                # Process
                response = await self.handler.handle(routing_key, body)

                action = response.get("action", "unknown")
                amu = response.get("amu_number", "")
                status = response.get("status", "error")

                # Log received message
                self._log(
                    direction="received",
                    exchange=self.config.EXCHANGE_NAME,
                    routing_key=routing_key,
                    entity_type="patients",
                    action=action,
                    record_id=amu,
                    source_instance=source_instance,
                    status=status,
                    message_id=message_id,
                    payload_summary=f"patient.{action} amu={amu} from {source_instance}",
                    error_message=response.get("error") if status == "error" else None,
                )

                # Publish ACK to source if reply_exchange provided
                if reply_exchange:
                    await self._publish_reply(response, reply_exchange, message_id)

                # Notify downstream subscribers of the patient change
                if response.get("status") == "success":
                    await self._notify_subscribers(response)
                    await self._publish_to_bridge(response)
                    await self._publish_to_refdata(response)

                self.metrics[lane]["processed"] += 1

            except json.JSONDecodeError as e:
                logger.error(f"[{lane}] Invalid JSON on {routing_key}: {e}")
                self.metrics[lane]["errors"] += 1
            except Exception as e:
                logger.exception(f"[{lane}] Error processing {routing_key}: {e}")
                self.metrics[lane]["errors"] += 1

    async def _publish_reply(
        self, response: dict, exchange_name: str, message_id: str
    ):
        """Publish ACK/response to the source's reply exchange."""
        try:
            ack_message = {
                "message_id": message_id,
                "status": response.get("status", "success"),
                "action": response.get("action"),
                "amu_number": response.get("amu_number"),
                "patient_id": response.get("patient_id"),
                "source": "refamu",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            result = await self.publisher.publish_to_exchanges(
                ack_message, [exchange_name]
            )
            if result["success"]:
                logger.info(
                    f"[{message_id}] ACK published to '{exchange_name}'"
                )
            else:
                logger.error(
                    f"[{message_id}] Failed to publish ACK to "
                    f"'{exchange_name}': {result['errors']}"
                )
        except Exception as e:
            logger.exception(
                f"[{message_id}] Error publishing ACK to '{exchange_name}': {e}"
            )

    async def _notify_subscribers(self, response: dict):
        """Notify downstream subscribers of patient changes."""
        action = response.get("action", "updated")
        patient_data = response.get("patient")
        patient_id = response.get("patient_id")

        if not patient_id:
            return

        # Map handler action to notification action
        action_map = {
            "created": "create",
            "updated": "update",
            "deactivated": "delete",
            "compliance_updated": "update",
            "imported": "update",
        }
        notify_action = action_map.get(action, "update")

        try:
            await self.notification_service.notify(
                action=notify_action,
                entity_type="patients",
                record_id=patient_id,
                record_data=patient_data,
            )
        except Exception as e:
            logger.error(f"Failed to notify subscribers: {e}")

    async def _publish_to_bridge(self, response: dict):
        """Publish patient data to siamu.bridge TOPIC exchange.

        This ensures downstream Odoo prestataire instances receive
        patient updates via the bridge consumer (refdata.patient.synced).
        """
        if not self.config.BRIDGE_ENABLED:
            return

        action = response.get("action", "")
        patient_data = response.get("patient")
        patient_id = response.get("patient_id")
        patient_records = response.get("patients") or []

        # Only publish for create/update actions with patient data
        if not patient_data and not patient_records:
            return

        try:
            def _bridge_patient_record(data: dict, external_id):
                return {
                    'external_id': str(external_id),
                    'name': data.get('amu_number', ''),
                    'first_name': data.get('first_name', ''),
                    'last_name': data.get('last_name', ''),
                    'full_name': data.get('full_name', ''),
                    'birth_date': data.get('birth_date') or False,
                    'birth_place': data.get('birth_place', ''),
                    'sex': data.get('sex', ''),
                    'phone': data.get('phone', ''),
                    'email': data.get('email', ''),
                    'address': data.get('address', ''),
                    'region': data.get('region', ''),
                    'prefecture': data.get('prefecture', ''),
                    'commune': data.get('commune', ''),
                    'ville': data.get('ville', ''),
                    'quartier': data.get('quartier', ''),
                    'citizenship': data.get('citizenship', ''),
                    'card_number': data.get('card_number', ''),
                    'card_type': data.get('card_type', ''),
                    'insurance_number': data.get('insurance_number', ''),
                    'amu_profile': data.get('amu_profile', ''),
                    'profile': data.get('profile', ''),
                    'profile_code': data.get('profile_code', ''),
                    'branch': data.get('branch', ''),
                    'branch_code': data.get('branch_code', ''),
                    'member_type': data.get('member_type', ''),
                    'regime': data.get('regime', 'cnss'),
                    'is_tns': data.get('is_tns', False),
                    'state': data.get('state', ''),
                    'state_code': data.get('state_code', ''),
                    'active': data.get('active', True),
                    'is_deceased': data.get('is_deceased', False),
                    'is_compliant': data.get('is_compliant', False),
                    'eligibility_state': data.get('eligibility_state', ''),
                    'eligibility_block_reason': data.get('eligibility_block_reason', ''),
                    'eligibility_reason': data.get('eligibility_reason', ''),
                    'eligibility_checked_at': data.get('eligibility_checked_at') or False,
                    'deactivation_reason': data.get('deactivation_reason', ''),
                    'subscription_status': data.get('subscription_status', ''),
                    'subscription_end_date': data.get('subscription_end_date') or False,
                    'supplementary_status': data.get('supplementary_status', ''),
                    'main_insured_subscription_status': data.get('main_insured_subscription_status', ''),
                    'main_insured_subscription_end_date': data.get('main_insured_subscription_end_date') or False,
                    'main_insured_supplementary_status': data.get('main_insured_supplementary_status', ''),
                    'employer_number': data.get('employer_number', ''),
                    'employer_name': data.get('employer_name', ''),
                    'main_insured_name': data.get('main_insured_name', ''),
                    'main_insured_card_number': data.get('main_insured_card_number', ''),
                    'main_insured_address': data.get('main_insured_address', ''),
                    'main_insured_region': data.get('main_insured_region', ''),
                    'main_insured_prefecture': data.get('main_insured_prefecture', ''),
                    'main_insured_commune': data.get('main_insured_commune') or data.get('main_insured_municipality', ''),
                    'main_insured_city': data.get('main_insured_city', ''),
                    'main_insured_quartier': data.get('main_insured_quartier') or data.get('main_insured_district', ''),
                    'main_insured_country': data.get('main_insured_country', ''),
                    'main_insured_phone': data.get('main_insured_phone', ''),
                    'main_insured_latitude': data.get('main_insured_latitude', ''),
                    'main_insured_longitude': data.get('main_insured_longitude', ''),
                    'main_insured_location_source': data.get('main_insured_location_source') or data.get('source_instance', ''),
                    'family_id': data.get('family_id') or 0,
                    'relation': data.get('relation', ''),
                    'relation_code': data.get('relation_code', ''),
                }

            records = (
                [_bridge_patient_record(patient_data, patient_id)]
                if patient_data
                else [
                    _bridge_patient_record(data, data.get('id'))
                    for data in patient_records
                ]
            )

            # Build bridge refdata message matching the format expected by
            # ReferenceDataHandler.on_refdata_synced in siamu_bridge
            bridge_message = {
                'event_type': 'refdata_sync',
                'routing_key': 'refdata.patient.synced',
                'payload': {
                    'entity_type': 'patient',
                    'records': records,
                },
            }

            result = await self.publisher.publish_to_topic(
                self.config.BRIDGE_EXCHANGE,
                'refdata.patient.synced',
                bridge_message,
            )
            amu = patient_data.get('amu_number', '') if patient_data else f"{len(records)} patients"
            if result.get('success'):
                logger.info(
                    f"Bridge: published patient {amu} "
                    f"to {self.config.BRIDGE_EXCHANGE}/refdata.patient.synced"
                )
                self._log(
                    direction="sent",
                    exchange=self.config.BRIDGE_EXCHANGE,
                    routing_key="refdata.patient.synced",
                    entity_type="patients",
                    action=action,
                    record_id=amu,
                    destination=self.config.BRIDGE_EXCHANGE,
                    status="success",
                    payload_summary=f"bridge patient.{action} amu={amu}",
                )
            else:
                err = result.get('error', '')
                logger.warning(
                    f"Bridge: failed to publish patient {amu}: {err}"
                )
                self._log(
                    direction="sent",
                    exchange=self.config.BRIDGE_EXCHANGE,
                    routing_key="refdata.patient.synced",
                    entity_type="patients",
                    action=action,
                    record_id=amu,
                    destination=self.config.BRIDGE_EXCHANGE,
                    status="error",
                    error_message=str(err)[:500],
                    payload_summary=f"bridge patient.{action} amu={amu}",
                )
        except Exception as e:
            logger.error(f"Bridge publish error: {e}")

    async def _publish_to_refdata(self, response: dict):
        """Publish full patient payloads to SIAMU refdata topic exchange.

        Clients that install siamu_patients/siamu_medical_client consume these
        messages with the RefamuPatientHandler and persist them in
        siamu.patient.base. The client-side consumer logs receipt, processing,
        ACK/NACK in Messages MQ.
        """
        if not self.config.SIAMU_REFDATA_ENABLED:
            return

        action = response.get("action", "")
        patient_data = response.get("patient")
        patient_id = response.get("patient_id")
        patient_records = response.get("patients") or []

        if not patient_data and not patient_records:
            return

        action_map = {
            "created": "create",
            "updated": "update",
            "deactivated": "delete",
            "compliance_updated": "update",
            "imported": "update",
        }
        event_action = action_map.get(action, "update")
        method_map = {
            "create": "create",
            "update": "write",
            "delete": "unlink",
        }
        method = method_map.get(event_action, "write")

        records = (
            [(patient_id, patient_data)]
            if patient_data
            else [(data.get("id"), data) for data in patient_records]
        )

        published = 0
        errors = 0
        for record_id, data in records:
            amu = data.get("amu_number") or data.get("name") or record_id or ""
            routing_key = f"refdata.patients.{event_action}"
            message = {
                "exchange": self.config.SIAMU_REFDATA_EXCHANGE,
                "routing_key": routing_key,
                "event_type": "refdata_sync",
                "action": event_action,
                "model": "patients",
                "method": method,
                "record_id": record_id,
                "source": "refamu",
                "source_entity": "patients",
                "source_action": action,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": data,
            }

            try:
                result = await self.publisher.publish_to_topic(
                    self.config.SIAMU_REFDATA_EXCHANGE,
                    routing_key,
                    message,
                )
                if result.get("success"):
                    published += 1
                    logger.info(
                        f"SIAMU refdata: published patient {amu} "
                        f"to {self.config.SIAMU_REFDATA_EXCHANGE}/{routing_key}"
                    )
                    self._log(
                        direction="sent",
                        exchange=self.config.SIAMU_REFDATA_EXCHANGE,
                        routing_key=routing_key,
                        entity_type="patients",
                        action=event_action,
                        record_id=amu,
                        destination=self.config.SIAMU_REFDATA_EXCHANGE,
                        status="success",
                        payload_summary=f"refdata patient.{event_action} amu={amu}",
                    )
                else:
                    errors += 1
                    err = result.get("error", "")
                    logger.warning(
                        f"SIAMU refdata: failed to publish patient {amu}: {err}"
                    )
                    self._log(
                        direction="sent",
                        exchange=self.config.SIAMU_REFDATA_EXCHANGE,
                        routing_key=routing_key,
                        entity_type="patients",
                        action=event_action,
                        record_id=amu,
                        destination=self.config.SIAMU_REFDATA_EXCHANGE,
                        status="error",
                        error_message=str(err)[:500],
                        payload_summary=f"refdata patient.{event_action} amu={amu}",
                    )
            except Exception as e:
                errors += 1
                logger.error(f"SIAMU refdata patient publish error: {e}")

        if published or errors:
            logger.info(
                f"SIAMU refdata patient publish summary: "
                f"published={published}, errors={errors}, total={len(records)}"
            )

    def _log(self, **kwargs):
        """Persist a message log entry."""
        if not self.handler._app:
            return
        try:
            from message_logger import log_message
            log_message(self.handler._app, **kwargs)
        except Exception as e:
            logger.debug(f"Message log skipped: {e}")

    async def stop(self):
        """Graceful shutdown."""
        logger.info("Shutting down patient ingest service...")
        for lane_name, queue in self.queues.items():
            try:
                await queue.cancel("")
            except Exception:
                pass
        if self.connection and not self.connection.is_closed:
            await self.connection.close()
        await self.publisher.close()
        self.handler.shutdown()
        logger.info("Patient ingest service stopped")

    def get_health(self) -> dict:
        connected = self.connection is not None and not self.connection.is_closed
        total_processed = sum(m["processed"] for m in self.metrics.values())
        total_errors = sum(m["errors"] for m in self.metrics.values())
        uptime = (
            (datetime.now(timezone.utc) - self.start_time).total_seconds()
            if self.start_time
            else 0
        )
        return {
            "status": "healthy" if connected else "unhealthy",
            "service": "refamu_patient_ingest",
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


class PatientIngestHealthAPI:
    """Lightweight aiohttp health + metrics server."""

    def __init__(self, service: PatientIngestService):
        self.service = service
        self.app = web.Application()
        self.app.router.add_get("/health", self.handle_health)
        self.app.router.add_get("/metrics", self.handle_metrics)

    async def handle_health(self, request):
        health = self.service.get_health()
        status = 200 if health["status"] == "healthy" else 503
        return web.json_response(health, status=status)

    async def handle_metrics(self, request):
        return web.json_response({
            "lanes": self.service.metrics,
            "total_processed": sum(
                m["processed"] for m in self.service.metrics.values()
            ),
            "total_errors": sum(
                m["errors"] for m in self.service.metrics.values()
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

    config = PatientIngestConfig()
    service = PatientIngestService(config)

    await service.start()

    # Start health check HTTP server
    health_api = PatientIngestHealthAPI(service)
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
    await service.stop()


if __name__ == "__main__":
    asyncio.run(main())
