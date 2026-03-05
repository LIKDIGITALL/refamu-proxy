"""
PrestaPlus Consumer — Background crawler
==========================================
Fetches actes and medicaments from prestaplus.inam.tg every N minutes,
cycling through prefixes A-Z and 0-9 in batches.

Stores data in PostgreSQL with SCD Type 2 price history tracking:
- When a new price is seen → insert a new tarif record (date_debut=today)
- When a price changes → close the old record (date_fin=today), insert new
- When the same price exists → skip (just update last_seen_at)

Usage:
    python consumer.py
"""

import os
import sys
import time
import string
import logging
from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from app import create_app, PrestaPlusFetcher, INAMPrestataireFetcher, ExternalServiceError
from config import Config
from extensions import db
from models import (
    ActeMedical, ProduitPharmaceutique, Tarif, ConsumerState, Prestataire,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("prestaplus-consumer")

# All prefixes to cycle through
PREFIXES = list(string.ascii_uppercase) + [str(d) for d in range(10)]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def to_decimal(val):
    """Convert a value to Decimal for price comparison, or None."""
    if val is None or val == "":
        return None
    try:
        return Decimal(str(val))
    except (InvalidOperation, ValueError):
        return None


def prices_match(tarif_row, db_tarif):
    """Compare a parsed tarif dict with a Tarif DB record."""
    return (
        to_decimal(tarif_row.get("base_remboursement")) == (db_tarif.base_remboursement and Decimal(str(db_tarif.base_remboursement)))
        and tarif_row.get("taux_remboursement", "") == (db_tarif.taux_remboursement or "")
        and to_decimal(tarif_row.get("part_inam")) == (db_tarif.part_inam and Decimal(str(db_tarif.part_inam)))
        and to_decimal(tarif_row.get("part_assure")) == (db_tarif.part_assure and Decimal(str(db_tarif.part_assure)))
    )


# ---------------------------------------------------------------------------
# Upsert logic
# ---------------------------------------------------------------------------

def upsert_acte(details: dict):
    """Upsert an acte médical and its tarifs."""
    code = details.get("id", "").strip()
    if not code:
        return

    info = details.get("info", {})

    libelle = info.get("libelle") or info.get("libellé")

    acte = ActeMedical.query.filter_by(code=code).first()
    if acte:
        acte.libelle = libelle or acte.libelle
        acte.statut = info.get("statut", acte.statut)
        acte.article = info.get("article", acte.article)
        acte.chapitre = info.get("chapitre", acte.chapitre)
        acte.titre = info.get("titre", acte.titre)
        acte.extra_info = info
        acte.last_seen_at = datetime.utcnow()
    else:
        acte = ActeMedical(
            code=code,
            libelle=libelle,
            statut=info.get("statut"),
            article=info.get("article"),
            chapitre=info.get("chapitre"),
            titre=info.get("titre"),
            extra_info=info,
        )
        db.session.add(acte)

    # Handle tarifs (SCD Type 2)
    _upsert_tarifs("acte", code, details.get("tarifs", []))


def upsert_medicament(details: dict):
    """Upsert a produit pharmaceutique and its tarifs."""
    code = details.get("id", "").strip()
    if not code:
        return

    info = details.get("info", {})

    prod = ProduitPharmaceutique.query.filter_by(code=code).first()
    if prod:
        prod.nom_commercial = info.get("nom_commercial") or info.get("nom", prod.nom_commercial)
        prod.dci = info.get("dci", prod.dci)
        prod.forme = info.get("forme", prod.forme)
        prod.type_medicament = info.get("type_medicament") or info.get("type", prod.type_medicament)
        prod.dosage = info.get("dosage", prod.dosage)
        prod.groupe_therapeutique = info.get("groupe_therapeutique", prod.groupe_therapeutique)
        prod.type_emballage = info.get("type_emballage", prod.type_emballage)
        prod.quantite = info.get("quantite", prod.quantite)
        prod.statut = info.get("statut", prod.statut)
        prod.extra_info = info
        prod.last_seen_at = datetime.utcnow()
    else:
        prod = ProduitPharmaceutique(
            code=code,
            nom_commercial=info.get("nom_commercial") or info.get("nom"),
            dci=info.get("dci"),
            forme=info.get("forme"),
            type_medicament=info.get("type_medicament") or info.get("type"),
            dosage=info.get("dosage"),
            groupe_therapeutique=info.get("groupe_therapeutique"),
            type_emballage=info.get("type_emballage"),
            quantite=info.get("quantite"),
            statut=info.get("statut"),
            extra_info=info,
        )
        db.session.add(prod)

    # Handle tarifs — medicaments have no type_prestataire
    _upsert_tarifs("medicament", code, details.get("tarifs", []))


def _upsert_tarifs(entity_type: str, entity_code: str, tarifs: list):
    """
    SCD Type 2 price tracking.

    For each tarif row from the scraped data:
    1. Find the currently active DB record (date_fin IS NULL) matching
       entity_type + entity_code + type_prestataire
    2. If no active record → insert new (date_debut = today)
    3. If active record with same prices → skip
    4. If active record with different prices → close it (date_fin = today),
       insert new record (date_debut = today)
    """
    today = date.today()

    for t in tarifs:
        type_prest = t.get("type_prestataire")  # None for medicaments

        # Find current active tarif
        active = Tarif.query.filter_by(
            entity_type=entity_type,
            entity_code=entity_code,
            type_prestataire=type_prest,
            date_fin=None,
        ).first()

        if active and prices_match(t, active):
            # Prices unchanged — nothing to do
            continue

        if active:
            # Close old record
            active.date_fin = today
            logger.info(
                f"Price changed for {entity_type} {entity_code} "
                f"(prestataire={type_prest}): closing old tarif #{active.id}"
            )

        # Insert new tarif
        new_tarif = Tarif(
            entity_type=entity_type,
            entity_code=entity_code,
            type_prestataire=type_prest,
            base_remboursement=to_decimal(t.get("base_remboursement")),
            taux_remboursement=t.get("taux_remboursement"),
            part_inam=to_decimal(t.get("part_inam")),
            part_assure=to_decimal(t.get("part_assure")),
            date_debut=today,
            date_fin=None,
        )
        db.session.add(new_tarif)


# ---------------------------------------------------------------------------
# Consumer loop
# ---------------------------------------------------------------------------

def get_or_create_state(module: str) -> ConsumerState:
    """Get or initialize consumer state for a module."""
    state = ConsumerState.query.filter_by(module=module).first()
    if not state:
        state = ConsumerState(
            module=module,
            current_prefix="A",
            current_offset=0,
            total_processed=0,
            cycle_count=0,
        )
        db.session.add(state)
        db.session.commit()
    return state


def advance_cursor(state: ConsumerState, batch_size: int, list_size: int):
    """Move the cursor forward. Advance to next prefix when done."""
    new_offset = state.current_offset + batch_size

    if new_offset >= list_size:
        # Done with this prefix → move to next
        idx = PREFIXES.index(state.current_prefix) if state.current_prefix in PREFIXES else -1
        if idx + 1 < len(PREFIXES):
            state.current_prefix = PREFIXES[idx + 1]
        else:
            # Full cycle completed → restart from A
            state.current_prefix = PREFIXES[0]
            state.cycle_count += 1
            logger.info(f"[{state.module}] Full cycle #{state.cycle_count} completed!")
        state.current_offset = 0
    else:
        state.current_offset = new_offset

    state.last_run_at = datetime.utcnow()
    db.session.commit()


def process_batch(fetcher: PrestaPlusFetcher, module: str, batch_size: int):
    """Process one batch for a module."""
    state = get_or_create_state(module)
    prefix = state.current_prefix
    offset = state.current_offset

    logger.info(f"[{module}] Processing prefix='{prefix}' offset={offset} batch={batch_size}")

    # Build form data — use the primary param (first key in form_params)
    pmap = Config.MODULES[module].get("form_params", {"code": "code"})
    form = {k: "" for k in pmap}
    primary_key = list(pmap.keys())[0]
    form[primary_key] = prefix

    try:
        all_items = fetcher.fetch_list(module, form)
    except ExternalServiceError as ex:
        logger.error(f"[{module}] Failed to fetch list for prefix '{prefix}': {ex}")
        # Skip to next prefix on persistent errors
        advance_cursor(state, batch_size, 0)
        return 0

    total_in_prefix = len(all_items)
    batch = all_items[offset:offset + batch_size]

    if not batch:
        logger.info(f"[{module}] No items at prefix='{prefix}' offset={offset}, advancing")
        advance_cursor(state, batch_size, 0)
        return 0

    processed = 0
    for item in batch:
        item_id = item.get("detail_id") or item.get("code", "")
        if not item_id:
            continue

        try:
            details = fetcher.fetch_details(module, item_id)
        except ExternalServiceError as ex:
            logger.warning(f"[{module}] Failed to fetch details for {item_id}: {ex}")
            continue

        try:
            if module == "actes":
                upsert_acte(details)
            elif module == "medicaments":
                upsert_medicament(details)

            processed += 1
            state.total_processed += 1
        except Exception:
            db.session.rollback()
            logger.exception(f"[{module}] Error upserting {item_id}")

    db.session.commit()
    advance_cursor(state, batch_size, total_in_prefix)

    logger.info(
        f"[{module}] Batch done: {processed}/{len(batch)} items processed "
        f"(total: {state.total_processed}, cycle: {state.cycle_count})"
    )
    return processed


def upsert_prestataire(data: dict):
    """Upsert a prestataire conventionné."""
    code = (data.get("code") or "").strip()
    if not code:
        return

    prest = Prestataire.query.filter_by(code=code).first()
    if prest:
        prest.nom = data.get("nom", prest.nom)
        prest.type_prestataire = data.get("type_prestataire", prest.type_prestataire)
        prest.secteur = data.get("secteur", prest.secteur)
        prest.niveau_soins = data.get("niveau_soins", prest.niveau_soins)
        prest.region = data.get("region", prest.region)
        prest.district_sanitaire = data.get("district_sanitaire", prest.district_sanitaire)
        prest.statut = data.get("statut", prest.statut)
        if "actif" in data:
            prest.actif = data["actif"]
        if "can_do_polyvalent_rea" in data:
            prest.can_do_polyvalent_rea = data["can_do_polyvalent_rea"]
        prest.telephone = data.get("telephone", prest.telephone)
        prest.email = data.get("email", prest.email)
        prest.adresse = data.get("adresse", prest.adresse)
        prest.numero_employeur = data.get("numero_employeur", prest.numero_employeur)
        prest.banque = data.get("banque", prest.banque)
        prest.numero_compte = data.get("numero_compte", prest.numero_compte)
        prest.agence_code = data.get("agence_code", prest.agence_code)
        prest.agence_nom = data.get("agence_nom", prest.agence_nom)
        if "reference" in data:
            prest.reference = data["reference"]
        prest.extra_info = data
        prest.last_seen_at = datetime.utcnow()
    else:
        prest = Prestataire(
            code=code,
            reference=data.get("reference"),
            nom=data.get("nom"),
            type_prestataire=data.get("type_prestataire"),
            secteur=data.get("secteur"),
            niveau_soins=data.get("niveau_soins"),
            region=data.get("region"),
            district_sanitaire=data.get("district_sanitaire"),
            statut=data.get("statut"),
            actif=data.get("actif", True),
            can_do_polyvalent_rea=data.get("can_do_polyvalent_rea", False),
            telephone=data.get("telephone"),
            email=data.get("email"),
            adresse=data.get("adresse"),
            numero_employeur=data.get("numero_employeur"),
            banque=data.get("banque"),
            numero_compte=data.get("numero_compte"),
            agence_code=data.get("agence_code"),
            agence_nom=data.get("agence_nom"),
            extra_info=data,
        )
        db.session.add(prest)


def process_prestataires():
    """Fetch and upsert all prestataires from www.inam.tg."""
    logger.info("[prestataires] Fetching prestataires conventionnés from INAM...")

    fetcher_instance = INAMPrestataireFetcher(Config)
    try:
        all_items = fetcher_instance.fetch_prestataires()
    except ExternalServiceError as ex:
        logger.error(f"[prestataires] Failed to fetch: {ex}")
        return 0

    logger.info(f"[prestataires] Parsed {len(all_items)} prestataires from page")

    processed = 0
    for item in all_items:
        try:
            upsert_prestataire(item)
            processed += 1
        except Exception:
            db.session.rollback()
            logger.exception(f"[prestataires] Error upserting {item.get('code', '?')}")

    db.session.commit()
    logger.info(f"[prestataires] Done: {processed}/{len(all_items)} prestataires upserted")
    return processed


def run_consumer():
    """Main consumer loop."""
    app = create_app()
    interval = Config.CONSUMER_INTERVAL_SECONDS
    batch_size = Config.CONSUMER_BATCH_SIZE
    modules = ["actes", "medicaments"]

    logger.info(f"Consumer starting: interval={interval}s, batch={batch_size}, modules={modules}")

    with app.app_context():
        while True:
            for module in modules:
                try:
                    fetcher_instance = PrestaPlusFetcher(Config)
                    process_batch(fetcher_instance, module, batch_size)
                except Exception:
                    logger.exception(f"Unexpected error processing {module}")

            # Prestataires: single-page fetch, no prefix cycling needed
            try:
                process_prestataires()
            except Exception:
                logger.exception("Unexpected error processing prestataires")

            logger.info(f"Sleeping {interval}s until next run...")
            time.sleep(interval)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    run_consumer()
