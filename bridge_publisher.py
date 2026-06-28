"""
Bridge Publisher — Publish reference data to siamu.bridge TOPIC exchange
========================================================================
Serializes Disease and ALD records into the format expected by
ReferenceDataHandler.on_refdata_synced in siamu_bridge, then POSTs
to the refamu-rmq-publisher /publish/topic endpoint.

Used by:
- consumer.py  (after crawling diseases from PrestaPlus)
- admin_api.py (after create/update/publish/delete via admin CRUD)
"""

import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# Bridge exchange name (same as patient bridge)
BRIDGE_EXCHANGE = os.getenv("BRIDGE_EXCHANGE", "siamu.bridge")
BRIDGE_ENABLED = os.getenv("BRIDGE_ENABLED", "true").lower() == "true"
PUBLISHER_URL = os.getenv("PUBLISHER_URL", "http://refamu-rmq-publisher:8080")
API_KEY = os.getenv("API_KEY", "")


def _disease_to_bridge(d) -> dict:
    """Serialize a Disease model instance to bridge refdata format."""
    return {
        "external_id": str(d.id),
        "code": d.code or "",
        "name": d.name or "",
        "is_longterm": d.is_longterm if d.is_longterm is not None else False,
        "active": d.active if d.active is not None else True,
    }


def _disease_dict_to_bridge(data: dict) -> dict:
    """Serialize a disease dict (from consumer) to bridge refdata format."""
    return {
        "external_id": str(data.get("id", "")),
        "code": data.get("code", ""),
        "name": data.get("name", ""),
        "is_longterm": data.get("is_longterm", False),
        "active": data.get("active", True),
    }


def _ald_to_bridge(a) -> dict:
    """Serialize an AldRef model instance to bridge refdata format."""
    return {
        "external_id": str(a.id),
        "code": a.code or "",
        "name": a.name or "",
        "is_longterm": a.is_longterm if a.is_longterm is not None else True,
        "active": a.active if a.active is not None else True,
    }


def _ald_dict_to_bridge(data: dict) -> dict:
    """Serialize an ALD dict to bridge refdata format."""
    return {
        "external_id": str(data.get("id", "")),
        "code": data.get("code", ""),
        "name": data.get("name", ""),
        "is_longterm": data.get("is_longterm", True),
        "active": data.get("active", True),
    }


def publish_to_bridge(entity_type: str, records: list, action: str = "synced"):
    """Publish records to siamu.bridge via the publisher service HTTP API.

    Args:
        entity_type: 'disease' or 'ald'
        records: list of bridge-format dicts (from _*_to_bridge helpers)
        action: routing key suffix (default 'synced')
    """
    logger.info(f"publish_to_bridge called: entity_type={entity_type}, action={action}, records_count={len(records)}, BRIDGE_ENABLED={BRIDGE_ENABLED}")
    if not BRIDGE_ENABLED:
        logger.info("BRIDGE_ENABLED is False, skipping publish")
        return

    if not records:
        logger.info("No records to publish")
        return

    routing_key = f"refdata.{entity_type}.{action}"
    bridge_message = {
        "exchange": BRIDGE_EXCHANGE,
        "routing_key": routing_key,
        "event_type": "refdata_sync",
        "payload": {
            "entity_type": entity_type,
            "records": records,
        },
    }

    try:
        import requests as http_requests
        logger.info(f"Publishing to {PUBLISHER_URL}/publish/topic with exchange={BRIDGE_EXCHANGE}, routing_key={routing_key}")
        resp = http_requests.post(
            f"{PUBLISHER_URL}/publish/topic",
            json=bridge_message,
            headers={"X-API-Key": API_KEY},
            timeout=10,
        )
        if resp.status_code == 200:
            logger.info(
                f"Bridge: published {len(records)} {entity_type} record(s) "
                f"to {BRIDGE_EXCHANGE}/{routing_key}"
            )
        else:
            logger.warning(
                f"Bridge: failed to publish {entity_type}: "
                f"status={resp.status_code} body={resp.text[:200]}"
            )
    except Exception as e:
        logger.warning(f"Bridge publish error for {entity_type}: {e}")


def publish_disease(disease):
    """Publish a single Disease model instance to bridge."""
    publish_to_bridge("disease", [_disease_to_bridge(disease)])


def publish_ald(ald):
    """Publish a single AldRef model instance to bridge."""
    publish_to_bridge("ald", [_ald_to_bridge(ald)])


def publish_diseases_bulk(diseases):
    """Publish multiple Disease model instances to bridge."""
    records = [_disease_to_bridge(d) for d in diseases]
    publish_to_bridge("disease", records)


def publish_alds_bulk(alds):
    """Publish multiple AldRef model instances to bridge."""
    records = [_ald_to_bridge(a) for a in alds]
    publish_to_bridge("ald", records)


def _patient_to_bridge(patient):
    """Convert Patient model instance to bridge format."""
    return {
        "external_id": str(patient.id),
        "name": patient.amu_number or "",
        "first_name": patient.first_name or "",
        "last_name": patient.last_name or "",
        "full_name": patient.full_name or "",
        "birth_date": patient.birth_date or False,
        "birth_place": patient.birth_place or "",
        "sex": patient.sex or "",
        "phone": patient.phone or "",
        "email": patient.email or "",
        "address": patient.address or "",
        "region": patient.region or "",
        "prefecture": patient.prefecture or "",
        "commune": patient.commune or "",
        "ville": patient.ville or "",
        "quartier": patient.quartier or "",
        "citizenship": patient.citizenship or "",
        "regime": patient.regime or "cnss",
        "is_tns": patient.is_tns or False,
        "card_number": patient.card_number or "",
        "card_type": patient.card_type or "",
        "insurance_number": patient.insurance_number or "",
        "employer_number": patient.employer_number or "",
        "employer_name": patient.employer_name or "",
        "member_type": patient.member_type or "P",
        "main_insured_name": patient.main_insured_name or "",
        "main_insured_card_number": patient.main_insured_card_number or "",
        "main_insured_address": patient.main_insured_address or "",
        "main_insured_region": patient.main_insured_region or "",
        "main_insured_prefecture": patient.main_insured_prefecture or "",
        "main_insured_commune": patient.main_insured_commune or "",
        "main_insured_city": patient.main_insured_city or "",
        "main_insured_quartier": patient.main_insured_quartier or "",
        "main_insured_country": patient.main_insured_country or "",
        "main_insured_phone": patient.main_insured_phone or "",
        "main_insured_latitude": patient.main_insured_latitude or "",
        "main_insured_longitude": patient.main_insured_longitude or "",
        "main_insured_location_source": patient.main_insured_location_source or patient.source_instance or "",
        "is_compliant": patient.is_compliant if patient.is_compliant is not None else False,
        "state": patient.state or "",
        "state_code": patient.state_code or "",
        "eligibility_state": patient.eligibility_state or "",
        "eligibility_block_reason": patient.eligibility_block_reason or "",
        "eligibility_reason": patient.eligibility_reason or "",
        "eligibility_checked_at": patient.eligibility_checked_at or False,
        "deactivation_reason": patient.deactivation_reason or "",
        "subscription_status": patient.subscription_status or "",
        "subscription_end_date": patient.subscription_end_date or False,
        "supplementary_status": patient.supplementary_status or "",
        "main_insured_subscription_status": patient.main_insured_subscription_status or "",
        "main_insured_subscription_end_date": patient.main_insured_subscription_end_date or False,
        "main_insured_supplementary_status": patient.main_insured_supplementary_status or "",
        "active": patient.active or True,
    }


def publish_patient(patient):
    """Publish a single Patient model instance to bridge."""
    publish_to_bridge("patient", [_patient_to_bridge(patient)])


def publish_patients_bulk(patients):
    """Publish multiple Patient model instances to bridge."""
    records = [_patient_to_bridge(p) for p in patients]
    publish_to_bridge("patient", records)
