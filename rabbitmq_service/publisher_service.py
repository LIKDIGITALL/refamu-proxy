# publisher_service.py
import asyncio
import aio_pika
import hmac
import json
import logging
import os
import signal
import sys
import urllib.parse
from datetime import datetime, date, timezone
from decimal import Decimal
from typing import Dict, Any, Optional, List
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class RabbitMQPublisherService:
    def __init__(self):
        # Use RABBITMQ_URL directly if provided and no individual components are set
        rabbitmq_url_env = os.getenv('RABBITMQ_URL')
        rabbitmq_host = os.getenv('RABBITMQ_HOST')

        if rabbitmq_host:
            # Build URL from individual components (supports vhost)
            rabbitmq_port = os.getenv('RABBITMQ_PORT', '5672')
            rabbitmq_user = os.getenv('RABBITMQ_USER', 'guest')
            rabbitmq_password = os.getenv('RABBITMQ_PASSWORD', 'guest')
            rabbitmq_vhost = os.getenv('RABBITMQ_VHOST', 'refamu').strip('/')

            # URL-encode the vhost (especially important if it contains special characters)
            # For default vhost '/', encode as %2F; for named vhosts, encode as-is
            vhost_encoded = urllib.parse.quote(rabbitmq_vhost, safe='') if rabbitmq_vhost else '%2F'

            self.rabbitmq_url = f'amqp://{rabbitmq_user}:{rabbitmq_password}@{rabbitmq_host}:{rabbitmq_port}/{vhost_encoded}'
        elif rabbitmq_url_env:
            # Fallback to RABBITMQ_URL for backward compatibility
            self.rabbitmq_url = rabbitmq_url_env
        else:
            self.rabbitmq_url = 'amqp://guest:guest@localhost:5672/'

        # Store vhost for logging
        parsed = urllib.parse.urlparse(self.rabbitmq_url)
        self.vhost = urllib.parse.unquote(parsed.path.lstrip('/')) or '/'

        self.connection: Optional[aio_pika.Connection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.exchanges: Dict[str, aio_pika.Exchange] = {}
        self.server_exchanges = os.getenv('EXCHANGES', 'likos_api').split(',')

    
    async def connect(self):
        try:
            # Log connection target (mask password)
            safe_url = self.rabbitmq_url.split('@')[-1] if '@' in self.rabbitmq_url else self.rabbitmq_url
            logger.info(f"Connecting to RabbitMQ at: {safe_url}")
            self.connection = await aio_pika.connect_robust(self.rabbitmq_url)
            self.channel = await self.connection.channel()
            self.exchanges.clear()
            for exchange in self.server_exchanges:
                await self.declare_exchange(exchange)
            logger.info("Connected to RabbitMQ")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    async def declare_exchange(
        self,
        exchange_name: str,
        exchange_type: aio_pika.ExchangeType = aio_pika.ExchangeType.FANOUT,
    ) -> aio_pika.Exchange:
        if not self.channel or self.channel.is_closed:
            if not self.connection or self.connection.is_closed:
                await self.connect()
                return self.exchanges.get(exchange_name)
            self.channel = await self.connection.channel()
        if exchange_name not in self.exchanges:
            exchange = await self.channel.declare_exchange(
                exchange_name,
                exchange_type,
                durable=True
            )
            self.exchanges[exchange_name] = exchange
            logger.info(f"Exchange declared: {exchange_name} ({exchange_type.value})")
        return self.exchanges[exchange_name]
    
    def sanitize_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize message to ensure all date fields are serializable"""
        def convert_dates(obj):
            if obj is None:
                return None
            elif isinstance(obj, dict):
                return {k: convert_dates(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_dates(item) for item in obj]
            elif isinstance(obj, datetime):
                # For datetime, keep full ISO format with time
                return obj.isoformat()
            elif isinstance(obj, date):
                # For date only, format as YYYY-MM-DD string
                return obj.strftime('%Y-%m-%d')
            elif isinstance(obj, Decimal):
                return float(obj)
            elif isinstance(obj, bytes):
                return obj.decode('utf-8', errors='ignore')
            elif hasattr(obj, 'isoformat'):
                # Catch any other date-like objects
                return obj.isoformat()
            elif hasattr(obj, '__dict__'):
                # Convert objects with __dict__ to string
                return str(obj)
            else:
                return obj

        return convert_dates(message)
    
    async def publish_to_exchanges(self, message: Dict[str, Any], exchanges: List[str]):
        if not self.connection or self.connection.is_closed:
            await self.connect()
        published_count = 0
        errors = []

        # Sanitize the message to ensure all dates are properly formatted
        sanitized_message = self.sanitize_message(message)

        for exchange_name in exchanges:
            try:
                exchange = await self.declare_exchange(exchange_name)
                message_body = json.dumps({
                    **sanitized_message,
                    'timestamp': datetime.now(timezone.utc).isoformat(),
                    'exchange': exchange_name
                })
                await exchange.publish(
                    aio_pika.Message(
                        body=message_body.encode(),
                        content_type='application/json',
                        delivery_mode=aio_pika.DeliveryMode.PERSISTENT
                    ),
                    routing_key=''
                )
                published_count += 1
                logger.info(
                    f"[vhost={self.vhost}] Published to exchange='{exchange_name}' | "
                    f"event_type={sanitized_message.get('event_type', 'unknown')} | "
                    f"model={sanitized_message.get('model', 'unknown')} | "
                    f"message_id={sanitized_message.get('message_id', 'unknown')}"
                )
            except (json.JSONDecodeError, TypeError) as e:
                error_msg = f"JSON serialization error for {exchange_name}: {e}"
                logger.error(f"{error_msg}. Message keys: {list(sanitized_message.keys())}")
                # Log the problematic data for debugging
                for key, value in sanitized_message.items():
                    if isinstance(value, (date, datetime)):
                        logger.error(f"  - {key}: {value} (type: {type(value).__name__})")
                errors.append(error_msg)
            except Exception as e:
                error_msg = f"Failed to publish to {exchange_name}: {e}"
                logger.error(error_msg)
                errors.append(error_msg)
        return {
            'success': published_count > 0,
            'published_to': published_count,
            'total_exchanges': len(exchanges),
            'errors': errors
        }
    
    async def publish_to_topic(
        self,
        exchange_name: str,
        routing_key: str,
        message: Dict[str, Any],
    ) -> dict:
        """Publish a message to a TOPIC exchange with a specific routing key."""
        if not self.connection or self.connection.is_closed:
            await self.connect()

        sanitized = self.sanitize_message(message)
        try:
            exchange = await self.declare_exchange(
                exchange_name, aio_pika.ExchangeType.TOPIC
            )
            body = json.dumps({
                **sanitized,
                'timestamp': datetime.now(timezone.utc).isoformat(),
            })
            await exchange.publish(
                aio_pika.Message(
                    body=body.encode(),
                    content_type='application/json',
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=routing_key,
            )
            logger.info(
                f"Published to exchange='{exchange_name}' "
                f"routing_key='{routing_key}'"
            )
            return {'success': True}
        except Exception as e:
            logger.error(
                f"Failed to publish to {exchange_name}/{routing_key}: {e}"
            )
            return {'success': False, 'error': str(e)}

    async def close(self):
        if self.connection:
            await self.connection.close()

class PublisherAPI:
    def __init__(self, publisher: RabbitMQPublisherService, notification_service=None):
        self.publisher = publisher
        self.notification_service = notification_service
        self.app = web.Application()
        self.setup_routes()

    def setup_routes(self):
        self.app.router.add_post('/publish', self.handle_publish)
        self.app.router.add_post('/publish/fanout', self.handle_fanout_publish)
        self.app.router.add_post('/publish/topic', self.handle_topic_publish)
        self.app.router.add_post('/publish/notify', self.handle_notify)
        self.app.router.add_get('/health', self.handle_health)
        self.app.router.add_get('/exchanges', self.handle_list_exchanges)

    def _check_api_key(self, request) -> bool:
        expected = os.getenv('API_KEY', '')
        if not expected:
            return False
        auth_token = request.headers.get('X-API-Key', '')
        return hmac.compare_digest(auth_token, expected)

    async def handle_publish(self, request):
        try:
            if not self._check_api_key(request):
                return web.json_response({'error': 'Unauthorized'}, status=401)
            data = await request.json()
            if 'event_type' not in data or 'model' not in data:
                return web.json_response(
                    {'error': 'Missing required fields: event_type, model'}, 
                    status=400
                )
            result = await self.publisher.publish_to_exchanges(
                data, 
                self.publisher.server_exchanges
            )
            if result['success']:
                return web.json_response({
                    'status': 'published',
                    'exchange': f'{self.publisher.exchanges}'
                }, status=200)
            else:
                return web.json_response({
                    'error': 'Publication failed',
                    'details': result['errors']
                }, status=500)
        except Exception as e:
            logger.error(f"Error handling publish request: {e}")
            return web.json_response({'error': 'Internal server error'}, status=500)
    
    async def handle_fanout_publish(self, request):
        try:
            if not self._check_api_key(request):
                return web.json_response({'error': 'Unauthorized'}, status=401)
            data = await request.json()
            if 'event_type' not in data or 'model' not in data:
                return web.json_response(
                    {'error': 'Missing required fields: event_type, model'},
                    status=400
                )
            # Only publish to .all exchange - ignore any additional_exchanges
            exchanges = self.publisher.server_exchanges
            result = await self.publisher.publish_to_exchanges(data, exchanges)
            if result['success']:
                return web.json_response({
                    'status': 'published',
                    'exchanges': exchanges,
                    'published_count': result['published_to'],
                    'errors': result['errors'] if result['errors'] else None
                }, status=200)
            else:
                return web.json_response({
                    'error': 'Publication failed',
                    'details': result['errors']
                }, status=500)
        except Exception as e:
            logger.error(f"Error handling fanout publish request: {e}")
            return web.json_response({'error': 'Internal server error'}, status=500)
    
    async def handle_topic_publish(self, request):
        """Publish a message to a TOPIC exchange with a specific routing key.

        Body: {exchange, routing_key, ...message}
        """
        try:
            if not self._check_api_key(request):
                return web.json_response({'error': 'Unauthorized'}, status=401)
            data = await request.json()
            exchange_name = data.pop('exchange', None)
            routing_key = data.pop('routing_key', None)
            if not exchange_name or not routing_key:
                return web.json_response(
                    {'error': 'Missing required fields: exchange, routing_key'},
                    status=400,
                )
            result = await self.publisher.publish_to_topic(
                exchange_name, routing_key, data
            )
            if result.get('success'):
                return web.json_response({
                    'status': 'published',
                    'exchange': exchange_name,
                    'routing_key': routing_key,
                })
            else:
                return web.json_response({
                    'error': 'Publication failed',
                    'details': result.get('error', ''),
                }, status=500)
        except Exception as e:
            logger.error(f"Error handling topic publish request: {e}")
            return web.json_response({'error': 'Internal server error'}, status=500)

    async def handle_notify(self, request):
        """Receive a data change notification from admin API and distribute to subscribers."""
        try:
            if not self._check_api_key(request):
                return web.json_response({'error': 'Unauthorized'}, status=401)
            if not self.notification_service:
                return web.json_response(
                    {'error': 'Notification service not configured'}, status=503
                )
            data = await request.json()
            action = data.get('action')
            entity_type = data.get('model')
            record_id = data.get('record_id')
            if not action or not entity_type:
                return web.json_response(
                    {'error': 'Missing required fields: action, model'}, status=400
                )
            logger.info(
                f"Received notify request: {entity_type}.{action} (id={record_id})"
            )
            await self.notification_service.notify(
                action=action,
                entity_type=entity_type,
                record_id=record_id or 0,
                record_data=data.get('data'),
            )
            return web.json_response({
                'status': 'notified',
                'model': entity_type,
                'action': action,
            })
        except Exception as e:
            logger.error(f"Error handling notify request: {e}")
            return web.json_response({'error': 'Internal server error'}, status=500)

    async def handle_list_exchanges(self, request):
        try:
            if not self._check_api_key(request):
                return web.json_response({'error': 'Unauthorized'}, status=401)
            return web.json_response({
                'exchanges': list(self.publisher.exchanges.keys()),
                'count': len(self.publisher.exchanges)
            })
        except Exception as e:
            logger.error(f"Error listing exchanges: {e}")
            return web.json_response({'error': 'Internal server error'}, status=500)
    
    async def handle_health(self, request):
        is_connected = self.publisher.connection and not self.publisher.connection.is_closed
        return web.json_response({
            'status': 'healthy' if is_connected else 'unhealthy',
            'service': 'rabbitmq_publisher',
            'rabbitmq_connected': is_connected,
            'active_exchanges': len(self.publisher.exchanges),
            'timestamp': datetime.now(timezone.utc).isoformat()
        })

async def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Initialize Flask app for DB access
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    os.environ.setdefault("DATABASE_URL", os.getenv("DATABASE_URL", ""))
    from app import create_app
    flask_app = create_app()

    # Initialize services
    from subscriber_registry import SubscriberRegistry
    from notification_service import NotificationService

    publisher = RabbitMQPublisherService()
    await publisher.connect()

    registry = SubscriberRegistry(app=flask_app)
    notification_svc = NotificationService(publisher, registry, app=flask_app)

    api = PublisherAPI(publisher, notification_service=notification_svc)
    runner = web.AppRunner(api.app)
    await runner.setup()
    site = web.TCPSite(runner, '0.0.0.0', int(os.getenv('PORT', 8080)))
    await site.start()
    logger.info(f"Publisher service running on port {os.getenv('PORT', 8080)}")

    loop = asyncio.get_event_loop()
    stop_event = asyncio.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop_event.set)

    await stop_event.wait()
    logger.info("Shutting down gracefully...")
    await runner.cleanup()
    await publisher.close()

if __name__ == '__main__':
    asyncio.run(main())
