"""
RefAMU Request Handler
=======================
Routes validated request messages to the appropriate DataProvider method
based on the (entity, action) tuple parsed from the routing key.
"""

import logging
from typing import Any, Dict

from data_provider import DataProvider
from message_protocol import (
    build_error_response,
    build_success_response,
    parse_routing_key,
    validate_request,
)

logger = logging.getLogger(__name__)


class RequestHandler:
    """Dispatches incoming MQ requests to DataProvider queries."""

    def __init__(self, data_provider: DataProvider):
        self.dp = data_provider

        # Map (entity, action) → async callable(params) -> result
        self._handlers: Dict[tuple, Any] = {
            # ---- FAST: single lookups ----
            ("acte", "get"):                 lambda p: self.dp.get_acte(p),
            ("produit", "get"):              lambda p: self.dp.get_produit(p),
            ("prestataire", "get"):          lambda p: self.dp.get_prestataire(p),
            ("prescripteur", "get"):         lambda p: self.dp.get_prescripteur(p),

            # ---- FAST: distinct values ----
            ("acte", "chapitres"):           lambda p: self.dp.actes_chapitres(),
            ("acte", "statuts"):             lambda p: self.dp.actes_statuts(),
            ("produit", "types"):            lambda p: self.dp.produits_types(),
            ("produit", "formes"):           lambda p: self.dp.produits_formes(),
            ("produit", "statuts"):          lambda p: self.dp.produits_statuts(),
            ("produit", "groupes"):          lambda p: self.dp.produits_groupes(),
            ("sejour", "types"):             lambda p: self.dp.sejours_types(),
            ("sejour", "salles"):            lambda p: self.dp.sejours_salles(),
            ("sejour", "durees"):            lambda p: self.dp.sejours_durees(),
            ("prestataire", "regions"):      lambda p: self.dp.prestataires_regions(),
            ("prestataire", "types"):        lambda p: self.dp.prestataires_types(),
            ("prestataire", "statuts"):      lambda p: self.dp.prestataires_statuts(),
            ("prestataire", "secteurs"):     lambda p: self.dp.prestataires_secteurs(),
            ("prestataire", "districts"):    lambda p: self.dp.prestataires_districts(),
            ("prestataire", "niveaux"):      lambda p: self.dp.prestataires_niveaux(),
            ("prescripteur", "specialites"): lambda p: self.dp.prescripteurs_specialites(),
            ("prescripteur", "corps"):       lambda p: self.dp.prescripteurs_corps(),
            ("types-prestataire", "list"):   lambda p: self.dp.types_prestataire_global(),

            # ---- NORMAL: paginated lists ----
            ("acte", "list"):                lambda p: self.dp.list_actes(p),
            ("produit", "list"):             lambda p: self.dp.list_produits(p),
            ("sejour", "list"):              lambda p: self.dp.list_sejours(p),
            ("prestataire", "list"):         lambda p: self.dp.list_prestataires(p),
            ("prescripteur", "list"):        lambda p: self.dp.list_prescripteurs(p),

            # ---- NORMAL: special queries ----
            ("tarif", "history"):            lambda p: self.dp.tarif_history(p),
            ("search", "search"):            lambda p: self.dp.search(p),
            ("stats", "stats"):              lambda p: self.dp.stats(),
            ("simulation", "sejour"):        lambda p: self.dp.simulation_sejour(p),

            # ---- NORMAL: TNS ----
            ("tns_acte", "list"):            lambda p: self.dp.tns_list_actes(p),
            ("tns_produit", "list"):         lambda p: self.dp.tns_list_produits(p),
            ("tns", "search"):               lambda p: self.dp.tns_search(p),

            # ---- FAST/NORMAL: Patients ----
            ("patient", "get"):              lambda p: self.dp.get_patient(p),
            ("patient", "regimes"):          lambda p: self.dp.patient_regimes(),
            ("patient", "card_types"):       lambda p: self.dp.patient_card_types(),
            ("patient", "list"):             lambda p: self.dp.list_patients(p),
            ("patient", "search"):           lambda p: self.dp.search_patients(p),

            # ---- FAST/NORMAL: Diseases & ALD ----
            ("disease", "get"):              lambda p: self.dp.get_disease(p),
            ("disease", "list"):             lambda p: self.dp.list_diseases(p),
            ("ald", "get"):                  lambda p: self.dp.get_ald(p),
            ("ald", "list"):                 lambda p: self.dp.list_ald(p),

            # ---- NORMAL: upsert (ingest) ----
            ("acte", "upsert"):              lambda p: self.dp.upsert_acte(p),
            ("produit", "upsert"):           lambda p: self.dp.upsert_produit(p),
            ("prestataire", "upsert"):       lambda p: self.dp.upsert_prestataire(p),
            ("prescripteur", "upsert"):      lambda p: self.dp.upsert_prescripteur(p),
            ("disease", "upsert"):           lambda p: self.dp.upsert_disease(p),
            ("ald", "upsert"):               lambda p: self.dp.upsert_ald(p),

            # ---- BULK: exports ----
            ("acte", "export"):              lambda p: self.dp.export_actes(p),
            ("produit", "export"):           lambda p: self.dp.export_produits(p),
            ("sejour", "export"):            lambda p: self.dp.export_sejours(p),
            ("prestataire", "export"):       lambda p: self.dp.export_prestataires(p),
            ("prescripteur", "export"):      lambda p: self.dp.export_prescripteurs(p),
            ("patient", "export"):           lambda p: self.dp.export_patients(p),
            ("disease", "export"):           lambda p: self.dp.export_diseases(p),
            ("ald", "export"):               lambda p: self.dp.export_ald(p),
            ("tns_acte", "export"):          lambda p: self.dp.export_tns_actes(p),
            ("tns_produit", "export"):       lambda p: self.dp.export_tns_produits(p),
            ("tns_sejour", "export"):        lambda p: self.dp.export_tns_sejours(p),
        }

    async def handle(self, routing_key: str, body: dict) -> dict:
        """
        Process a request and return a response dict ready for publishing.

        Args:
            routing_key: The AMQP routing key (e.g. "refamu.fast.acte.get")
            body: The parsed JSON message body

        Returns:
            Response dict with request_id, status, data/error
        """
        request_id = body.get("request_id", "unknown")

        # 1. Validate
        is_valid, error = validate_request(routing_key, body)
        if not is_valid:
            logger.warning(f"[{request_id}] Invalid request: {error}")
            return build_error_response(
                request_id, routing_key, error, "INVALID_REQUEST"
            )

        # 2. Parse routing key
        parsed = parse_routing_key(routing_key)
        if not parsed:
            return build_error_response(
                request_id, routing_key,
                f"Unknown routing key: {routing_key}",
                "UNKNOWN_ROUTE",
            )

        lane, entity, action = parsed
        # Upsert actions use 'data' field, others use 'params'
        params = body.get("data", {}) if action == "upsert" else body.get("params", {})

        # 3. Find handler
        handler = self._handlers.get((entity, action))
        if not handler:
            return build_error_response(
                request_id, routing_key,
                f"No handler for ({entity}, {action})",
                "NO_HANDLER",
            )

        # 4. Execute
        try:
            data = await handler(params)

            if data is None:
                return build_error_response(
                    request_id, routing_key, "Not found", "NOT_FOUND"
                )

            return build_success_response(request_id, routing_key, data)

        except Exception as e:
            logger.exception(f"[{request_id}] Error processing ({entity}, {action})")
            return build_error_response(
                request_id, routing_key,
                f"Internal error: {str(e)}",
                "INTERNAL_ERROR",
            )
