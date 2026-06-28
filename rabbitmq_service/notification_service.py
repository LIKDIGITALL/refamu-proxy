"""
Notification Service
=====================
Distributes data change notifications to subscribed clients via RabbitMQ.

Called by the publisher service when it receives a notification request
from the admin API (via HTTP POST /publish/notify).
"""

import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class NotificationService:
    """Publishes data change notifications to all subscribed client exchanges."""

    def __init__(self, publisher, registry, app=None):
        """
        Args:
            publisher: RabbitMQPublisherService instance
            registry: SubscriberRegistry instance
            app: Flask app for MessageLog persistence (optional)
        """
        self.publisher = publisher
        self.registry = registry
        self.app = app

    async def notify(self, action: str, entity_type: str, record_id: int,
                     record_data: dict = None):
        """Notify all subscribers of a data change.

        Args:
            action: "create" | "update" | "delete" | "publish" | "reject"
            entity_type: Admin model key (e.g. "actes", "produits")
            record_id: The ID of the affected record
            record_data: Serialized record data (None for delete)
        """
        subscribers = self.registry.get_all_subscribers_for_entity(entity_type)
        if not subscribers:
            logger.warning(
                f"No subscribers for {entity_type}, skipping notification "
                f"(action={action}, record_id={record_id})"
            )
            return

        message = {
            "event_type": "data_change",
            "action": action,
            "model": entity_type,
            "record_id": record_id,
            "data": record_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": "refamu",
        }

        published = 0
        errors = 0
        for exchange in subscribers:
            try:
                result = await self.publisher.publish_to_exchanges(message, [exchange])
                if result["success"]:
                    published += 1
                    self.registry.update_last_notified(exchange, entity_type)
                    self._log(
                        direction="sent", exchange=exchange,
                        entity_type=entity_type, action=action,
                        record_id=record_id, destination=exchange,
                        status="success",
                        payload_summary=f"{entity_type}.{action} id={record_id}",
                    )
                else:
                    errors += 1
                    error_msg = str(result['errors'])
                    logger.warning(
                        f"Failed to notify {exchange} for {entity_type}.{action}: "
                        f"{error_msg}"
                    )
                    self._log(
                        direction="sent", exchange=exchange,
                        entity_type=entity_type, action=action,
                        record_id=record_id, destination=exchange,
                        status="error", error_message=error_msg[:500],
                        payload_summary=f"{entity_type}.{action} id={record_id}",
                    )
            except Exception as e:
                errors += 1
                logger.error(
                    f"Error notifying {exchange} for {entity_type}.{action}: {e}"
                )

        logger.info(
            f"Notification {entity_type}.{action} (id={record_id}): "
            f"sent={published}, errors={errors}, total_subscribers={len(subscribers)}"
        )

    def _log(self, **kwargs):
        """Persist a message log entry if app is available."""
        if not self.app:
            return
        try:
            from message_logger import log_message
            log_message(self.app, **kwargs)
        except Exception as e:
            logger.debug(f"Message log skipped: {e}")
