#!/usr/bin/env python3
"""
Patient Sync Module - Direct PostgreSQL sync from CARDAMU databases.

This module allows REFAMU Server to sync patients directly from CARDAMU
databases by regime type (TNS, CNSS, INAM, etc.) via direct PostgreSQL connections.

Use cases:
1. Initial sync - bulk import all patients
2. On-demand sync - sync by date range (e.g., last 7 days)
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor

logger = logging.getLogger(__name__)


# Field mapping from CARDAMU siamu_card_data to REFAMU Patient
CARDAMU_TO_REFAMU_FIELDS = {
    'card_number': 'amu_number',
    'first_name': 'first_name',
    'last_name': 'last_name',
    'sex': 'sex',
    'birth_date': 'birth_date',
    'birth_place': 'birth_place',
    'phone': 'phone',
    'email': 'email',
    'address': 'address',
    'nationality': 'citizenship',
    'region': 'region',
    'prefecture': 'prefecture',
    'commune': 'commune',
    'ville': 'ville',
    'quartier': 'quartier',
    'insurance_number': 'insurance_number',
    'employer_number': 'employer_number',
    'employer_name': 'employer_name',
    'main_insured_name': 'main_insured_name',
    'main_insured_card_number': 'main_insured_card_number',
    'card_type': 'member_type',
    'profile': 'profile',
    'profile_code': 'profile_code',
    'insured_state': 'state',
    'insured_state_code': 'state_code',
    'is_compliant': 'is_compliant',
    'eligibility_state': 'eligibility_state',
    'eligibility_block_reason': 'eligibility_block_reason',
    'eligibility_reason': 'eligibility_reason',
    'eligibility_checked_at': 'eligibility_checked_at',
    'deactivation_reason': 'deactivation_reason',
    'subscription_status': 'subscription_status',
    'subscription_end_date': 'subscription_end_date',
    'supplementary_status': 'supplementary_status',
    'main_insured_subscription_status': 'main_insured_subscription_status',
    'main_insured_subscription_end_date': 'main_insured_subscription_end_date',
    'main_insured_supplementary_status': 'main_insured_supplementary_status',
    'active': 'active',
    'request_date': 'request_date',
}


@contextmanager
def get_cardamu_connection(config):
    """Context manager for CARDAMU database connection."""
    conn = None
    try:
        conn = config.get_connection()
        yield conn
    finally:
        if conn:
            conn.close()


def fetch_patients_from_cardamu(
    config,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 5000
) -> List[Dict[str, Any]]:
    """
    Fetch patients from CARDAMU siamu_card_data table.

    Args:
        config: CardamuDBConfig instance
        date_from: Filter by request_date >= date_from
        date_to: Filter by request_date <= date_to
        limit: Maximum number of records to fetch

    Returns:
        List of patient dictionaries
    """
    patients = []

    with get_cardamu_connection(config) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT column_name
                 FROM information_schema.columns
                 WHERE table_name = 'siamu_card_data'
                   AND table_schema = ANY(current_schemas(false))
            """)
            available_columns = {row['column_name'] for row in cur.fetchall()}
            select_columns = [
                'card_number', 'first_name', 'last_name', 'sex',
                'birth_date', 'birth_place', 'phone', 'email', 'address',
                'nationality', 'region', 'prefecture', 'commune', 'ville',
                'quartier', 'insurance_number', 'employer_number',
                'employer_name', 'main_insured_name',
                'main_insured_card_number', 'card_type', 'profile',
                'profile_code', 'insured_state', 'insured_state_code',
                'is_compliant', 'eligibility_state',
                'eligibility_block_reason', 'eligibility_reason',
                'eligibility_checked_at', 'deactivation_reason',
                'subscription_status', 'subscription_end_date',
                'supplementary_status', 'main_insured_subscription_status',
                'main_insured_subscription_end_date',
                'main_insured_supplementary_status',
                'active', 'request_date',
            ]
            selected_columns = [
                column for column in select_columns
                if column in available_columns
            ]
            missing_geo_columns = [
                column for column in (
                    'region', 'prefecture', 'commune', 'ville', 'quartier'
                )
                if column not in available_columns
            ]
            if missing_geo_columns:
                logger.warning(
                    "[patient_sync] CARDAMU siamu_card_data missing "
                    "geolocation column(s): %s",
                    ", ".join(missing_geo_columns),
                )

            # Build query with optional date filters
            query = """
                SELECT %s
                FROM siamu_card_data
                WHERE card_number IS NOT NULL
            """ % ", ".join(selected_columns)

            params = []
            can_filter_by_request_date = 'request_date' in available_columns
            if date_from and can_filter_by_request_date:
                query += " AND request_date >= %s"
                params.append(date_from.date() if isinstance(date_from, datetime) else date_from)
            if date_to and can_filter_by_request_date:
                query += " AND request_date <= %s"
                params.append(date_to.date() if isinstance(date_to, datetime) else date_to)
            if (date_from or date_to) and not can_filter_by_request_date:
                logger.warning(
                    "[patient_sync] CARDAMU siamu_card_data missing "
                    "request_date column; date filters ignored"
                )

            order_column = 'request_date' if can_filter_by_request_date else 'card_number'
            query += f" ORDER BY {order_column} DESC LIMIT %s"
            params.append(limit)

            cur.execute(query, params)
            rows = cur.fetchall()

            for row in rows:
                # Convert to dict and handle types
                patient = dict(row)

                # Convert date fields
                for date_field in [
                    'birth_date', 'request_date', 'eligibility_checked_at',
                    'subscription_end_date',
                    'main_insured_subscription_end_date',
                ]:
                    if patient.get(date_field) and isinstance(patient[date_field], datetime):
                        patient[date_field] = patient[date_field].date()

                # Convert boolean fields (PostgreSQL might return as string)
                for bool_field in ['is_compliant', 'active']:
                    if bool_field in patient:
                        val = patient[bool_field]
                        if isinstance(val, str):
                            patient[bool_field] = val.lower() in ('true', 't', '1', 'yes')

                # Map card_number to amu_number
                patient['amu_number'] = patient.pop('card_number', None)

                patients.append(patient)

    logger.info(f"[patient_sync] Fetched {len(patients)} patients from CARDAMU ({config.regime})")
    return patients


def sync_patients_from_cardamu(
    db_session,
    config,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Sync patients from CARDAMU to REFAMU Server.

    Args:
        db_session: SQLAlchemy database session
        config: CardamuDBConfig instance
        date_from: Filter by request_date >= date_from
        date_to: Filter by request_date <= date_to
        dry_run: If True, don't commit changes

    Returns:
        Sync results dictionary
    """
    from models import Patient

    logger.info(f"[patient_sync] Starting sync from CARDAMU ({config.regime})")

    try:
        # Fetch patients from CARDAMU
        cardamu_patients = fetch_patients_from_cardamu(config, date_from, date_to)

        if not cardamu_patients:
            return {
                'regime': config.regime,
                'status': 'success',
                'imported': 0,
                'updated': 0,
                'skipped': 0,
                'errors': [],
            }

        imported = 0
        updated = 0
        skipped = 0
        errors = []

        for patient_data in cardamu_patients:
            try:
                amu_number = patient_data.get('amu_number')
                if not amu_number:
                    skipped += 1
                    continue

                # Check if patient exists
                existing = db_session.query(Patient).filter_by(amu_number=amu_number).first()

                if existing:
                    # Update existing patient
                    for field, value in patient_data.items():
                        if hasattr(existing, field):
                            setattr(existing, field, value)

                    # Update regime and source
                    existing.regime = config.regime
                    existing.source_instance = f"cardamu-{config.regime}"
                    existing.sync_status = "synced"
                    existing.last_sync_date = datetime.utcnow()
                    updated += 1
                else:
                    # Create new patient
                    patient = Patient(
                        amu_number=amu_number,
                        regime=config.regime,
                        source_instance=f"cardamu-{config.regime}",
                        sync_status="synced",
                        last_sync_date=datetime.utcnow(),
                        **patient_data
                    )
                    db_session.add(patient)
                    imported += 1

            except Exception as e:
                errors.append(f"Error with patient {patient_data.get('amu_number')}: {str(e)}")
                skipped += 1

        if not dry_run:
            db_session.commit()

            # Update config sync status
            config.last_sync = datetime.utcnow()
            config.sync_status = 'success'
            config.last_error = None
            db_session.commit()

        logger.info(f"[patient_sync] Sync complete: {imported} imported, {updated} updated, {skipped} skipped")

        return {
            'regime': config.regime,
            'status': 'success',
            'imported': imported,
            'updated': updated,
            'skipped': skipped,
            'errors': errors[:10] if errors else [],
        }

    except Exception as e:
        logger.exception(f"[patient_sync] Error syncing from CARDAMU ({config.regime}): {e}")

        # Update config sync status
        config.sync_status = 'failed'
        config.last_error = str(e)
        db_session.commit()

        return {
            'regime': config.regime,
            'status': 'failed',
            'error': str(e),
            'imported': 0,
            'updated': 0,
            'skipped': 0,
        }


def sync_all_regimes(
    db_session,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Sync patients from all configured CARDAMU databases.

    Args:
        db_session: SQLAlchemy database session
        date_from: Filter by request_date >= date_from
        date_to: Filter by request_date <= date_to
        dry_run: If True, don't commit changes

    Returns:
        Aggregated sync results
    """
    from models import CardamuDBConfig

    # Get all active configurations
    configs = CardamuDBConfig.query.filter_by(is_active=True).all()

    if not configs:
        logger.warning("[patient_sync] No CARDAMU DB configurations found")
        return {
            'status': 'no_configs',
            'total_imported': 0,
            'total_updated': 0,
            'results': [],
        }

    total_imported = 0
    total_updated = 0
    results = []

    for config in configs:
        logger.info(f"[patient_sync] Syncing regime: {config.regime}")
        result = sync_patients_from_cardamu(db_session, config, date_from, date_to, dry_run)
        results.append(result)
        total_imported += result.get('imported', 0)
        total_updated += result.get('updated', 0)

    return {
        'status': 'completed',
        'total_imported': total_imported,
        'total_updated': total_updated,
        'results': results,
    }


def sync_initial(db_session, dry_run: bool = False) -> Dict[str, Any]:
    """
    Initial sync - fetch all patients from CARDAMU.

    Args:
        db_session: SQLAlchemy database session
        dry_run: If True, don't commit changes

    Returns:
        Sync results
    """
    logger.info("[patient_sync] Starting initial sync (all patients)")
    return sync_all_regimes(db_session, dry_run=dry_run)


def sync_by_date_range(
    db_session,
    days: int = 7,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    On-demand sync - fetch patients modified in the last N days.

    Args:
        db_session: SQLAlchemy database session
        days: Number of days to look back
        dry_run: If True, don't commit changes

    Returns:
        Sync results
    """
    date_from = datetime.utcnow() - timedelta(days=days)
    date_to = datetime.utcnow()

    logger.info(f"[patient_sync] Starting sync by date range: {date_from} to {date_to}")
    return sync_all_regimes(db_session, date_from=date_from, date_to=date_to, dry_run=dry_run)
