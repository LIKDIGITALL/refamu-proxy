#!/usr/bin/env python3
"""
ALD Import Module - Imports ALD (Affections Longue Durée) reference data.

ALD (Affections de longue durée) are chronic diseases that qualify for
special long-term health coverage in the French/social security system.
"""

import requests
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

# ALD Reference URLs - French/cross-country ALD lists
# Using a sample list - in production, this would come from an official source
ALD_URL = "https://www.ameli.fr/sites/default/files/ald/liste_ald.txt"


def fetch_default_ald_data() -> List[Dict[str, Any]]:
    """
    Get default ALD data. In production, this would fetch from an official source.

    Returns a list of common ALD codes used in French social security:
    - ALD 1: Diabetes
    - ALD 2: Tuberculosis
    - ALD 3: HIV/AIDS
    - etc.
    """
    default_alds = [
        {"code": "ALD001", "name": "INSUFFISANCE CARDIAQUE"},
        {"code": "ALD002", "name": "TROUBLES PERMANENTS DU RYTHME ET DE LA CONDUCTIVITE"},
        {"code": "ALD003", "name": "VALVULOPATHIES RHUMATISMALES"},
        {"code": "ALD004", "name": "CARDIOPATHIE CONGENITALE"},
        {"code": "ALD005", "name": "ARTERIOPATHIES CHRONIQUES"},
        {"code": "ALD006", "name": "HYPERTENSION ARTERIELLE"},
        {"code": "ALD007", "name": "CARDIOPATHIE ISCHEMIQUE"},
        {"code": "ALD008", "name": "DIABETE INSULINO-DEPENDANT"},
        {"code": "ALD009", "name": "DIABETE NON INSULINO-DEPENDANT"},
        {"code": "ALD010", "name": "INSUFFISANCE RENALE CHRONIQUE"},
        {"code": "ALD011", "name": "NEPHROPATHIES CHRONIQUES"},
        {"code": "ALD012", "name": "SYNDROMES NEPHROTIQUES"},
        {"code": "ALD013", "name": "AFFECTIONS NEUROLOGIQUES ET NEUROMUSCULAIRES CHRONIQUES"},
        {"code": "ALD014", "name": "SUITES D'ACCIDENT VASCULAIRE CEREBRAL OU MEDULLARE ISCHEMIQUE OU HEMORRAGIQUE"},
        {"code": "ALD015", "name": "EPILEPSIE"},
        {"code": "ALD016", "name": "MALADIE DE PARKINSON"},
        {"code": "ALD017", "name": "SCLEROSE EN PLAQUES"},
        {"code": "ALD018", "name": "ANEMIES HEMOLYTIQUES CHRONIQUES"},
        {"code": "ALD019", "name": "APLASIES MEDULAIRES"},
        {"code": "ALD020", "name": "MYELODYSPLASIES"},
        {"code": "ALD021", "name": "TROUBLES HEREDITAIRES DE L'HEMOSTASE"},
        {"code": "ALD022", "name": "HEPATITES CHRONIQUES ACTIVES DU FOIE (HEPATITE B ET C)"},
        {"code": "ALD023", "name": "CIRRHOSES DU FOIE"},
        {"code": "ALD024", "name": "SYNDROME D'IMMUNODEFICIENCE ACQUISES(SIDA)"},
        {"code": "ALD025", "name": "INSUFFISANCE RESPIRATOIRE CHRONIQUE"},
        {"code": "ALD026", "name": "ASTHME"},
        {"code": "ALD027", "name": "VASCULARITES"},
        {"code": "ALD028", "name": "LUPUS ERYTHEMATEUX AIGU DISSEMINE"},
        {"code": "ALD029", "name": "SCLERODERMIE GENERALISEE EVOLUTIVE"},
        {"code": "ALD030", "name": "POLYARTHRITE RHUMATOIDE EVOLUTIVE"},
        {"code": "ALD031", "name": "SPONDYLARTHRITE ANKYLOSANTE"},
        {"code": "ALD032", "name": "PSYCHOSES"},
        {"code": "ALD033", "name": "TROUBLES CHRONIQUES DE LA PERSONNALITE"},
        {"code": "ALD034", "name": "ETAT DE DEFICIT MENTAL"},
        {"code": "ALD035", "name": "RECTOCOLITE HEMORRAGIQUE EVOLUTIVE"},
        {"code": "ALD036", "name": "MALADIES DE CROHN EVOLUTIVE"},
        {"code": "ALD037", "name": "TUMEURS MALIGNES DE TOUT APPAREIL/ORGANE"},
        {"code": "ALD038", "name": "AFFECTIONS MALIGNES LYMPHATIQUE OU HEMATOPOIQUE"},
        {"code": "ALD039", "name": "GLAUCOME CHRONIQUE"},
        {"code": "ALD040", "name": "RETINOPATHIE DIABETIQUE"},
        {"code": "ALD041", "name": "CONJONCTIVITE CHRONIQUE ALLERGIQUE"},
        {"code": "ALD042", "name": "GOUTTE"},
        {"code": "ALD043", "name": "INSUFFISANCE VEINEUSE CHRONIQUE"},
        {"code": "ALD044", "name": "COLOPATHIE FONCTIONNELLE"},
        {"code": "ALD045", "name": "POLYPOSE NASOSINUSIENNE"},
        {"code": "ALD046", "name": "RHINITE ALLERGIQUE"},
        {"code": "ALD047", "name": "OTITE CHRONIQUE"},
        {"code": "ALD048", "name": "TOXOPLASMOSE CEREBRALE"},
        {"code": "ALD049", "name": "SPONDYLARTHROPATHIE"},
        {"code": "ALD050", "name": "RHUMATISME PSORIASIQUE"},
        {"code": "ALD051", "name": "ALGODYSTROPHIE"},
        {"code": "ALD052", "name": "PEMPHIGUS"},
        {"code": "ALD053", "name": "HYPOTHYROIDIE, HYPERTHYROIDIE"},
    ]
    return default_alds


def fetch_ald_data() -> List[Dict[str, Any]]:
    """Fetch ALD data from source or use default."""
    # Try to fetch from external source, fall back to default
    try:
        # In production, this would fetch from an official API
        # For now, we use the default list
        return fetch_default_ald_data()
    except Exception as e:
        logger.warning(f"Failed to fetch ALD data from external source, using defaults: {e}")
        return fetch_default_ald_data()


def parse_ald_entry(entry: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Parse an ALD entry into our model format."""
    try:
        code = entry.get("code") or entry.get("Code", "")
        name = entry.get("name") or entry.get("Name") or entry.get("libelle") or entry.get("Libelle", "")

        if not code or not name:
            return None

        return {
            "code": code.strip().upper(),
            "name": name.strip(),
            "active": True,
            "is_longterm": True,
            "disease_code": entry.get("disease_code") or None,
            "extra_info": {
                "source": "default",
                "imported_at": datetime.utcnow().isoformat(),
            }
        }

    except Exception as e:
        logger.warning(f"Failed to parse ALD entry: {e}")
        return None


def import_ald(db_session, dry_run: bool = False) -> Dict[str, Any]:
    """Import ALD references into the database."""
    from models import AldRef

    raw_data = fetch_ald_data()
    logger.info(f"Processing {len(raw_data)} ALD entries")

    imported = 0
    updated = 0
    skipped = 0
    errors = []

    for entry in raw_data:
        parsed = parse_ald_entry(entry)
        if not parsed:
            skipped += 1
            continue

        try:
            existing = db_session.query(AldRef).filter_by(code=parsed["code"]).first()

            if existing:
                # Update existing record
                if not dry_run:
                    existing.name = parsed["name"]
                    existing.is_longterm = parsed["is_longterm"]
                    existing.disease_code = parsed.get("disease_code") or None
                    existing.last_seen_at = datetime.utcnow()
                    if not existing.extra_info:
                        existing.extra_info = parsed.get("extra_info", {})
                    else:
                        existing.extra_info["updated_at"] = datetime.utcnow().isoformat()
                updated += 1
            else:
                # Create new record
                if not dry_run:
                    ald = AldRef(**parsed)
                    db_session.add(ald)
                imported += 1

        except Exception as e:
            errors.append(f"Error with code {parsed.get('code')}: {str(e)}")
            skipped += 1

    if not dry_run:
        db_session.commit()

    return {
        "ald_version": "default",
        "total_processed": len(raw_data),
        "imported": imported,
        "updated": updated,
        "skipped": skipped,
        "errors": errors[:10] if errors else [],
    }


def run_import(dry_run: bool = False) -> Dict[str, Any]:
    """
    Main import function to be called from admin API.

    Args:
        dry_run: If True, don't commit changes

    Returns:
        Import results dictionary
    """
    from app import db

    return import_ald(db.session, dry_run)
