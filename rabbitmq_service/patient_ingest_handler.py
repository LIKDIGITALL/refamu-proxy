"""
RefAMU Patient Ingest Handler
===============================
Handles incoming patient messages from CARDAMU instances.
Performs upsert/delete/compliance operations on the patients table.
"""

import asyncio
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logger = logging.getLogger(__name__)

# Fields that can be mapped directly from payload to Patient model
PATIENT_FIELDS = [
    "amu_number", "first_name", "last_name", "full_name",
    "birth_date", "birth_place", "sex", "phone", "email", "address",
    "region", "prefecture", "commune", "ville", "quartier",
    "citizenship", "regime", "is_tns", "branch", "branch_code",
    "profile", "profile_code", "amu_profile", "member_type",
    "card_number", "card_type", "insurance_number",
    "employer_number", "employer_name",
    "main_insured_name", "main_insured_card_number",
    "main_insured_address", "main_insured_region",
    "main_insured_prefecture", "main_insured_commune",
    "main_insured_city", "main_insured_quartier",
    "main_insured_country", "main_insured_phone",
    "main_insured_latitude", "main_insured_longitude",
    "main_insured_location_source",
    "family_id", "relation", "relation_code",
    "active", "is_deceased", "is_compliant",
    "eligibility_state", "eligibility_block_reason", "eligibility_reason",
    "eligibility_checked_at", "deactivation_reason", "subscription_status",
    "subscription_end_date", "supplementary_status",
    "main_insured_subscription_status",
    "main_insured_subscription_end_date",
    "main_insured_supplementary_status",
    "state", "state_code", "blood_type", "medical_history",
    "extra_info",
]

# Compliance-only fields (subset for partial update)
COMPLIANCE_FIELDS = [
    "is_compliant", "state", "state_code", "active",
    "eligibility_state", "eligibility_block_reason", "eligibility_reason",
    "eligibility_checked_at", "deactivation_reason", "subscription_status",
    "subscription_end_date", "supplementary_status",
    "main_insured_subscription_status",
    "main_insured_subscription_end_date",
    "main_insured_supplementary_status",
]

# Instance filter check function
def check_instance_filter(payload: dict, source_instance: str) -> tuple[bool, str]:
    """
    Check if patient should be processed based on instance filters.

    Args:
        payload: Patient data
        source_instance: Source CARDAMU instance

    Returns:
        (should_process, reason)
    """
    try:
        from models import RegimeConfig, InstanceFilter
        from flask import current_app

        # Check if regime exists in payload, if not create from source
        regime = payload.get("regime", "")
        if not regime and source_instance:
            # Try to infer regime from source
            regime_config = RegimeConfig.get_by_source(source_instance)
            if regime_config:
                regime = regime_config.code
                payload["regime"] = regime
            else:
                # Default to cnss if no mapping found
                regime = "cnss"
                payload["regime"] = regime

        # Get all active instance filters
        instances = InstanceFilter.query.filter_by(is_active=True).all()

        if not instances:
            # No filters configured - process all
            return True, "no_filters"

        # Check if patient matches any instance filter
        patient_data = {
            "source_instance": source_instance,
            "regime": regime,
        }

        matching_instances = []
        for instance in instances:
            if instance.can_receive_patient(patient_data):
                matching_instances.append(instance.instance_code)

        if matching_instances:
            # Store which instances should receive this patient
            payload["_target_instances"] = matching_instances
            return True, f"matched: {', '.join(matching_instances)}"

        # No matching instance filter - skip
        return False, f"no_matching_filter: source={source_instance}, regime={regime}"

    except Exception as e:
        # On error, allow processing (fail open)
        logger.warning(f"Instance filter check failed: {e}, allowing processing")
        return True, f"error: {e}"


# Valid actions extracted from routing key
VALID_ACTIONS = {"upsert", "delete", "compliance", "import"}

# Maximum bulk import size
MAX_BULK_SIZE = 5000

# Field max lengths (must match DB column sizes)
FIELD_MAX_LENGTHS = {
    "amu_number": 50, "first_name": 100, "last_name": 100, "full_name": 200,
    "birth_place": 200, "sex": 10, "phone": 50, "email": 150, "address": 500,
    "region": 100, "prefecture": 100, "commune": 100, "ville": 100,
    "quartier": 150,
    "citizenship": 100, "regime": 50, "branch": 100, "branch_code": 50,
    "profile": 100, "profile_code": 50, "amu_profile": 100, "member_type": 50,
    "card_number": 50, "card_type": 50, "insurance_number": 50,
    "employer_number": 50, "employer_name": 200,
    "main_insured_name": 200, "main_insured_card_number": 50,
    "main_insured_region": 100, "main_insured_prefecture": 100,
    "main_insured_commune": 100, "main_insured_city": 100,
    "main_insured_quartier": 150, "main_insured_country": 100,
    "main_insured_phone": 50, "main_insured_latitude": 50,
    "main_insured_longitude": 50, "main_insured_location_source": 100,
    "family_id": 50, "relation": 100, "relation_code": 50,
    "eligibility_state": 50, "subscription_status": 50,
    "supplementary_status": 50, "main_insured_subscription_status": 50,
    "main_insured_supplementary_status": 50,
    "state": 50, "state_code": 50, "blood_type": 10,
    "source_instance": 100,
}


DATE_FIELDS = {"birth_date", "subscription_end_date", "main_insured_subscription_end_date"}
DATETIME_FIELDS = {"eligibility_checked_at"}


def _coerce_temporal_field(field: str, value):
    """Convert ISO payload strings to Date/DateTime values for SQLAlchemy."""
    if not isinstance(value, str):
        return value
    try:
        if field in DATE_FIELDS:
            from datetime import date
            return date.fromisoformat(value[:10])
        if field in DATETIME_FIELDS:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return value


def _patient_to_dict(p) -> dict:
    """Serialize a Patient ORM object to dict."""
    return {
        "id": p.id,
        "amu_number": p.amu_number,
        "first_name": p.first_name,
        "last_name": p.last_name,
        "full_name": p.full_name,
        "birth_date": p.birth_date.isoformat() if p.birth_date else None,
        "birth_place": p.birth_place,
        "sex": p.sex,
        "phone": p.phone,
        "email": p.email,
        "address": p.address,
        "region": p.region,
        "prefecture": p.prefecture,
        "commune": p.commune,
        "ville": p.ville,
        "quartier": p.quartier,
        "citizenship": p.citizenship,
        "regime": p.regime,
        "is_tns": p.is_tns,
        "branch": p.branch,
        "branch_code": p.branch_code,
        "profile": p.profile,
        "profile_code": p.profile_code,
        "amu_profile": p.amu_profile,
        "member_type": p.member_type,
        "card_number": p.card_number,
        "card_type": p.card_type,
        "insurance_number": p.insurance_number,
        "employer_number": p.employer_number,
        "employer_name": p.employer_name,
        "main_insured_name": p.main_insured_name,
        "main_insured_card_number": p.main_insured_card_number,
        "main_insured_address": p.main_insured_address,
        "main_insured_region": p.main_insured_region,
        "main_insured_prefecture": p.main_insured_prefecture,
        "main_insured_commune": p.main_insured_commune,
        "main_insured_city": p.main_insured_city,
        "main_insured_quartier": p.main_insured_quartier,
        "main_insured_country": p.main_insured_country,
        "main_insured_phone": p.main_insured_phone,
        "main_insured_latitude": p.main_insured_latitude,
        "main_insured_longitude": p.main_insured_longitude,
        "main_insured_location_source": p.main_insured_location_source,
        "family_id": p.family_id,
        "relation": p.relation,
        "relation_code": p.relation_code,
        "active": p.active,
        "is_deceased": p.is_deceased,
        "is_compliant": p.is_compliant,
        "eligibility_state": p.eligibility_state,
        "eligibility_block_reason": p.eligibility_block_reason,
        "eligibility_reason": p.eligibility_reason,
        "eligibility_checked_at": p.eligibility_checked_at.isoformat() if p.eligibility_checked_at else None,
        "deactivation_reason": p.deactivation_reason,
        "subscription_status": p.subscription_status,
        "subscription_end_date": p.subscription_end_date.isoformat() if p.subscription_end_date else None,
        "supplementary_status": p.supplementary_status,
        "main_insured_subscription_status": p.main_insured_subscription_status,
        "main_insured_subscription_end_date": p.main_insured_subscription_end_date.isoformat() if p.main_insured_subscription_end_date else None,
        "main_insured_supplementary_status": p.main_insured_supplementary_status,
        "state": p.state,
        "state_code": p.state_code,
        "blood_type": p.blood_type,
        "medical_history": p.medical_history,
        "sync_status": p.sync_status,
        "last_sync_date": p.last_sync_date.isoformat() if p.last_sync_date else None,
        "source_instance": p.source_instance,
        "extra_info": p.extra_info,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


class PatientIngestHandler:
    """Handles patient ingest messages from CARDAMU instances."""

    def __init__(self, database_url: str, pool_size: int = 4):
        self._database_url = database_url
        self._app = None
        self._executor = ThreadPoolExecutor(
            max_workers=pool_size,
            thread_name_prefix="patient-ingest",
        )

    def initialize(self):
        """Create Flask app for SQLAlchemy context."""
        os.environ["DATABASE_URL"] = self._database_url
        from app import create_app
        self._app = create_app()
        logger.info("PatientIngestHandler: Flask app context initialized")

    def shutdown(self):
        self._executor.shutdown(wait=False)

    async def _execute(self, func, *args, **kwargs) -> Any:
        """Run a sync DB function in the thread pool with app context."""
        loop = asyncio.get_event_loop()

        def _run():
            with self._app.app_context():
                return func(*args, **kwargs)

        return await loop.run_in_executor(self._executor, _run)

    async def handle(self, routing_key: str, body: dict) -> dict:
        """Handle an incoming patient message.

        Args:
            routing_key: e.g. "patient.sync.upsert"
            body: Full message envelope with payload

        Returns:
            Response dict with status, action, and patient data
        """
        parts = routing_key.split(".")
        action = parts[-1] if len(parts) >= 3 else None

        if action not in VALID_ACTIONS:
            return {
                "status": "error",
                "error": f"Unknown action: {action}",
                "error_code": "INVALID_ACTION",
            }

        source_instance = body.get("source_instance", "unknown")
        message_id = body.get("message_id", "unknown")
        payload = body.get("payload", {})

        # Check instance filter before processing
        should_process, filter_reason = await self._execute(
            check_instance_filter, payload, source_instance
        )
        if not should_process:
            logger.info(
                f"[{message_id}] Skipping patient: {filter_reason}"
            )
            return {
                "status": "skipped",
                "reason": filter_reason,
                "message_id": message_id,
                "source_instance": source_instance,
            }

        logger.info(
            f"[{message_id}] Processing patient.{action} from {source_instance}"
        )

        try:
            if action == "upsert":
                result = await self._execute(
                    self._upsert_patient, payload, source_instance
                )
            elif action == "delete":
                result = await self._execute(
                    self._delete_patient, payload, source_instance
                )
            elif action == "compliance":
                result = await self._execute(
                    self._update_compliance, payload, source_instance
                )
            elif action == "import":
                result = await self._execute(
                    self._bulk_import, payload, source_instance
                )
            else:
                return {
                    "status": "error",
                    "error": f"Unhandled action: {action}",
                    "error_code": "UNHANDLED_ACTION",
                }

            return {
                "status": "success",
                "message_id": message_id,
                "source_instance": source_instance,
                **result,
            }

        except Exception as e:
            logger.exception(
                f"[{message_id}] Error processing patient.{action}: {e}"
            )
            return {
                "status": "error",
                "message_id": message_id,
                "error": str(e),
                "error_code": "INTERNAL_ERROR",
            }

    # ------------------------------------------------------------------
    # Sync DB operations (run inside Flask app_context via ThreadPool)
    # ------------------------------------------------------------------

    def _upsert_patient(
        self, payload: dict, source_instance: str
    ) -> dict:
        """Create or update a patient by amu_number."""
        from models import Patient
        from extensions import db

        amu_number = payload.get("amu_number")
        if not amu_number:
            return {
                "action": "upsert",
                "error": "Missing required field: amu_number",
                "error_code": "MISSING_AMU_NUMBER",
                "status": "error",
            }

        patient = Patient.query.filter_by(amu_number=amu_number).first()
        is_new = patient is None

        if is_new:
            patient = Patient(amu_number=amu_number)
            db.session.add(patient)

        payload = dict(payload)
        alias_map = {
            "main_insured_municipality": "main_insured_commune",
            "main_insured_district": "main_insured_quartier",
        }
        extra_info = payload.get("extra_info") if isinstance(payload.get("extra_info"), dict) else {}
        for source_key, target_key in alias_map.items():
            if payload.get(target_key) in (None, "") and payload.get(source_key) not in (None, ""):
                payload[target_key] = payload[source_key]
            if payload.get(target_key) in (None, "") and extra_info.get(source_key) not in (None, ""):
                payload[target_key] = extra_info[source_key]
        for key in (
            "main_insured_address", "main_insured_region", "main_insured_prefecture",
            "main_insured_city", "main_insured_country", "main_insured_phone",
            "main_insured_latitude", "main_insured_longitude",
            "main_insured_location_source",
        ):
            if payload.get(key) in (None, "") and extra_info.get(key) not in (None, ""):
                payload[key] = extra_info[key]

        # Map payload fields to model (with length validation)
        for field in PATIENT_FIELDS:
            if field in payload and field != "amu_number":
                value = payload[field]
                value = _coerce_temporal_field(field, value)
                # Truncate strings exceeding max length
                if isinstance(value, str) and field in FIELD_MAX_LENGTHS:
                    value = value[:FIELD_MAX_LENGTHS[field]]
                setattr(patient, field, value)

        # Sync metadata
        patient.sync_status = "synced"
        patient.last_sync_date = datetime.now(timezone.utc)
        patient.source_instance = source_instance
        patient.publish_status = "published"

        db.session.commit()

        action_taken = "created" if is_new else "updated"
        logger.info(
            f"Patient {action_taken}: {amu_number} "
            f"(regime={patient.regime}, source={source_instance})"
        )

        return {
            "action": action_taken,
            "amu_number": amu_number,
            "patient_id": patient.id,
            "patient": _patient_to_dict(patient),
        }

    def _delete_patient(self, payload: dict, source_instance: str) -> dict:
        """Deactivate a patient (soft delete)."""
        from models import Patient
        from extensions import db

        amu_number = payload.get("amu_number")
        if not amu_number:
            return {
                "action": "delete",
                "error": "Missing required field: amu_number",
                "error_code": "MISSING_AMU_NUMBER",
                "status": "error",
            }

        patient = Patient.query.filter_by(amu_number=amu_number).first()
        if not patient:
            return {
                "action": "delete",
                "error": f"Patient not found: {amu_number}",
                "error_code": "NOT_FOUND",
                "status": "error",
            }

        patient.active = False
        patient.sync_status = "synced"
        patient.last_sync_date = datetime.now(timezone.utc)
        patient.source_instance = source_instance
        db.session.commit()

        logger.info(f"Patient deactivated: {amu_number} (source={source_instance})")

        return {
            "action": "deactivated",
            "amu_number": amu_number,
            "patient_id": patient.id,
        }

    def _update_compliance(self, payload: dict, source_instance: str) -> dict:
        """Update only compliance/eligibility fields."""
        from models import Patient
        from extensions import db

        amu_number = payload.get("amu_number")
        if not amu_number:
            return {
                "action": "compliance",
                "error": "Missing required field: amu_number",
                "error_code": "MISSING_AMU_NUMBER",
                "status": "error",
            }

        patient = Patient.query.filter_by(amu_number=amu_number).first()
        if not patient:
            return {
                "action": "compliance",
                "error": f"Patient not found: {amu_number}",
                "error_code": "NOT_FOUND",
                "status": "error",
            }

        for field in COMPLIANCE_FIELDS:
            if field in payload:
                value = _coerce_temporal_field(field, payload[field])
                if isinstance(value, str) and field in FIELD_MAX_LENGTHS:
                    value = value[:FIELD_MAX_LENGTHS[field]]
                setattr(patient, field, value)

        patient.sync_status = "synced"
        patient.last_sync_date = datetime.now(timezone.utc)
        patient.source_instance = source_instance
        db.session.commit()

        logger.info(
            f"Patient compliance updated: {amu_number} "
            f"(is_compliant={patient.is_compliant}, source={source_instance})"
        )

        return {
            "action": "compliance_updated",
            "amu_number": amu_number,
            "patient_id": patient.id,
            "is_compliant": patient.is_compliant,
        }

    def _bulk_import(
        self, payload: Any, source_instance: str
    ) -> dict:
        """Bulk import patients. Payload is a list of patient dicts."""
        if not isinstance(payload, list):
            return {
                "action": "import",
                "error": "Payload must be a list of patient objects",
                "error_code": "INVALID_PAYLOAD",
                "status": "error",
            }

        if len(payload) > MAX_BULK_SIZE:
            return {
                "action": "import",
                "error": f"Bulk import limited to {MAX_BULK_SIZE} records, got {len(payload)}",
                "error_code": "BULK_SIZE_EXCEEDED",
                "status": "error",
            }

        created = 0
        updated = 0
        errors = []
        patients = []

        for i, patient_data in enumerate(payload):
            try:
                result = self._upsert_patient(patient_data, source_instance)
                if result.get("status") == "error":
                    errors.append({
                        "index": i,
                        "amu_number": patient_data.get("amu_number"),
                        "error": result.get("error"),
                    })
                elif result.get("action") == "created":
                    created += 1
                    if result.get("patient"):
                        patients.append(result["patient"])
                else:
                    updated += 1
                    if result.get("patient"):
                        patients.append(result["patient"])
            except Exception as e:
                errors.append({
                    "index": i,
                    "amu_number": patient_data.get("amu_number"),
                    "error": str(e),
                })

        logger.info(
            f"Bulk import complete: created={created}, updated={updated}, "
            f"errors={len(errors)} (source={source_instance})"
        )

        return {
            "action": "imported",
            "created": created,
            "updated": updated,
            "total": len(payload),
            "patients": patients,
            "errors": errors if errors else None,
        }
