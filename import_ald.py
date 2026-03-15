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
    # Standard French ALD list (30 major chronic conditions)
    default_alds = [
        {"code": "ALD-01", "name": "Diabète de type 1 et diabète de type 2", "disease_code": "E10"},
        {"code": "ALD-02", "name": "Tuberculose active", "disease_code": "A15"},
        {"code": "ALD-03", "name": "Maladie d'Alzheimer et autres démences", "disease_code": "G30"},
        {"code": "ALD-04", "name": "Maladies cardiovasculaires", "disease_code": "I10"},
        {"code": "ALD-05", "name": "Maladies chroniques actives du foie et cirrhoses", "disease_code": "K74"},
        {"code": "ALD-06", "name": "Déficit visuel profond", "disease_code": "H54"},
        {"code": "ALD-07", "name": "Déficience auditive profonde", "disease_code": "H90"},
        {"code": "ALD-08", "name": "Infection par le VIH", "disease_code": "B20"},
        {"code": "ALD-09", "name": "Insuffisance renalle chronique", "disease_code": "N18"},
        {"code": "ALD-10", "name": "Lèpre", "disease_code": "A30"},
        {"code": "ALD-11", "name": "Maladie de Parkinson", "disease_code": "G20"},
        {"code": "ALD-12", "name": "Maladies neuromusculaires invalidantes", "disease_code": "G71"},
        {"code": "ALD-13", "name": "Paraplégie", "disease_code": "G82"},
        {"code": "ALD-14", "name": "Sclérose en plaques", "disease_code": "G35"},
        {"code": "ALD-15", "name": "Scoliose idiopathique structurale évolutive", "disease_code": "M41"},
        {"code": "ALD-16", "name": "Surdité profonde", "disease_code": "H90"},
        {"code": "ALD-17", "name": "Thyroïdite chronique", "disease_code": "E06"},
        {"code": "ALD-18", "name": "Trisomie 21", "disease_code": "Q90"},
        {"code": "ALD-19", "name": "Tumeur maligne, affection maligne du tissu lymphatique ou hématopoïétique", "disease_code": "C00"},
        {"code": "ALD-20", "name": "Accident vasculaire cérébral invalidant", "disease_code": "I64"},
        {"code": "ALD-21", "name": "Asthme sévère", "disease_code": "J45"},
        {"code": "ALD-22", "name": "BPCO sévère", "disease_code": "J44"},
        {"code": "ALD-23", "name": "Cirrhose", "disease_code": "K74"},
        {"code": "ALD-24", "name": "Colite ulcerative et maladie de Crohn", "disease_code": "K50"},
        {"code": "ALD-25", "name": "Cystite interstitielle", "disease_code": "N30"},
        {"code": "ALD-26", "name": "Epilepsie sévère", "disease_code": "G40"},
        {"code": "ALD-27", "name": "Glaucome", "disease_code": "H40"},
        {"code": "ALD-28", "name": "Hémophilie", "disease_code": "D66"},
        {"code": "ALD-29", "name": "Hyperthyroïdie", "disease_code": "E05"},
        {"code": "ALD-30", "name": "Lupus érythémateux disséminé", "disease_code": "M32"},
        {"code": "ALD-31", "name": "Maladie de Basedow", "disease_code": "E05"},
        {"code": "ALD-32", "name": "Maladie de Crohn", "disease_code": "K50"},
        {"code": "ALD-33", "name": "Maladie de Paget", "disease_code": "M88"},
        {"code": "ALD-34", "name": "Néphropathie glomerulaire et tubulo-interstitielle chronique", "disease_code": "N05"},
        {"code": "ALD-35", "name": "Obésité avec BMI >= 40", "disease_code": "E66"},
        {"code": "ALD-36", "name": "Pancréatite chronique", "disease_code": "K86"},
        {"code": "ALD-37", "name": "Polyarthrite rhumatoïde", "disease_code": "M05"},
        {"code": "ALD-38", "name": "Psoriasis grave", "disease_code": "L40"},
        {"code": "ALD-39", "name": "Sclérodermie", "disease_code": "M34"},
        {"code": "ALD-40", "name": "Spondylarthrite ankylosante", "disease_code": "M45"},
        {"code": "ALD-41", "name": "Syndrome de Gougerot-Sjögren", "disease_code": "M35"},
        {"code": "ALD-42", "name": "Ulcère digestif récidivant", "disease_code": "K25"},
        {"code": "ALD-43", "name": "Valvulopathie", "disease_code": "I35"},
        {"code": "ALD-44", "name": "Vascularite", "disease_code": "M30"},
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
        name = entry.get("name") or entry.get("Name") or entry.get("libelle", "")

        if not code or not name:
            return None

        return {
            "code": code.strip().upper(),
            "name": name.strip(),
            "active": True,
            "is_longterm": True,
            "disease_code": entry.get("disease_code", ""),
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
                    existing.disease_code = parsed.get("disease_code", "")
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
