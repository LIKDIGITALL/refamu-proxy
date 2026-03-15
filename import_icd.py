#!/usr/bin/env python3
"""
ICD Import Module - Imports diseases from ICD-10 and ICD-11 reference data.
"""

import requests
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

# ICD Data URLs
ICD10_URL = "https://gist.githubusercontent.com/cryocaustik/b86de96e66489ada97c25fc25f755de0/raw/b31a549638a609004e9a45f8933c3f37bdf4c27d/icd10_codes.json"
ICD11_URL = "https://smart.who.int/ts/CodeSystem-ICD11.json"


def fetch_icd10_data() -> List[Dict[str, Any]]:
    """Fetch ICD-10 codes from the JSON source."""
    try:
        response = requests.get(ICD10_URL, timeout=30)
        response.raise_for_status()
        data = response.json()

        # Handle different JSON structures
        if isinstance(data, list):
            return data

        # If it's a dict with a data field
        if isinstance(data, dict):
            if "data" in data:
                return data["data"]
            if "codes" in data:
                return data["codes"]
            if "items" in data:
                return data["items"]

        logger.warning(f"Unexpected ICD-10 data structure: {type(data)}")
        return []

    except requests.RequestException as e:
        logger.error(f"Failed to fetch ICD-10 data: {e}")
        raise


def fetch_icd11_data() -> List[Dict[str, Any]]:
    """Fetch ICD-11 codes from WHO API."""
    try:
        response = requests.get(ICD11_URL, timeout=30)
        response.raise_for_status()
        data = response.json()

        # ICD-11 has a specific structure from FHIR CodeSystem
        diseases = []

        if isinstance(data, dict):
            # Extract concept array from FHIR CodeSystem
            concept_list = data.get("concept", [])

            for concept in concept_list:
                code = concept.get("code", "")
                display = concept.get("display", "")

                if code and display:
                    diseases.append({
                        "code": f"ICD11-{code}",
                        "name": display,
                        "icd_version": "icd11",
                        "icd_year": 2022,  # ICD-11 released in 2022
                        "description": concept.get("definition", "")
                    })

        logger.info(f"Fetched {len(diseases)} ICD-11 diseases")
        return diseases

    except requests.RequestException as e:
        logger.error(f"Failed to fetch ICD-11 data: {e}")
        raise


def parse_icd10_entry(entry: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Parse an ICD-10 entry into our disease model format."""
    try:
        # Handle different ICD-10 JSON structures
        # This source uses: {"code": "A000", "desc": "..."}
        code = entry.get("code") or entry.get("Code") or entry.get("icd10") or entry.get("ICD10", "")
        # The name is in "desc" field
        name = entry.get("desc") or entry.get("name") or entry.get("Name") or entry.get("description") or entry.get("Description", "")

        if not code or not name:
            return None

        return {
            "code": code.strip().upper(),
            "name": name.strip(),
            "icd_version": "icd10",
            "icd_year": entry.get("year", 2019),
            "description": name.strip(),  # desc contains the full description
            "active": True,
            "is_longterm": False,
        }

    except Exception as e:
        logger.warning(f"Failed to parse ICD-10 entry: {e}")
        return None


def import_icd10(db_session, dry_run: bool = False) -> Dict[str, Any]:
    """Import ICD-10 diseases into the database."""
    from models import Disease

    raw_data = fetch_icd10_data()
    logger.info(f"Processing {len(raw_data)} ICD-10 entries")

    imported = 0
    updated = 0
    skipped = 0
    errors = []

    for entry in raw_data:
        parsed = parse_icd10_entry(entry)
        if not parsed:
            skipped += 1
            continue

        try:
            existing = db_session.query(Disease).filter_by(code=parsed["code"]).first()

            if existing:
                # Update existing record
                if not dry_run:
                    existing.name = parsed["name"]
                    existing.description = parsed.get("description", "")
                    existing.icd_version = parsed["icd_version"]
                    existing.icd_year = parsed.get("icd_year")
                    existing.last_seen_at = datetime.utcnow()
                updated += 1
            else:
                # Create new record
                if not dry_run:
                    disease = Disease(**parsed)
                    db_session.add(disease)
                imported += 1

        except Exception as e:
            errors.append(f"Error with code {parsed.get('code')}: {str(e)}")
            skipped += 1

    if not dry_run:
        db_session.commit()

    return {
        "icd_version": "icd10",
        "total_processed": len(raw_data),
        "imported": imported,
        "updated": updated,
        "skipped": skipped,
        "errors": errors[:10] if errors else [],  # Limit error list
    }


def import_icd11(db_session, dry_run: bool = False) -> Dict[str, Any]:
    """Import ICD-11 diseases into the database."""
    from models import Disease

    raw_data = fetch_icd11_data()
    logger.info(f"Processing {len(raw_data)} ICD-11 entries")

    imported = 0
    updated = 0
    skipped = 0
    errors = []

    for entry in raw_data:
        try:
            existing = db_session.query(Disease).filter_by(code=entry["code"]).first()

            if existing:
                # Update existing record
                if not dry_run:
                    existing.name = entry["name"]
                    existing.description = entry.get("description", "")
                    existing.icd_version = entry["icd_version"]
                    existing.icd_year = entry.get("icd_year")
                    existing.last_seen_at = datetime.utcnow()
                updated += 1
            else:
                # Create new record
                if not dry_run:
                    disease = Disease(**entry)
                    db_session.add(disease)
                imported += 1

        except Exception as e:
            errors.append(f"Error with code {entry.get('code')}: {str(e)}")
            skipped += 1

    if not dry_run:
        db_session.commit()

    return {
        "icd_version": "icd11",
        "total_processed": len(raw_data),
        "imported": imported,
        "updated": updated,
        "skipped": skipped,
        "errors": errors[:10] if errors else [],
    }


def import_all_icd(db_session, dry_run: bool = False) -> Dict[str, Any]:
    """Import both ICD-10 and ICD-11 diseases."""
    results = {}

    # Import ICD-10 first
    try:
        results["icd10"] = import_icd10(db_session, dry_run)
    except Exception as e:
        results["icd10"] = {"error": str(e)}

    # Then ICD-11
    try:
        results["icd11"] = import_icd11(db_session, dry_run)
    except Exception as e:
        results["icd11"] = {"error": str(e)}

    return results


def run_import(icd_version: Optional[str] = None, dry_run: bool = False) -> Dict[str, Any]:
    """
    Main import function to be called from admin API.

    Args:
        icd_version: "icd10", "icd11", "both", or None (use default)
        dry_run: If True, don't commit changes

    Returns:
        Import results dictionary
    """
    from app import db

    if icd_version is None:
        icd_version = "both"

    icd_version = icd_version.lower()

    if icd_version == "icd10":
        return import_icd10(db.session, dry_run)
    elif icd_version == "icd11":
        return import_icd11(db.session, dry_run)
    elif icd_version == "both":
        return import_all_icd(db.session, dry_run)
    else:
        raise ValueError(f"Invalid ICD version: {icd_version}. Use 'icd10', 'icd11', or 'both'")
