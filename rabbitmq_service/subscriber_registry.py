"""
Subscriber Registry
====================
Manages client subscriptions for real-time data change notifications.

When a client performs a pull (export/list/get), its reply_exchange is
automatically registered as a subscriber for ALL entity types.
On data mutations (create/update/delete/publish/reject), all active
subscribers are notified.
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# Mapping from routing key entity to admin MODEL_REGISTRY entity type.
# Multiple route entities can map to the same subscriber entity type
# (e.g. tns_acte and acte both map to "actes").
ROUTE_TO_ENTITY = {
    "acte": "actes",
    "produit": "produits",
    "sejour": "sejours",
    "prestataire": "prestataires",
    "prescripteur": "prescripteurs",
    "patient": "patients",
    "tarif": "tarifs",
    "disease": "diseases",
    "ald": "ald",
    "tns_acte": "actes",
    "tns_produit": "produits",
    "tns_sejour": "sejours",
}

# All entity types a subscriber should be registered for.
ALL_ENTITY_TYPES = list({
    "actes", "produits", "sejours", "prestataires",
    "prescripteurs", "patients", "tarifs", "diseases", "ald",
})

# Also map admin MODEL_REGISTRY keys for tarif-related entities.
# When a tarif changes, subscribers to "actes" and "produits" should
# also be notified since tarifs are prices of actes/produits.
TARIF_RELATED_ENTITIES = ["actes", "produits"]


class SubscriberRegistry:
    """Manages subscriber registrations backed by the database."""

    def __init__(self, app=None):
        self._app = app

    def set_app(self, app):
        self._app = app

    def register(self, reply_exchange: str, route_entity: str):
        """Register a client as a subscriber for ALL entity types.

        When a client performs any pull, it is registered for all entity
        types so that it receives notifications for any data change.

        Args:
            reply_exchange: The client's RabbitMQ reply exchange name
            route_entity: The entity from the routing key (ignored for
                         registration scope, but validated)
        """
        # Validate the route entity is known
        if route_entity not in ROUTE_TO_ENTITY:
            return

        try:
            with self._app.app_context():
                from models import Subscriber
                from extensions import db

                for entity_type in ALL_ENTITY_TYPES:
                    existing = Subscriber.query.filter_by(
                        reply_exchange=reply_exchange,
                        entity_type=entity_type,
                    ).first()

                    if existing:
                        existing.registered_at = datetime.utcnow()
                        existing.active = True
                    else:
                        sub = Subscriber(
                            reply_exchange=reply_exchange,
                            entity_type=entity_type,
                            registered_at=datetime.utcnow(),
                            active=True,
                        )
                        db.session.add(sub)

                db.session.commit()
                logger.info(
                    f"Subscriber registered for ALL entities: {reply_exchange} "
                    f"(triggered by {route_entity})"
                )
        except Exception as e:
            logger.error(f"Failed to register subscriber {reply_exchange}: {e}")

    def get_subscribers(self, entity_type: str) -> list:
        """Get all active subscriber exchanges for an entity type.

        Args:
            entity_type: The admin MODEL_REGISTRY key (e.g. "actes", "produits")

        Returns:
            List of reply_exchange strings
        """
        try:
            with self._app.app_context():
                from models import Subscriber

                subs = Subscriber.query.filter_by(
                    entity_type=entity_type,
                    active=True,
                ).all()
                return [s.reply_exchange for s in subs]
        except Exception as e:
            logger.error(f"Failed to get subscribers for {entity_type}: {e}")
            return []

    def get_all_active_exchanges(self) -> list:
        """Get all unique active subscriber exchanges (regardless of entity type).

        Returns:
            List of unique reply_exchange strings
        """
        try:
            with self._app.app_context():
                from models import Subscriber

                subs = Subscriber.query.filter_by(active=True).with_entities(
                    Subscriber.reply_exchange
                ).distinct().all()
                return [s.reply_exchange for s in subs]
        except Exception as e:
            logger.error(f"Failed to get all active exchanges: {e}")
            return []

    def get_all_subscribers_for_entity(self, entity_type: str) -> list:
        """Get subscribers including related entities (e.g. tarifs -> actes + produits).

        For tarif changes, also notify actes and produits subscribers.
        Falls back to all active exchanges if no specific subscribers found.
        """
        exchanges = set(self.get_subscribers(entity_type))

        if entity_type == "tarifs":
            for related in TARIF_RELATED_ENTITIES:
                exchanges.update(self.get_subscribers(related))

        # Fallback: if no subscribers for this specific entity,
        # notify all active exchanges
        if not exchanges:
            exchanges = set(self.get_all_active_exchanges())
            if exchanges:
                logger.info(
                    f"No specific subscribers for {entity_type}, "
                    f"falling back to all active exchanges: {exchanges}"
                )

        return list(exchanges)

    def deactivate(self, reply_exchange: str):
        """Deactivate all subscriptions for a client exchange."""
        try:
            with self._app.app_context():
                from models import Subscriber
                from extensions import db

                Subscriber.query.filter_by(
                    reply_exchange=reply_exchange,
                ).update({"active": False})
                db.session.commit()
                logger.info(f"Deactivated subscriber: {reply_exchange}")
        except Exception as e:
            logger.error(f"Failed to deactivate subscriber {reply_exchange}: {e}")

    def update_last_notified(self, reply_exchange: str, entity_type: str):
        """Update the last_notified_at timestamp for a subscriber."""
        try:
            with self._app.app_context():
                from models import Subscriber
                from extensions import db

                Subscriber.query.filter_by(
                    reply_exchange=reply_exchange,
                    entity_type=entity_type,
                ).update({"last_notified_at": datetime.utcnow()})
                db.session.commit()
        except Exception as e:
            logger.error(f"Failed to update last_notified for {reply_exchange}: {e}")
