"""
PRESTA+ RAMO Excel import support.

The public PRESTA+ RAMO exports are simple Excel workbooks, but they do not map
1:1 to a single admin model: acts and products also carry price rows, while
hospitalisation has three duration buckets in columns. This module keeps that
source-specific transformation isolated from the generic import UI.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from io import BytesIO
import re
from typing import Any, Callable, Dict, Iterable, Optional
from urllib.parse import parse_qs, urlparse

import openpyxl
import requests

from extensions import db
from hospitalisation_room_types import normalize_type_commodite, parse_room_capacity
from models import ActeMedical, ProduitPharmaceutique, SejourHospitalier, Tarif


DEFAULT_PRESTAPLUS_RAMO_URLS = {
    "actes": "https://prestaplus.inam.tg/Control/exportExcel.php?type=actes",
    "hospitalisation": "https://prestaplus.inam.tg/Control/exportExcel.php?type=hospitalisation",
    "medicaments": "https://prestaplus.inam.tg/Control/exportExcel.php?type=medicaments",
}

SUPPORTED_TYPES = set(DEFAULT_PRESTAPLUS_RAMO_URLS)


@dataclass
class ImportCounters:
    created: int = 0
    updated: int = 0
    skipped: int = 0
    tariffs_created: int = 0
    tariffs_updated: int = 0
    sejours_created: int = 0
    sejours_updated: int = 0

    def to_dict(self) -> Dict[str, int]:
        return {
            "created": self.created,
            "updated": self.updated,
            "skipped": self.skipped,
            "tariffs_created": self.tariffs_created,
            "tariffs_updated": self.tariffs_updated,
            "sejours_created": self.sejours_created,
            "sejours_updated": self.sejours_updated,
        }


def infer_prestaplus_type(source: str, explicit_type: Optional[str] = None) -> str:
    if explicit_type:
        source_type = explicit_type.strip().lower()
        if source_type in SUPPORTED_TYPES:
            return source_type
        raise ValueError(f"Type PRESTA+ non supporté: {explicit_type}")

    parsed = urlparse(source)
    query_type = (parse_qs(parsed.query).get("type") or [""])[0].strip().lower()
    if query_type in SUPPORTED_TYPES:
        return query_type

    lower = source.lower()
    for source_type in SUPPORTED_TYPES:
        if source_type in lower:
            return source_type
    if "actes" in lower or "actes_sante" in lower:
        return "actes"
    if "medicament" in lower:
        return "medicaments"

    raise ValueError("Impossible de détecter le type PRESTA+ depuis la source")


def import_prestaplus_ramo(
    source: str,
    source_type: Optional[str] = None,
    *,
    user_id: Optional[int] = None,
    timeout: int = 120,
    log_audit: Optional[Callable[[str, str, int, Optional[dict]], None]] = None,
) -> Dict[str, Any]:
    detected_type = infer_prestaplus_type(source, source_type)
    content = _read_source(source, timeout=timeout)
    workbook = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
    try:
        worksheet = workbook.active
        headers = _headers(worksheet)
        source_summary = _source_summary(detected_type, worksheet, headers)
        if detected_type == "actes":
            result = _import_actes(worksheet, headers, user_id=user_id)
        elif detected_type == "medicaments":
            result = _import_medicaments(worksheet, headers, user_id=user_id)
        elif detected_type == "hospitalisation":
            result = _import_hospitalisation(worksheet, headers, user_id=user_id)
        else:
            raise ValueError(f"Type PRESTA+ non supporté: {detected_type}")
    finally:
        workbook.close()

    result.update({
        "success": True,
        "source": source,
        "type": detected_type,
        "verification": _verify_import(detected_type, source_summary),
    })
    if log_audit:
        log_audit("update", f"prestaplus_ramo_{detected_type}", 0, result)
    db.session.commit()
    result["published"] = _publish_imported_records(detected_type, source_summary)
    return result


def verify_prestaplus_ramo_database(source_type: str = "all") -> Dict[str, Any]:
    """Validate that the current database contains the latest PRESTA+ RAMO files."""
    if source_type == "all":
        targets = DEFAULT_PRESTAPLUS_RAMO_URLS.items()
    else:
        detected_type = infer_prestaplus_type(source_type, source_type)
        targets = [(detected_type, DEFAULT_PRESTAPLUS_RAMO_URLS[detected_type])]

    results = {}
    for target_type, url in targets:
        try:
            content = _read_source(url, timeout=120)
            workbook = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
            try:
                worksheet = workbook.active
                headers = _headers(worksheet)
                summary = _source_summary(target_type, worksheet, headers)
            finally:
                workbook.close()
            results[target_type] = _verify_import(target_type, summary)
        except Exception as exc:
            results[target_type] = {
                "success": False,
                "source": url,
                "type": target_type,
                "error": str(exc),
            }
    return results


def import_default_prestaplus_ramo(
    source_type: str = "all",
    *,
    user_id: Optional[int] = None,
    timeout: int = 120,
    log_audit: Optional[Callable[[str, str, int, Optional[dict]], None]] = None,
) -> Dict[str, Any]:
    if source_type == "all":
        targets = DEFAULT_PRESTAPLUS_RAMO_URLS.items()
    else:
        detected_type = infer_prestaplus_type(source_type, source_type)
        targets = [(detected_type, DEFAULT_PRESTAPLUS_RAMO_URLS[detected_type])]

    results = {}
    for target_type, url in targets:
        try:
            results[target_type] = import_prestaplus_ramo(
                url,
                target_type,
                user_id=user_id,
                timeout=timeout,
                log_audit=log_audit,
            )
        except Exception as exc:
            db.session.rollback()
            results[target_type] = {
                "success": False,
                "source": url,
                "type": target_type,
                "error": str(exc),
            }
    return results


def _read_source(source: str, *, timeout: int) -> bytes:
    if source.startswith(("http://", "https://")):
        response = requests.get(
            source,
            timeout=timeout,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0 Safari/537.36"
                ),
                "Accept": (
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,"
                    "application/vnd.ms-excel,application/octet-stream,*/*"
                ),
                "Referer": "https://prestaplus.inam.tg/Vue/referentiel_ramo",
            },
        )
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text/html" in content_type.lower() and b"<html" in response.content[:512].lower():
            raise ValueError(
                "PRESTA+ a retourné une page HTML au lieu d'un fichier Excel. "
                "La source est probablement protégée par Cloudflare ou nécessite une session navigateur."
            )
        return response.content

    with open(source, "rb") as fp:
        return fp.read()


def _headers(worksheet) -> Dict[str, int]:
    row = next(worksheet.iter_rows(min_row=1, max_row=1, values_only=True), None)
    if not row:
        raise ValueError("Le fichier PRESTA+ ne contient pas d'en-têtes")
    return {_normalize_header(value): idx for idx, value in enumerate(row)}


def _iter_dict_rows(worksheet, headers: Dict[str, int]) -> Iterable[Dict[str, Any]]:
    keys_by_idx = {idx: key for key, idx in headers.items()}
    for values in worksheet.iter_rows(min_row=2, values_only=True):
        if not values or all(value in (None, "") for value in values):
            continue
        yield {
            key: values[idx] if idx < len(values) else None
            for idx, key in keys_by_idx.items()
        }


def _source_summary(source_type: str, worksheet, headers: Dict[str, int]) -> Dict[str, Any]:
    rows = 0
    skipped = 0
    codes = set()
    sejour_keys = set()

    for row in _iter_dict_rows(worksheet, headers):
        rows += 1
        if source_type == "actes":
            code = _clean_str(row.get("code"))
            label = _clean_str(row.get("libelle_acte"))
            if not code or not label:
                skipped += 1
                continue
            codes.add(code)
        elif source_type == "medicaments":
            code = _clean_str(row.get("code"))
            if not code:
                skipped += 1
                continue
            codes.add(code)
        elif source_type == "hospitalisation":
            room = _clean_str(row.get("chambre"))
            provider = _normalize_provider(row.get("type_prestataire"))
            if not room or not provider:
                skipped += 1
                continue
            for column, duration_name in (
                ("premier_semaine", "Première semaine"),
                ("deuxieme_semaine", "Deuxième semaine"),
                ("a_partir_de_la_troisieme_semaine", "À partir de la troisième semaine"),
            ):
                if _to_decimal(row.get(column)) is None:
                    skipped += 1
                    continue
                sejour_keys.add((provider, room, duration_name))

    return {
        "rows": rows,
        "skipped": skipped,
        "codes": sorted(codes),
        "sejour_keys": sorted(sejour_keys),
    }


def _verify_import(source_type: str, summary: Dict[str, Any]) -> Dict[str, Any]:
    if source_type == "actes":
        return _verify_code_model(
            ActeMedical,
            summary.get("codes", []),
            entity_type="acte",
            source_rows=summary.get("rows", 0),
            source_skipped=summary.get("skipped", 0),
        )
    if source_type == "medicaments":
        return _verify_code_model(
            ProduitPharmaceutique,
            summary.get("codes", []),
            entity_type="medicament",
            source_rows=summary.get("rows", 0),
            source_skipped=summary.get("skipped", 0),
        )
    if source_type == "hospitalisation":
        keys = summary.get("sejour_keys", [])
        existing = SejourHospitalier.query.filter(
            SejourHospitalier.publish_status == "published"
        ).all()
        existing_keys = {
            (item.type_prestataire, item.salle_hospitalisation, item.libelle_duree_sejour)
            for item in existing
        }
        missing = [key for key in keys if tuple(key) not in existing_keys]
        return {
            "success": not missing,
            "source_rows": summary.get("rows", 0),
            "source_skipped": summary.get("skipped", 0),
            "expected_records": len(keys),
            "published_records": len(keys) - len(missing),
            "missing_count": len(missing),
            "missing_sample": [list(key) for key in missing[:10]],
        }
    return {"success": False, "error": f"Type PRESTA+ non supporté: {source_type}"}


def _verify_code_model(Model, codes: Iterable[str], *, entity_type: str, source_rows: int, source_skipped: int) -> Dict[str, Any]:
    code_list = list(codes)
    existing_codes = set()
    for chunk in _chunks(code_list, 500):
        rows = Model.query.filter(
            Model.code.in_(chunk),
            Model.publish_status == "published",
        ).with_entities(Model.code).all()
        existing_codes.update(row[0] for row in rows)

    missing = [code for code in code_list if code not in existing_codes]
    duplicate_groups = Tarif.query.filter(
        Tarif.entity_type == entity_type,
        Tarif.entity_code.in_(code_list),
        Tarif.date_fin.is_(None),
        Tarif.publish_status == "published",
    ).with_entities(
        Tarif.entity_code,
        Tarif.type_prestataire,
        db.func.count(Tarif.id).label("count"),
    ).group_by(
        Tarif.entity_code,
        Tarif.type_prestataire,
    ).having(db.func.count(Tarif.id) > 1).limit(10).all()

    return {
        "success": not missing and not duplicate_groups,
        "source_rows": source_rows,
        "source_skipped": source_skipped,
        "expected_records": len(code_list),
        "published_records": len(existing_codes),
        "missing_count": len(missing),
        "missing_sample": missing[:10],
        "active_tariff_duplicate_count": len(duplicate_groups),
        "active_tariff_duplicate_sample": [
            {
                "code": row.entity_code,
                "type_prestataire": row.type_prestataire,
                "count": row.count,
            }
            for row in duplicate_groups
        ],
    }


def _chunks(values: Iterable[str], size: int) -> Iterable[list]:
    chunk = []
    for value in values:
        chunk.append(value)
        if len(chunk) >= size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def _publish_imported_records(source_type: str, summary: Dict[str, Any]) -> Dict[str, int]:
    try:
        from admin_api import MODEL_REGISTRY, _notify_subscribers
    except Exception:
        return {"count": 0, "errors": 1}

    published = 0
    errors = 0

    if source_type == "actes":
        for chunk in _chunks(summary.get("codes", []), 500):
            records = ActeMedical.query.filter(ActeMedical.code.in_(chunk)).all()
            for record in records:
                try:
                    _notify_subscribers("update", "actes", record.id, None)
                    published += 1
                except Exception:
                    errors += 1
        return {"count": published, "errors": errors}

    if source_type == "medicaments":
        for chunk in _chunks(summary.get("codes", []), 500):
            records = ProduitPharmaceutique.query.filter(
                ProduitPharmaceutique.code.in_(chunk)
            ).all()
            for record in records:
                try:
                    _notify_subscribers("update", "produits", record.id, None)
                    published += 1
                except Exception:
                    errors += 1
        return {"count": published, "errors": errors}

    if source_type == "hospitalisation":
        to_dict = MODEL_REGISTRY["sejours"]["to_dict"]
        for provider, room, duration_name in summary.get("sejour_keys", []):
            record = SejourHospitalier.query.filter_by(
                type_prestataire=provider,
                salle_hospitalisation=room,
                libelle_duree_sejour=duration_name,
            ).first()
            if not record:
                continue
            try:
                _notify_subscribers("update", "sejours", record.id, to_dict(record))
                published += 1
            except Exception:
                errors += 1
        return {"count": published, "errors": errors}

    return {"count": 0, "errors": 0}


def _import_actes(worksheet, headers: Dict[str, int], *, user_id: Optional[int]) -> Dict[str, Any]:
    _require(headers, ["code", "libelle_acte", "type_prestataire", "prix_base_remboursement"])
    counters = ImportCounters()
    now = datetime.utcnow()

    for row in _iter_dict_rows(worksheet, headers):
        code = _clean_str(row.get("code"))
        label = _clean_str(row.get("libelle_acte"))
        if not code or not label:
            counters.skipped += 1
            continue

        acte = ActeMedical.query.filter_by(code=code).first()
        if acte:
            counters.updated += 1
        else:
            acte = ActeMedical(code=code, first_seen_at=now)
            db.session.add(acte)
            counters.created += 1

        acte.libelle = label
        acte.article = _clean_str(row.get("article"))
        acte.chapitre = _clean_str(row.get("chapitre"))
        acte.titre = _clean_str(row.get("titre"))
        acte.statut = _normalize_status(row.get("statut"))
        acte.last_seen_at = now
        _mark_published(acte, user_id, now)
        acte.extra_info = _merge_extra(acte.extra_info, {
            "source": "prestaplus_ramo",
            "population": _clean_str(row.get("population")),
        })
        db.session.flush()

        tariff_action = _upsert_tarif(
            entity_type="acte",
            entity_code=code,
            provider_type=_normalize_provider(row.get("type_prestataire")),
            base_price=_to_decimal(row.get("prix_base_remboursement")),
            rate=_to_decimal(row.get("taux_remboursement")),
            start_date=_to_date(row.get("date_debut")) or date.today(),
            user_id=user_id,
            now=now,
        )
        if tariff_action == "create":
            counters.tariffs_created += 1
        elif tariff_action == "update":
            counters.tariffs_updated += 1

    return counters.to_dict()


def _import_medicaments(worksheet, headers: Dict[str, int], *, user_id: Optional[int]) -> Dict[str, Any]:
    _require(headers, ["code", "nom_commercial"])
    counters = ImportCounters()
    now = datetime.utcnow()

    for row in _iter_dict_rows(worksheet, headers):
        code = _clean_str(row.get("code"))
        if not code:
            counters.skipped += 1
            continue

        product = ProduitPharmaceutique.query.filter_by(code=code).first()
        if product:
            counters.updated += 1
        else:
            product = ProduitPharmaceutique(code=code, first_seen_at=now)
            db.session.add(product)
            counters.created += 1

        product.nom_commercial = _clean_str(row.get("nom_commercial")) or product.nom_commercial
        product.quantite = _clean_str(row.get("quantite_de_presentation")) or product.quantite
        product.dosage = _clean_str(row.get("dosage")) or product.dosage
        product.statut = _normalize_status(row.get("statut")) or product.statut
        product.dci = _clean_str(row.get("dci")) or product.dci
        product.forme = _clean_str(row.get("forme_medicament")) or product.forme
        product.type_medicament = _clean_str(row.get("type_medicament")) or product.type_medicament
        product.groupe_therapeutique = _clean_str(row.get("groupe_therapeutique")) or product.groupe_therapeutique
        product.type_emballage = _clean_str(row.get("type_emballage")) or product.type_emballage
        product.last_seen_at = now
        _mark_published(product, user_id, now)
        product.extra_info = _merge_extra(product.extra_info, {
            "source": "prestaplus_ramo",
            "unite_presentation": _clean_str(row.get("unite_de_presentation")),
            "prix_public": _to_decimal(row.get("prix_public")),
        })
        db.session.flush()

        tariff_action = _upsert_tarif(
            entity_type="medicament",
            entity_code=code,
            provider_type=None,
            base_price=_to_decimal(row.get("base_remboursement")) or _to_decimal(row.get("prix_public")),
            rate=_to_decimal(row.get("taux_prise_en_charge")),
            start_date=date.today(),
            user_id=user_id,
            now=now,
            inam_share=_to_decimal(row.get("part_inam")),
            insured_share=_to_decimal(row.get("part_beneficiaire")),
        )
        if tariff_action == "create":
            counters.tariffs_created += 1
        elif tariff_action == "update":
            counters.tariffs_updated += 1

    return counters.to_dict()


def _import_hospitalisation(worksheet, headers: Dict[str, int], *, user_id: Optional[int]) -> Dict[str, Any]:
    _require(headers, ["chambre", "type_prestataire", "taux_remboursement"])
    counters = ImportCounters()
    now = datetime.utcnow()
    buckets = [
        ("premier_semaine", "Première semaine", 1, 7),
        ("deuxieme_semaine", "Deuxième semaine", 8, 14),
        ("a_partir_de_la_troisieme_semaine", "À partir de la troisième semaine", 15, None),
    ]

    for row in _iter_dict_rows(worksheet, headers):
        room = _clean_str(row.get("chambre"))
        type_commodite = normalize_type_commodite(row.get("type_commodite"), room)
        room_min, room_max = parse_room_capacity(room)
        provider = _normalize_provider(row.get("type_prestataire"))
        rate = _to_decimal(row.get("taux_remboursement")) or Decimal("0")
        if not room or not provider:
            counters.skipped += 1
            continue

        for column, duration_name, day_start, day_end in buckets:
            base_price = _to_decimal(row.get(column))
            if base_price is None:
                counters.skipped += 1
                continue

            sejour = SejourHospitalier.query.filter_by(
                type_prestataire=provider,
                salle_hospitalisation=room,
                libelle_duree_sejour=duration_name,
            ).first()
            if sejour:
                counters.sejours_updated += 1
            else:
                sejour = SejourHospitalier(
                    type_prestataire=provider,
                    salle_hospitalisation=room,
                    libelle_duree_sejour=duration_name,
                )
                db.session.add(sejour)
                counters.sejours_created += 1

            sejour.jour_debut = day_start
            sejour.jour_fin = day_end
            sejour.type_commodite = type_commodite
            sejour.room_min = room_min
            sejour.room_max = room_max
            sejour.base_remboursement = base_price
            sejour.taux_prise_en_charge = rate
            _mark_published(sejour, user_id, now)

    return counters.to_dict()


def _upsert_tarif(
    *,
    entity_type: str,
    entity_code: str,
    provider_type: Optional[str],
    base_price: Optional[Decimal],
    rate: Optional[Decimal],
    start_date: date,
    user_id: Optional[int],
    now: datetime,
    inam_share: Optional[Decimal] = None,
    insured_share: Optional[Decimal] = None,
) -> Optional[str]:
    if base_price is None and rate is None:
        return None

    rate = rate or Decimal("0")
    if base_price is None:
        base_price = Decimal("0")
    if inam_share is None:
        inam_share = (base_price * rate / Decimal("100")).quantize(Decimal("0.01"))
    if insured_share is None:
        insured_share = (base_price - inam_share).quantize(Decimal("0.01"))

    existing_same_date = Tarif.query.filter_by(
        entity_type=entity_type,
        entity_code=entity_code,
        type_prestataire=provider_type,
        date_debut=start_date,
    ).first()

    if existing_same_date:
        existing_same_date.base_remboursement = base_price
        existing_same_date.taux_remboursement = _decimal_to_rate(rate)
        existing_same_date.part_inam = inam_share
        existing_same_date.part_assure = insured_share
        next_tarif = _next_tarif(entity_type, entity_code, provider_type, start_date)
        existing_same_date.date_fin = next_tarif.date_debut - timedelta(days=1) if next_tarif else None
        _close_previous_tarif(entity_type, entity_code, provider_type, start_date)
        _mark_published(existing_same_date, user_id, now, created=False)
        return "update"

    next_tarif = _next_tarif(entity_type, entity_code, provider_type, start_date)
    date_fin = next_tarif.date_debut - timedelta(days=1) if next_tarif else None
    _close_previous_tarif(entity_type, entity_code, provider_type, start_date)

    tarif = Tarif(
        entity_type=entity_type,
        entity_code=entity_code,
        type_prestataire=provider_type,
        base_remboursement=base_price,
        taux_remboursement=_decimal_to_rate(rate),
        part_inam=inam_share,
        part_assure=insured_share,
        date_debut=start_date,
        date_fin=date_fin,
    )
    _mark_published(tarif, user_id, now)
    db.session.add(tarif)
    return "create"


def _next_tarif(
    entity_type: str,
    entity_code: str,
    provider_type: Optional[str],
    start_date: date,
) -> Optional[Tarif]:
    return Tarif.query.filter(
        Tarif.entity_type == entity_type,
        Tarif.entity_code == entity_code,
        Tarif.type_prestataire == provider_type,
        Tarif.date_debut > start_date,
    ).order_by(Tarif.date_debut.asc()).first()


def _close_previous_tarif(
    entity_type: str,
    entity_code: str,
    provider_type: Optional[str],
    start_date: date,
) -> None:
    previous = Tarif.query.filter(
        Tarif.entity_type == entity_type,
        Tarif.entity_code == entity_code,
        Tarif.type_prestataire == provider_type,
        Tarif.date_debut < start_date,
    ).order_by(Tarif.date_debut.desc()).first()
    if previous:
        previous.date_fin = start_date - timedelta(days=1)


def _require(headers: Dict[str, int], keys: Iterable[str]) -> None:
    missing = [key for key in keys if key not in headers]
    if missing:
        raise ValueError(f"Colonnes PRESTA+ manquantes: {', '.join(missing)}")


def _normalize_header(value: Any) -> str:
    text = _strip_accents(str(value or "").strip().lower())
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def _strip_accents(value: str) -> str:
    import unicodedata

    normalized = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def _clean_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _to_decimal(value: Any) -> Optional[Decimal]:
    if value in (None, ""):
        return None
    text = str(value).strip()
    if not text or text.lower() in {"exclus", "exclu", "non", "nan"}:
        return None
    text = text.replace("%", "").replace(" ", "").replace(",", ".")
    try:
        return Decimal(text)
    except (InvalidOperation, ValueError):
        return None


def _to_date(value: Any) -> Optional[date]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(value).strip()[:10], fmt).date()
        except ValueError:
            continue
    return None


def _normalize_status(value: Any) -> Optional[str]:
    text = _clean_str(value)
    if not text:
        return None
    upper = _strip_accents(text).upper()
    if "ENTENTE" in upper:
        return "EP"
    if "REMBOURS" in upper:
        return "REMBOURSABLE"
    return upper


def _normalize_provider(value: Any) -> Optional[str]:
    text = _clean_str(value)
    if not text:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    upper = _strip_accents(text).upper()
    if upper == "USP TYPE I":
        return "USP I"
    if upper == "USP TYPE II":
        return "USP II"
    return text.upper()


def _decimal_to_rate(value: Decimal) -> str:
    normalized = value.normalize()
    text = format(normalized, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _mark_published(record, user_id: Optional[int], now: datetime, *, created: bool = True) -> None:
    if created and hasattr(record, "created_by_id") and not getattr(record, "created_by_id", None):
        record.created_by_id = user_id
    if not created and hasattr(record, "updated_by_id"):
        record.updated_by_id = user_id
    if hasattr(record, "publish_status"):
        record.publish_status = "published"
    if hasattr(record, "published_by_id"):
        record.published_by_id = user_id
    if hasattr(record, "published_at"):
        record.published_at = now


def _merge_extra(current: Any, values: Dict[str, Any]) -> Dict[str, Any]:
    extra = current if isinstance(current, dict) else {}
    cleaned = {key: _json_safe(value) for key, value in values.items() if value is not None}
    return {**extra, **cleaned}


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value
