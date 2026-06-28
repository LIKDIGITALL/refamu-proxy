"""
RefAMU Message Protocol
========================
Defines the request/response message contracts for the RabbitMQ consumer.
Handles routing key parsing, validation, and response construction.

Routing key convention: refamu.{lane}.{entity}.{action}
  - lane:   fast | normal | bulk
  - entity: acte | produit | sejour | prestataire | prescripteur | tarif | ...
  - action: get | list | export | chapitres | statuts | types | ...
"""

import re
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# Valid routing keys mapped to (entity, action) pairs
# ---------------------------------------------------------------------------

VALID_ROUTES: Dict[str, Tuple[str, str]] = {
    # ---- FAST lane: single lookups & distinct values ----
    "refamu.fast.acte.get":                  ("acte", "get"),
    "refamu.fast.produit.get":               ("produit", "get"),
    "refamu.fast.prestataire.get":           ("prestataire", "get"),
    "refamu.fast.prescripteur.get":          ("prescripteur", "get"),
    "refamu.fast.acte.chapitres":            ("acte", "chapitres"),
    "refamu.fast.acte.statuts":              ("acte", "statuts"),
    "refamu.fast.produit.types":             ("produit", "types"),
    "refamu.fast.produit.formes":            ("produit", "formes"),
    "refamu.fast.produit.statuts":           ("produit", "statuts"),
    "refamu.fast.produit.groupes":           ("produit", "groupes"),
    "refamu.fast.sejour.types":              ("sejour", "types"),
    "refamu.fast.sejour.salles":             ("sejour", "salles"),
    "refamu.fast.sejour.durees":             ("sejour", "durees"),
    "refamu.fast.prestataire.regions":       ("prestataire", "regions"),
    "refamu.fast.prestataire.types":         ("prestataire", "types"),
    "refamu.fast.prestataire.statuts":       ("prestataire", "statuts"),
    "refamu.fast.prescripteur.specialites":  ("prescripteur", "specialites"),
    "refamu.fast.prescripteur.corps":        ("prescripteur", "corps"),
    "refamu.fast.types-prestataire":         ("types-prestataire", "list"),
    "refamu.fast.patient.get":               ("patient", "get"),
    "refamu.fast.patient.regimes":           ("patient", "regimes"),
    "refamu.fast.patient.card-types":        ("patient", "card_types"),

    # ---- NORMAL lane: paginated lists, search, stats, simulation ----
    "refamu.normal.acte.list":               ("acte", "list"),
    "refamu.normal.produit.list":            ("produit", "list"),
    "refamu.normal.sejour.list":             ("sejour", "list"),
    "refamu.normal.prestataire.list":        ("prestataire", "list"),
    "refamu.normal.prescripteur.list":       ("prescripteur", "list"),
    "refamu.normal.tarif.history":           ("tarif", "history"),
    "refamu.normal.search":                  ("search", "search"),
    "refamu.normal.stats":                   ("stats", "stats"),
    "refamu.normal.simulation.sejour":       ("simulation", "sejour"),
    "refamu.normal.tns.acte.list":           ("tns_acte", "list"),
    "refamu.normal.tns.produit.list":        ("tns_produit", "list"),
    "refamu.normal.tns.search":              ("tns", "search"),
    "refamu.normal.patient.list":            ("patient", "list"),
    "refamu.normal.patient.search":          ("patient", "search"),

    # ---- NORMAL lane: upsert (ingest from external sources) ----
    "refamu.normal.acte.upsert":             ("acte", "upsert"),
    "refamu.normal.produit.upsert":          ("produit", "upsert"),
    "refamu.normal.prestataire.upsert":      ("prestataire", "upsert"),
    "refamu.normal.prescripteur.upsert":     ("prescripteur", "upsert"),
    "refamu.normal.disease.upsert":          ("disease", "upsert"),
    "refamu.normal.ald.upsert":             ("ald", "upsert"),

    # ---- FAST lane: diseases & ALD ----
    "refamu.fast.disease.get":               ("disease", "get"),
    "refamu.fast.ald.get":                   ("ald", "get"),

    # ---- NORMAL lane: diseases & ALD lists ----
    "refamu.normal.disease.list":            ("disease", "list"),
    "refamu.normal.ald.list":               ("ald", "list"),

    # ---- BULK lane: large exports ----
    "refamu.bulk.acte.export":               ("acte", "export"),
    "refamu.bulk.produit.export":            ("produit", "export"),
    "refamu.bulk.sejour.export":             ("sejour", "export"),
    "refamu.bulk.prestataire.export":        ("prestataire", "export"),
    "refamu.bulk.prescripteur.export":       ("prescripteur", "export"),
    "refamu.bulk.patient.export":            ("patient", "export"),
    "refamu.bulk.disease.export":            ("disease", "export"),
    "refamu.bulk.ald.export":               ("ald", "export"),
    "refamu.bulk.tns_acte.export":           ("tns_acte", "export"),
    "refamu.bulk.tns_produit.export":        ("tns_produit", "export"),
    "refamu.bulk.tns_sejour.export":         ("tns_sejour", "export"),
}

# Actions that require a "code" param
ACTIONS_REQUIRING_CODE = {"get"}

# Actions that are fire-and-forget (no reply_exchange required, data in body)
ACTIONS_FIRE_AND_FORGET = {"upsert"}

# Actions that require entity_type + entity_code
ACTIONS_REQUIRING_ENTITY_REF = {"history"}

# Actions that require "q" param
ACTIONS_REQUIRING_QUERY = {"search"}

# Routing key regex: refamu.{lane}.{rest...}
ROUTING_KEY_PATTERN = re.compile(
    r"^refamu\.(fast|normal|bulk)\..+$"
)


def parse_routing_key(routing_key: str) -> Optional[Tuple[str, str, str]]:
    """
    Parse a routing key into (lane, entity, action).

    Returns None if the routing key is not recognized.
    """
    route = VALID_ROUTES.get(routing_key)
    if route is None:
        return None

    # Extract lane from routing key
    parts = routing_key.split(".")
    lane = parts[1] if len(parts) > 1 else "unknown"
    entity, action = route
    return (lane, entity, action)


def validate_request(
    routing_key: str,
    body: Dict[str, Any],
) -> Tuple[bool, Optional[str]]:
    """
    Validate an incoming request message.

    Returns (is_valid, error_message).
    """
    # 1. Check routing key is recognized
    parsed = parse_routing_key(routing_key)
    if parsed is None:
        return False, f"Unknown routing key: {routing_key}"

    lane, entity, action = parsed

    # 2. Check request_id
    if not body.get("request_id"):
        return False, "Missing required field: request_id"

    # 3. Upsert actions are fire-and-forget (no reply_exchange needed)
    if action not in ACTIONS_FIRE_AND_FORGET:
        if not body.get("reply_exchange"):
            return False, "Missing required field: reply_exchange"

    # 4. Upsert requires 'data' in body
    if action in ACTIONS_FIRE_AND_FORGET:
        if not body.get("data"):
            return False, f"Action '{action}' requires 'data' in body"

    params = body.get("params", {})

    # 4. Action-specific validation
    if action in ACTIONS_REQUIRING_CODE:
        if not params.get("code"):
            return False, f"Action '{action}' requires 'code' in params"

    if action in ACTIONS_REQUIRING_ENTITY_REF:
        if not params.get("entity_type") or not params.get("entity_code"):
            return False, (
                f"Action '{action}' requires 'entity_type' and "
                f"'entity_code' in params"
            )

    if action in ACTIONS_REQUIRING_QUERY:
        if not params.get("q"):
            return False, f"Action '{action}' requires 'q' in params"

    return True, None


def build_response(
    request_id: str,
    routing_key: str,
    status: str,
    data: Any = None,
    error: Optional[str] = None,
    error_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a standardized response message."""
    resp = {
        "request_id": request_id,
        "status": status,
        "routing_key": routing_key,
        "data": data,
        "error": error,
        "error_code": error_code,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "refamu",
    }
    # Remove None keys for cleaner output
    return {k: v for k, v in resp.items() if v is not None}


def build_success_response(
    request_id: str,
    routing_key: str,
    data: Any,
) -> Dict[str, Any]:
    """Shortcut for success responses."""
    return build_response(
        request_id=request_id,
        routing_key=routing_key,
        status="success",
        data=data,
    )


def build_error_response(
    request_id: str,
    routing_key: str,
    error_message: str,
    error_code: str = "UNKNOWN_ERROR",
) -> Dict[str, Any]:
    """Shortcut for error responses."""
    return build_response(
        request_id=request_id,
        routing_key=routing_key,
        status="error",
        error=error_message,
        error_code=error_code,
    )
