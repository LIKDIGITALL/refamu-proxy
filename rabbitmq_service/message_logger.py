"""
Message Logger
===============
Persists MQ message events (sent/received) to the MessageLog table.
Used by notification_service, patient_ingest_service, and consumer_service.
"""

import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def log_message(app, **kwargs):
    """Insert a MessageLog row inside a Flask app context.

    Args:
        app: Flask application instance
        direction: "sent" | "received"
        exchange: exchange name
        routing_key: routing key (optional)
        entity_type: e.g. "patients", "actes"
        action: e.g. "create", "update", "delete", "pull"
        record_id: entity identifier (amu_number, code, etc.)
        source_instance: origin instance name
        destination: target exchange or client
        status: "success" | "error"
        error_message: error details (optional)
        payload_summary: brief description of the payload
        message_id: correlation/message ID
    """
    try:
        with app.app_context():
            from models import MessageLog
            from extensions import db

            entry = MessageLog(
                direction=kwargs.get('direction', 'sent'),
                exchange=kwargs.get('exchange', ''),
                routing_key=kwargs.get('routing_key'),
                entity_type=kwargs.get('entity_type'),
                action=kwargs.get('action'),
                record_id=str(kwargs.get('record_id', '')) if kwargs.get('record_id') else None,
                source_instance=kwargs.get('source_instance'),
                destination=kwargs.get('destination'),
                status=kwargs.get('status', 'success'),
                error_message=kwargs.get('error_message'),
                payload_summary=kwargs.get('payload_summary'),
                message_id=kwargs.get('message_id'),
                created_at=datetime.now(timezone.utc),
            )
            db.session.add(entry)
            db.session.commit()
    except Exception as e:
        logger.warning(f"Failed to log message: {e}")
