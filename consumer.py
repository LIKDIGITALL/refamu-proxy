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
    Disease, TypePrestataire,
)
from sqlalchemy import func
from bridge_publisher import publish_diseases_bulk, publish_alds_bulk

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


def mark_published(record):
    """Crawler imports are trusted sources and must be immediately queryable."""
    now = datetime.utcnow()
    if hasattr(record, "publish_status"):
        record.publish_status = "published"
    if hasattr(record, "published_at"):
        record.published_at = now


# ---------------------------------------------------------------------------
# Subscriber notification
# ---------------------------------------------------------------------------

def _notify_change(entity_type: str, action: str, code: str):
    """Notify subscribers of a single record create/update via the publisher service."""
    try:
        import requests as http_requests
        publisher_url = os.getenv("PUBLISHER_URL", "http://localhost:8080")
        api_key = os.getenv("API_KEY", "")
        resp = http_requests.post(
            f"{publisher_url}/publish/notify",
            json={
                "event_type": "data_change",
                "action": action,
                "model": entity_type,
                "record_id": 0,
                "data": {"code": code, "source": "consumer"},
            },
            headers={"X-API-Key": api_key},
            timeout=5,
        )
        if resp.status_code != 200:
            logger.warning(
                f"[notify] {entity_type}.{action}({code}) failed: status={resp.status_code}"
            )
    except Exception as e:
        logger.warning(f"[notify] {entity_type}.{action}({code}) error: {e}")


def _notify_batch(entity_type: str, changes: list):
    """Notify subscribers for a list of (action, code) tuples."""
    for action, code in changes:
        _notify_change(entity_type, action, code)


# ---------------------------------------------------------------------------
# Upsert logic
# ---------------------------------------------------------------------------

def upsert_acte(details: dict):
    """Upsert an acte médical and its tarifs. Returns (action, code) or None."""
    code = details.get("id", "").strip()
    if not code:
        return None

    info = details.get("info", {})

    libelle = info.get("libelle") or info.get("libellé")

    acte = ActeMedical.query.filter_by(code=code).first()
    if acte:
        acte.libelle = libelle or acte.libelle
        acte.statut = info.get("statut") or acte.statut
        acte.article = info.get("article") or acte.article
        acte.chapitre = info.get("chapitre") or acte.chapitre
        acte.titre = info.get("titre") or acte.titre
        if acte.extra_info:
            acte.extra_info = {**acte.extra_info, **{k: v for k, v in info.items() if v}}
        else:
            acte.extra_info = info
        acte.last_seen_at = datetime.utcnow()
        action = "update"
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
        action = "create"

    mark_published(acte)
    # Handle tarifs (SCD Type 2)
    _upsert_tarifs("acte", code, details.get("tarifs", []))
    return (action, code)


def upsert_medicament(details: dict):
    """Upsert a produit pharmaceutique and its tarifs. Returns (action, code) or None."""
    code = details.get("id", "").strip()
    if not code:
        return None

    info = details.get("info", {})

    prod = ProduitPharmaceutique.query.filter_by(code=code).first()
    if prod:
        prod.nom_commercial = info.get("nom_commercial") or info.get("nom") or prod.nom_commercial
        prod.dci = info.get("dci") or prod.dci
        prod.forme = info.get("forme") or prod.forme
        prod.type_medicament = info.get("type_medicament") or info.get("type") or prod.type_medicament
        prod.dosage = info.get("dosage") or prod.dosage
        prod.groupe_therapeutique = info.get("groupe_therapeutique") or prod.groupe_therapeutique
        prod.type_emballage = info.get("type_emballage") or prod.type_emballage
        prod.quantite = info.get("quantite") or prod.quantite
        prod.statut = info.get("statut") or prod.statut
        if prod.extra_info:
            prod.extra_info = {**prod.extra_info, **{k: v for k, v in info.items() if v}}
        else:
            prod.extra_info = info
        prod.last_seen_at = datetime.utcnow()
        action = "update"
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
        action = "create"

    mark_published(prod)
    # Handle tarifs — medicaments have no type_prestataire
    _upsert_tarifs("medicament", code, details.get("tarifs", []))
    return (action, code)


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
            mark_published(active)
            continue

        if active:
            # Close old record
            mark_published(active)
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
        mark_published(new_tarif)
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
    upserted_disease_codes = []
    changes = []  # list of (action, code) for notification
    entity_map = {"actes": "actes", "medicaments": "produits", "pathologies": "diseases"}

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
            result = None
            if module == "actes":
                result = upsert_acte(details)
            elif module == "medicaments":
                result = upsert_medicament(details)
            elif module == "pathologies":
                result = upsert_pathologie(details, item)
                code = details.get("id", "").strip()
                if code:
                    upserted_disease_codes.append(code)

            if result:
                changes.append(result)
            processed += 1
            state.total_processed += 1
        except Exception:
            db.session.rollback()
            logger.exception(f"[{module}] Error upserting {item_id}")

    db.session.commit()

    # Notify subscribers for each create/update
    if changes:
        _notify_batch(entity_map.get(module, module), changes)

    # Publish upserted diseases to bridge
    if upserted_disease_codes:
        diseases = Disease.query.filter(Disease.code.in_(upserted_disease_codes)).all()
        if diseases:
            publish_diseases_bulk(diseases)

    advance_cursor(state, batch_size, total_in_prefix)

    logger.info(
        f"[{module}] Batch done: {processed}/{len(batch)} items processed "
        f"(total: {state.total_processed}, cycle: {state.cycle_count})"
    )
    return processed


def upsert_pathologie(details: dict, list_item: dict = None):
    """Upsert a disease (pathologie) from PrestaPlus data. Returns (action, code) or None."""
    code = details.get("id", "").strip()
    if not code:
        return None

    info = details.get("info", {})
    li = list_item or {}

    # Prefer detail info, fall back to list columns
    libelle = info.get("libelle") or info.get("libellé") or li.get("libelle")
    chapitre = info.get("chapitre") or li.get("chapitre", "")
    categorie = info.get("categorie") or info.get("catégorie") or li.get("categorie", "")

    # Merge list_item into extra_info for completeness
    merged_info = {**li, **info} if li else info

    disease = Disease.query.filter_by(code=code).first()
    if disease:
        disease.name = libelle or disease.name
        disease.description = chapitre or disease.description
        disease.extra_info = merged_info
        disease.last_seen_at = datetime.utcnow()
        action = "update"
    else:
        disease = Disease(
            code=code,
            name=libelle,
            description=chapitre,
            extra_info=merged_info,
        )
        db.session.add(disease)
        action = "create"
    mark_published(disease)
    return (action, code)


def upsert_prestataire(data: dict):
    """Upsert a prestataire conventionné. Returns (action, code) or None."""
    code = (data.get("code") or "").strip()
    if not code:
        return None

    def _resolve_niveau_soins(type_prestataire, niveau_soins):
        explicit = str(niveau_soins or "").strip()
        if explicit:
            return explicit
        type_name = str(type_prestataire or "").strip()
        if not type_name:
            return ""
        tp = TypePrestataire.query.filter(
            func.upper(TypePrestataire.nom) == type_name.upper()
        ).first()
        return str(tp.niveau_soins) if tp else ""

    prest = Prestataire.query.filter_by(code=code).first()
    if prest:
        prest.nom = data.get("nom") or prest.nom
        prest.type_prestataire = data.get("type_prestataire") or prest.type_prestataire
        prest.secteur = data.get("secteur") or prest.secteur
        prest.niveau_soins = (
            data.get("niveau_soins")
            or prest.niveau_soins
            or _resolve_niveau_soins(prest.type_prestataire, None)
        )
        prest.region = data.get("region") or prest.region
        prest.district_sanitaire = data.get("district_sanitaire") or prest.district_sanitaire
        prest.statut = data.get("statut") or prest.statut
        if "actif" in data and data["actif"] is not None:
            prest.actif = data["actif"]
        if "can_do_polyvalent_rea" in data and data["can_do_polyvalent_rea"] is not None:
            prest.can_do_polyvalent_rea = data["can_do_polyvalent_rea"]
        prest.telephone = data.get("telephone") or prest.telephone
        prest.email = data.get("email") or prest.email
        prest.adresse = data.get("adresse") or prest.adresse
        prest.numero_employeur = data.get("numero_employeur") or prest.numero_employeur
        prest.banque = data.get("banque") or prest.banque
        prest.numero_compte = data.get("numero_compte") or prest.numero_compte
        prest.agence_code = data.get("agence_code") or prest.agence_code
        prest.agence_nom = data.get("agence_nom") or prest.agence_nom
        if data.get("reference"):
            prest.reference = data["reference"]
        if prest.extra_info:
            prest.extra_info = {**prest.extra_info, **{k: v for k, v in data.items() if v}}
        else:
            prest.extra_info = data
        prest.last_seen_at = datetime.utcnow()
        action = "update"
    else:
        prest = Prestataire(
            code=code,
            reference=data.get("reference"),
            nom=data.get("nom"),
            type_prestataire=data.get("type_prestataire"),
            secteur=data.get("secteur"),
            niveau_soins=_resolve_niveau_soins(
                data.get("type_prestataire"),
                data.get("niveau_soins"),
            ),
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
        action = "create"
    mark_published(prest)
    return (action, code)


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
    changes = []
    for item in all_items:
        try:
            result = upsert_prestataire(item)
            if result:
                changes.append(result)
            processed += 1
        except Exception:
            db.session.rollback()
            logger.exception(f"[prestataires] Error upserting {item.get('code', '?')}")

    db.session.commit()

    # Notify subscribers for each create/update
    if changes:
        _notify_batch("prestataires", changes)

    logger.info(f"[prestataires] Done: {processed}/{len(all_items)} prestataires upserted")
    return processed


def process_icd(icd_version: str = "both"):
    """
    Fetch and upsert diseases from ICD-10 and ICD-11 reference data.

    This is typically run less frequently than other modules (e.g., weekly)
    since ICD reference data doesn't change often.
    """
    from import_icd import import_icd10, import_icd11

    logger.info(f"[icd] Fetching ICD data (version: {icd_version})...")

    try:
        if icd_version in ("both", "icd10"):
            logger.info("[icd] Importing ICD-10...")
            result_icd10 = import_icd10(db.session, dry_run=False)
            imported_icd10 = result_icd10.get('imported', 0)
            updated_icd10 = result_icd10.get('updated', 0)
            logger.info(f"[icd] ICD-10 done: {imported_icd10} imported, {updated_icd10} updated")

            # Publish to bridge + notify subscribers
            if imported_icd10 > 0 or updated_icd10 > 0:
                _notify_change("diseases", "create" if imported_icd10 > 0 else "update", "icd10-batch")
                from models import Disease
                diseases = Disease.query.filter_by(icd_version='icd10').limit(1000).all()
                if diseases:
                    disease_list = [{'code': d.code, 'name': d.name, 'description': d.description,
                                   'icd_version': d.icd_version, 'icd_year': d.icd_year,
                                   'active': d.active, 'is_longterm': d.is_longterm} for d in diseases]
                    try:
                        publish_diseases_bulk(disease_list)
                        logger.info(f"[icd] Published {len(disease_list)} ICD-10 diseases to bridge")
                    except Exception as e:
                        logger.warning(f"[icd] Failed to publish ICD-10 diseases to bridge: {e}")

        if icd_version in ("both", "icd11"):
            logger.info("[icd] Importing ICD-11...")
            result_icd11 = import_icd11(db.session, dry_run=False)
            imported_icd11 = result_icd11.get('imported', 0)
            updated_icd11 = result_icd11.get('updated', 0)
            logger.info(f"[icd] ICD-11 done: {imported_icd11} imported, {updated_icd11} updated")

            # Publish to bridge + notify subscribers
            if imported_icd11 > 0 or updated_icd11 > 0:
                _notify_change("diseases", "create" if imported_icd11 > 0 else "update", "icd11-batch")
                from models import Disease
                diseases = Disease.query.filter_by(icd_version='icd11').limit(1000).all()
                if diseases:
                    disease_list = [{'code': d.code, 'name': d.name, 'description': d.description,
                                   'icd_version': d.icd_version, 'icd_year': d.icd_year,
                                   'active': d.active, 'is_longterm': d.is_longterm} for d in diseases]
                    try:
                        publish_diseases_bulk(disease_list)
                        logger.info(f"[icd] Published {len(disease_list)} ICD-11 diseases to bridge")
                    except Exception as e:
                        logger.warning(f"[icd] Failed to publish ICD-11 diseases to bridge: {e}")

        return True
    except Exception:
        logger.exception("[icd] Error importing ICD data")
        return False


# Track last ICD sync to run less frequently
_last_icd_sync = None

# Track last ALD sync
_last_ald_sync = None

# Track last patient CARDAMU DB sync
_last_patient_cardamu_sync = None

# Track last PRESTA+ RAMO Excel sync
_last_prestaplus_ramo_sync = None


def process_ald():
    """
    Fetch and upsert ALD (Affections Longue Durée) reference data.

    ALDs are imported less frequently as they rarely change.
    """
    from import_ald import import_ald

    logger.info("[ald] Fetching ALD reference data...")

    try:
        result = import_ald(db.session, dry_run=False)
        imported = result.get('imported', 0)
        updated = result.get('updated', 0)
        logger.info(f"[ald] Import done: {imported} imported, {updated} updated")

        # Notify subscribers + publish to bridge
        if imported > 0 or updated > 0:
            _notify_change("ald", "create" if imported > 0 else "update", "ald-batch")
            from models import AldRef
            alds = AldRef.query.limit(500).all()
            if alds:
                ald_list = [{'code': a.code, 'name': a.name, 'active': a.active,
                           'is_longterm': a.is_longterm, 'disease_code': a.disease_code} for a in alds]
                try:
                    publish_alds_bulk(ald_list)
                    logger.info(f"[ald] Published {len(ald_list)} ALDs to bridge")
                except Exception as e:
                    logger.warning(f"[ald] Failed to publish ALDs to bridge: {e}")

        return True
    except Exception:
        logger.exception("[ald] Error importing ALD data")
        return False


def process_prestaplus_ramo():
    """Download PRESTA+ RAMO Excel files, import them, and verify DB coverage."""
    from prestaplus_ramo_import import import_default_prestaplus_ramo

    logger.info("[prestaplus_ramo] Downloading RAMO Excel exports...")
    result = import_default_prestaplus_ramo("all", timeout=max(Config.REQUEST_TIMEOUT, 120))

    notify_map = {
        "actes": "actes",
        "medicaments": "produits",
        "hospitalisation": "sejours",
    }
    for source_type, payload in result.items():
        if not payload.get("success"):
            logger.error("[prestaplus_ramo] %s failed: %s", source_type, payload.get("error"))
            continue

        verification = payload.get("verification") or {}
        if verification.get("success"):
            logger.info("[prestaplus_ramo] %s imported and verified: %s", source_type, verification)
        else:
            logger.warning("[prestaplus_ramo] %s imported with verification warnings: %s", source_type, verification)

        _notify_change(notify_map.get(source_type, source_type), "update", "prestaplus-ramo-batch")

    return result


def run_consumer():
    """Main consumer loop."""
    global _last_icd_sync, _last_ald_sync, _last_patient_cardamu_sync, _last_prestaplus_ramo_sync
    app = create_app()
    interval = Config.CONSUMER_INTERVAL_SECONDS
    batch_size = Config.CONSUMER_BATCH_SIZE
    modules = ["actes", "medicaments", "pathologies"]

    logger.info(
        "Consumer starting: interval=%ss, batch=%s, modules=%s, ramo_enabled=%s, ramo_interval=%sh",
        interval,
        batch_size,
        modules,
        Config.PRESTAPLUS_RAMO_SYNC_ENABLED,
        Config.PRESTAPLUS_RAMO_SYNC_INTERVAL_HOURS,
    )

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

            # ICD: run once per day (not every cycle)
            global _last_icd_sync, _last_ald_sync, _last_patient_cardamu_sync, _last_prestaplus_ramo_sync
            from datetime import datetime, timedelta
            now = datetime.utcnow()

            if Config.PRESTAPLUS_RAMO_SYNC_ENABLED:
                if _last_prestaplus_ramo_sync is None and not Config.PRESTAPLUS_RAMO_SYNC_ON_START:
                    _last_prestaplus_ramo_sync = now
                should_sync_ramo = (
                    (_last_prestaplus_ramo_sync is None and Config.PRESTAPLUS_RAMO_SYNC_ON_START)
                    or (
                        _last_prestaplus_ramo_sync is not None
                        and (now - _last_prestaplus_ramo_sync) > timedelta(hours=Config.PRESTAPLUS_RAMO_SYNC_INTERVAL_HOURS)
                    )
                )
                if should_sync_ramo:
                    try:
                        process_prestaplus_ramo()
                        _last_prestaplus_ramo_sync = now
                    except Exception:
                        logger.exception("Unexpected error processing PRESTA+ RAMO Excel exports")

            if _last_icd_sync is None or (now - _last_icd_sync) > timedelta(hours=Config.ICD_SYNC_INTERVAL_HOURS):
                try:
                    process_icd("both")
                    _last_icd_sync = now
                except Exception:
                    logger.exception("Unexpected error processing ICD")

            # ALD: run once per day (similar to ICD, rare changes)
            if _last_ald_sync is None or (now - _last_ald_sync) > timedelta(hours=Config.ICD_SYNC_INTERVAL_HOURS):
                try:
                    process_ald()
                    _last_ald_sync = now
                except Exception:
                    logger.exception("Unexpected error processing ALD")

            # Patient sync from CARDAMU DB: run once per day
            # Syncs patients via direct PostgreSQL connection
            if _last_patient_cardamu_sync is None or (now - _last_patient_cardamu_sync) > timedelta(hours=Config.ICD_SYNC_INTERVAL_HOURS):
                try:
                    from patient_sync import sync_by_date_range
                    # Sync patients modified in the last 7 days
                    result = sync_by_date_range(db.session, days=7, dry_run=False)
                    logger.info(f"[patient_cardamu_sync] Delta sync complete: {result.get('total_imported', 0)} imported, {result.get('total_updated', 0)} updated")
                    _last_patient_cardamu_sync = now
                except Exception:
                    logger.exception("Unexpected error processing patient CARDAMU sync")

            logger.info(f"Sleeping {interval}s until next run...")
            time.sleep(interval)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    run_consumer()
