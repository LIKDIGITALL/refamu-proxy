"""
Import Service — Async chunked data importer with upsert logic
================================================================
Provides file parsing (Excel/CSV), column auto-mapping, chunked upsert
processing in background threads, and progress tracking via in-memory state.
"""

import csv
import io
import math
import threading
import time
import uuid
import unicodedata
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

import openpyxl

from extensions import db

# ---------------------------------------------------------------------------
# Import job state store (in-memory, thread-safe)
# ---------------------------------------------------------------------------

_lock = threading.Lock()
import_jobs: Dict[str, dict] = {}

JOB_TTL_SECONDS = 3600  # auto-cleanup jobs older than 1h


def _cleanup_old_jobs():
    """Remove completed/failed jobs older than JOB_TTL_SECONDS."""
    now = datetime.utcnow()
    to_remove = []
    for jid, job in import_jobs.items():
        if job["status"] in ("completed", "failed", "cancelled"):
            completed_at = job.get("completed_at")
            if completed_at:
                try:
                    dt = datetime.fromisoformat(completed_at)
                    if (now - dt).total_seconds() > JOB_TTL_SECONDS:
                        to_remove.append(jid)
                except (ValueError, TypeError):
                    pass
    for jid in to_remove:
        import_jobs.pop(jid, None)


# ---------------------------------------------------------------------------
# Upsert key registry — unique constraint columns per model (DB column names)
# ---------------------------------------------------------------------------

def _normalize_import_dimensions(mapped: Dict[str, Any], model_slug: str) -> Dict[str, Any]:
    """Map spreadsheet 2D columns to provider type plus explicit tariff level."""
    if model_slug not in ("tarifs", "sejours"):
        return mapped

    from price_dimension_utils import (
        is_care_level_reference,
        resolve_price_dimensions,
    )

    provider_type = str(
        mapped.get("provider_type")
        or mapped.get("type_prestataire")
        or ""
    ).strip()
    level_ref = str(
        mapped.get("level_reference")
        or mapped.get("niveau_soins")
        or mapped.get("level")
        or ""
    ).strip()
    if not provider_type and level_ref and not is_care_level_reference(level_ref):
        provider_type = level_ref
        level_ref = ""

    dims = resolve_price_dimensions(provider_type, niveau_soins=level_ref or None)
    if dims.get("provider_type"):
        mapped["provider_type"] = dims["provider_type"]
        mapped["type_prestataire"] = dims["provider_type"]
    if dims.get("level_reference"):
        mapped["level_reference"] = dims["level_reference"]
    else:
        mapped.pop("level_reference", None)

    if model_slug == "sejours":
        from hospitalisation_room_types import normalize_type_commodite, parse_room_capacity

        room_name = str(
            mapped.get("room_name")
            or mapped.get("salle_hospitalisation")
            or ""
        ).strip()
        room_type = str(
            mapped.get("type_commodite")
            or mapped.get("room_type")
            or ""
        ).strip()
        if room_type and not room_name and not normalize_type_commodite(room_type):
            room_name = room_type
            room_type = ""
        if room_name:
            mapped["room_name"] = room_name
            mapped["salle_hospitalisation"] = room_name
        type_commodite = normalize_type_commodite(room_type, room_name)
        if type_commodite:
            mapped["type_commodite"] = type_commodite
        parsed_room_min, parsed_room_max = parse_room_capacity(room_name)

        def _to_int_or_none(value):
            if value in (None, ""):
                return None
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return None

        room_min = _to_int_or_none(mapped.get("room_min"))
        if room_min is None:
            room_min = _to_int_or_none(mapped.get("bed_min"))
        room_max = _to_int_or_none(mapped.get("room_max"))
        if room_max is None:
            room_max = _to_int_or_none(mapped.get("bed_max"))
        mapped["room_min"] = room_min if room_min is not None else parsed_room_min
        mapped["room_max"] = room_max if room_max is not None else parsed_room_max
    return mapped


IMPORT_UPSERT_KEYS: Dict[str, List[str]] = {
    "actes": ["code"],
    "produits": ["code"],
    "tarifs": ["entity_type", "entity_code", "type_prestataire", "date_debut"],
    "sejours": ["type_prestataire", "salle_hospitalisation", "libelle_duree_sejour"],
    "prestataires": ["code"],
    "prescripteurs": ["code"],
    "tns-categories": ["code"],
    "tns-actes": ["code"],
    "tns-tarifs": ["acte_id", "type_prestataire"],
    "tns-hospitalisation": ["acte_id"],
    "tns-produits": ["code_produit"],
    "tns-groupes": ["nom"],
    "patients": ["amu_number"],
}

# ---------------------------------------------------------------------------
# Field label aliases for auto-mapping (French labels -> API key)
# Built from admin-model-registry.ts formFields
# ---------------------------------------------------------------------------

FIELD_LABEL_MAP: Dict[str, Dict[str, str]] = {
    "actes": {
        "code": "code", "libelle": "label", "libellé": "label",
        "statut": "status", "article": "group_code",
        "chapitre": "category", "titre": "group",
    },
    "produits": {
        "code": "code", "nom commercial": "label", "nom_commercial": "label",
        "dci": "dci", "forme": "form", "forme pharmaceutique": "form",
        "type": "drug_type",
        "type medicament": "drug_type", "type_medicament": "drug_type",
        "type de medicament": "drug_type", "type de médicament": "drug_type",
        "dosage": "dosage", "groupe therapeutique": "therapeutic_group",
        "groupe_therapeutique": "therapeutic_group",
        "type emballage": "packaging", "type_emballage": "packaging",
        "type d'emballage": "packaging",
        "quantite": "quantity", "quantité": "quantity",
        "quantite de presentation": "quantity",
        "quantité de présentation": "quantity",
        "unite": "presentation_unit", "unité": "presentation_unit",
        "unite de presentation": "presentation_unit",
        "unité de présentation": "presentation_unit",
        "statut": "status",
        "prix public": "public_price", "prix_public": "public_price",
        "pbr": "base_price", "base remboursement": "base_price",
        "base_remboursement": "base_price", "taux": "rate",
        "taux remboursement": "rate", "taux_remboursement": "rate",
    },
    "tarifs": {
        "type entite": "entity_type", "type_entite": "entity_type", "entity_type": "entity_type",
        "code entite": "entity_code", "code_entite": "entity_code", "entity_code": "entity_code",
        "type prestataire": "provider_type", "type_prestataire": "provider_type",
        "niveau soins": "level_reference", "niveau_soins": "level_reference",
        "niveau": "level_reference",
        "base remboursement": "base_price", "base_remboursement": "base_price",
        "taux remboursement": "rate", "taux_remboursement": "rate",
        "part cnss": "inam_share", "part_cnss": "inam_share", "part_inam": "inam_share",
        "part assure": "insured_share", "part_assure": "insured_share",
        "date debut": "start_date", "date_debut": "start_date",
        "date fin": "end_date", "date_fin": "end_date",
    },
    "sejours": {
        "type prestataire": "provider_type", "type_prestataire": "provider_type",
        "niveau soins": "level_reference", "niveau_soins": "level_reference",
        "type commodite": "type_commodite", "type_commodite": "type_commodite",
        "type chambre": "type_commodite", "room_type": "type_commodite",
        "salle hospitalisation": "room_name", "salle_hospitalisation": "room_name",
        "salle": "room_name", "chambre": "room_name", "room_name": "room_name",
        "room min": "room_min", "room_min": "room_min",
        "room max": "room_max", "room_max": "room_max",
        "bed_min": "bed_min", "bed_max": "bed_max",
        "lits min": "room_min", "lits max": "room_max",
        "libelle duree sejour": "duration_name", "libelle_duree_sejour": "duration_name",
        "duree": "duration_name", "durée": "duration_name",
        "jour debut": "duration_min", "jour_debut": "duration_min",
        "jour fin": "duration_max", "jour_fin": "duration_max",
        "base remboursement": "base_price", "base_remboursement": "base_price",
        "taux prise en charge": "rate", "taux_prise_en_charge": "rate", "taux": "rate",
    },
    "prestataires": {
        "code": "code", "reference": "reference", "référence": "reference",
        "nom": "name", "raison sociale": "name",
        "type prestataire": "type", "type_prestataire": "type", "type": "type",
        "secteur": "sector", "secteur d'exercice": "sector",
        "niveau": "level", "niveau de prestation": "level", "niveau_soins": "level",
        "region": "medical_region", "région": "medical_region", "region sanitaire": "medical_region",
        "district sanitaire": "medical_district", "district_sanitaire": "medical_district",
        "statut": "status", "actif": "active",
        "reanimation polyvalente": "can_do_polyvalent_rea", "can_do_polyvalent_rea": "can_do_polyvalent_rea",
        "telephone": "phone", "téléphone": "phone",
        "email": "email", "e-mail": "email",
        "adresse": "address",
        "numero employeur": "insurance_number", "n° employeur": "insurance_number", "numero_employeur": "insurance_number",
        "banque": "bank_name", "nom banque": "bank_name",
        "numero compte": "account_number", "n° compte": "account_number", "numero_compte": "account_number",
        "code agence": "agency_code", "agence_code": "agency_code",
        "nom agence": "agency_name", "agence_nom": "agency_name", "agence": "agency_name",
    },
    "prescripteurs": {
        "code": "code", "nom": "last_name", "prenom": "first_name",
        "prénom": "first_name",
        "specialite": "speciality", "spécialité": "speciality",
        "corps": "category",
        "telephone": "phone", "téléphone": "phone",
        "telephone2": "phone_2", "telephone 2": "phone_2",
        "email": "email", "adresse": "address", "fax": "fax",
        "num carte identite": "id_card_number", "num_carte_identite": "id_card_number",
        "statut": "status",
    },
    "tns-categories": {
        "code": "code", "nom": "nom", "description": "description",
        "parent_id": "parent_id", "type": "type",
    },
    "tns-actes": {
        "code": "code", "libelle": "libelle", "libellé": "libelle",
        "description": "description", "category_id": "category_id",
        "unite": "unite", "unité": "unite", "conditions": "conditions",
        "ordre": "ordre", "actif": "actif", "source_file": "source_file",
    },
    "tns-tarifs": {
        "acte_id": "acte_id", "type prestataire": "type_prestataire",
        "type_prestataire": "type_prestataire",
        "base remboursement": "base_remboursement", "base_remboursement": "base_remboursement",
        "taux prise en charge": "taux_prise_en_charge", "taux_prise_en_charge": "taux_prise_en_charge",
        "statut remboursement": "statut_remboursement", "statut_remboursement": "statut_remboursement",
        "actif": "actif",
    },
    "tns-hospitalisation": {
        "acte_id": "acte_id", "salle hospitalisation": "salle_hospitalisation",
        "salle_hospitalisation": "salle_hospitalisation",
        "type commodite": "type_commodite", "type_commodite": "type_commodite",
        "bed_min": "bed_min", "bed_max": "bed_max", "lits min": "bed_min", "lits max": "bed_max",
        "duree sejour": "duree_sejour", "duree_sejour": "duree_sejour",
        "jour debut": "jour_debut", "jour_debut": "jour_debut",
        "jour fin": "jour_fin", "jour_fin": "jour_fin",
    },
    "tns-produits": {
        "code produit": "code_produit", "code_produit": "code_produit",
        "nom medicament": "nom_medicament", "nom_medicament": "nom_medicament",
        "dci": "dci", "classe": "classe_pharmacotherapeutique",
        "classe_pharmacotherapeutique": "classe_pharmacotherapeutique",
        "forme": "forme", "dosage": "dosage", "quantite": "quantite",
        "quantité": "quantite", "unite": "unite", "unité": "unite",
        "emballage": "emballage", "type produit": "type_produit", "type_produit": "type_produit",
        "prix public": "prix_public", "prix_public": "prix_public",
        "base remboursement": "base_remboursement", "base_remboursement": "base_remboursement",
        "taux remboursement": "taux_remboursement", "taux_remboursement": "taux_remboursement",
        "statut remboursement": "statut_remboursement", "statut_remboursement": "statut_remboursement",
        "actif": "actif",
    },
    "tns-groupes": {
        "nom": "nom", "description": "description", "parent_id": "parent_id",
        "source_type": "source_type", "type source": "source_type",
        "level": "level", "niveau": "level", "ordre": "ordre",
        "visible": "visible",
    },
    "patients": {
        "n° amu": "amu_number", "amu_number": "amu_number", "numero amu": "amu_number",
        "prenom": "first_name", "prénom": "first_name", "first_name": "first_name",
        "nom": "last_name", "last_name": "last_name",
        "nom complet": "full_name", "full_name": "full_name",
        "date de naissance": "birth_date", "birth_date": "birth_date",
        "lieu de naissance": "birth_place", "birth_place": "birth_place",
        "sexe": "sex", "sex": "sex",
        "telephone": "phone", "téléphone": "phone", "phone": "phone",
        "email": "email", "adresse": "address", "address": "address",
        "nationalite": "citizenship", "nationalité": "citizenship",
        "regime": "regime", "régime": "regime",
        "n° carte": "card_number", "card_number": "card_number",
        "type carte": "card_type", "card_type": "card_type",
        "n° assurance": "insurance_number", "insurance_number": "insurance_number",
        "n° employeur": "employer_number", "employer_number": "employer_number",
        "nom employeur": "employer_name", "employer_name": "employer_name",
        "actif": "active", "active": "active",
    },
}

# Fields accepted by the import UI but not stored on the main model table.
# For CNSS products, prices live in `tarifs` with entity_type="medicament".
EXTRA_IMPORT_FIELDS: Dict[str, List[dict]] = {
    "produits": [
        {"key": "public_price", "label": "Prix Public", "required": False, "is_upsert_key": False},
        {"key": "base_price", "label": "PBR", "required": False, "is_upsert_key": False},
        {"key": "rate", "label": "Taux", "required": False, "is_upsert_key": False},
        {"key": "presentation_unit", "label": "Unité de Présentation", "required": False, "is_upsert_key": False},
    ],
}


# ---------------------------------------------------------------------------
# Normalisation helper
# ---------------------------------------------------------------------------

def _normalize(s: str) -> str:
    """Lowercase, strip accents, replace separators with underscores."""
    s = s.strip().lower()
    # Remove accents
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    # Replace common separators
    for ch in (" ", "-", "'", "'"):
        s = s.replace(ch, "_")
    return s


# ---------------------------------------------------------------------------
# File parsing
# ---------------------------------------------------------------------------

def parse_file(file_storage, filename: str) -> Tuple[List[str], List[dict]]:
    """Parse an uploaded file (Excel or CSV) and return (columns, rows).

    Returns:
        columns: list of header names
        rows: list of dicts {column_name: value}
    """
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext in ("xlsx", "xls"):
        return _parse_excel(file_storage)
    elif ext == "csv":
        return _parse_csv(file_storage)
    else:
        raise ValueError(f"Format de fichier non supporté: .{ext}. Utilisez .xlsx, .xls ou .csv")


def _parse_excel(file_storage) -> Tuple[List[str], List[dict]]:
    """Parse Excel file using openpyxl."""
    wb = openpyxl.load_workbook(file_storage, read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)

    # First row = headers
    header_row = next(rows_iter, None)
    if not header_row:
        wb.close()
        raise ValueError("Le fichier est vide ou n'a pas d'en-têtes")

    columns = [str(h).strip() if h is not None else f"Colonne_{i+1}" for i, h in enumerate(header_row)]

    rows = []
    for row_values in rows_iter:
        if all(v is None for v in row_values):
            continue  # skip empty rows
        row_dict = {}
        for i, val in enumerate(row_values):
            if i < len(columns):
                # Convert to string for consistency, keep None as empty
                if val is None:
                    row_dict[columns[i]] = ""
                elif isinstance(val, datetime):
                    row_dict[columns[i]] = val.isoformat()
                else:
                    row_dict[columns[i]] = str(val).strip()
        rows.append(row_dict)

    wb.close()
    return columns, rows


def _parse_csv(file_storage) -> Tuple[List[str], List[dict]]:
    """Parse CSV file with encoding detection."""
    raw = file_storage.read()

    # Try UTF-8 first, then latin-1
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except (UnicodeDecodeError, AttributeError):
            continue
    else:
        raise ValueError("Impossible de décoder le fichier CSV. Vérifiez l'encodage.")

    # Detect delimiter
    sample = text[:4096]
    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel  # fallback to comma

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    columns = reader.fieldnames or []
    columns = [c.strip() for c in columns]

    rows = []
    for row in reader:
        cleaned = {}
        for col in columns:
            val = row.get(col, "")
            cleaned[col] = val.strip() if val else ""
        if any(v for v in cleaned.values()):
            rows.append(cleaned)

    return columns, rows


# ---------------------------------------------------------------------------
# Auto-mapping
# ---------------------------------------------------------------------------

def auto_map_columns(
    file_columns: List[str],
    model_slug: str,
    model_registry: dict,
) -> Dict[str, str]:
    """Auto-map file column headers to API field keys.

    Returns: {file_column: api_key} for matched columns, empty string for unmatched.
    """
    config = model_registry.get(model_slug)
    if not config:
        return {col: "" for col in file_columns}

    field_map = config.get("field_map")
    if field_map:
        valid_api_keys = list(field_map.keys())
        reverse_map = {v: k for k, v in field_map.items()}  # db_col -> api_key
    else:
        writable = config.get("writable", [])
        valid_api_keys = list(writable)
        reverse_map = {}
    valid_api_keys.extend(
        field["key"] for field in EXTRA_IMPORT_FIELDS.get(model_slug, [])
        if field["key"] not in valid_api_keys
    )

    label_map = FIELD_LABEL_MAP.get(model_slug, {})

    mapping = {}
    used_api_keys = set()

    for col in file_columns:
        matched = _match_column(col, valid_api_keys, reverse_map, label_map, used_api_keys)
        if matched and matched not in used_api_keys:
            mapping[col] = matched
            used_api_keys.add(matched)
        else:
            mapping[col] = ""

    return mapping


def _match_column(
    col: str,
    valid_api_keys: List[str],
    reverse_map: Dict[str, str],
    label_map: Dict[str, str],
    used: set,
) -> Optional[str]:
    """Try to match a file column name to an API key."""
    col_lower = col.strip().lower()
    col_norm = _normalize(col)

    # 1. Exact match on API key (case-insensitive)
    for api_key in valid_api_keys:
        if api_key not in used and api_key.lower() == col_lower:
            return api_key

    # 2. Match on DB column name (via reverse_map)
    for db_col, api_key in reverse_map.items():
        if api_key not in used and db_col.lower() == col_lower:
            return api_key

    # 3. Match via label aliases
    matched_via_label = label_map.get(col_lower)
    if matched_via_label and matched_via_label in valid_api_keys and matched_via_label not in used:
        return matched_via_label

    # 4. Normalized match
    for api_key in valid_api_keys:
        if api_key not in used and _normalize(api_key) == col_norm:
            return api_key
    for db_col, api_key in reverse_map.items():
        if api_key not in used and _normalize(db_col) == col_norm:
            return api_key

    # 5. Normalized label alias match
    for label, api_key in label_map.items():
        if api_key not in used and _normalize(label) == col_norm:
            if api_key in valid_api_keys:
                return api_key

    return None


# ---------------------------------------------------------------------------
# Get model field metadata for frontend
# ---------------------------------------------------------------------------

def get_model_fields(model_slug: str, model_registry: dict) -> List[dict]:
    """Return field metadata for the column mapping UI."""
    config = model_registry.get(model_slug)
    if not config:
        return []

    field_map = config.get("field_map")
    if field_map:
        api_keys = list(field_map.keys())
    else:
        api_keys = config.get("writable", [])

    upsert_keys_db = IMPORT_UPSERT_KEYS.get(model_slug, [])

    # Build reverse map to check if an api_key maps to a upsert key
    if field_map:
        reverse = {v: k for k, v in field_map.items()}
    else:
        reverse = {}

    # Determine which API keys correspond to upsert DB columns
    upsert_api_keys = set()
    for db_col in upsert_keys_db:
        if reverse:
            api_key = reverse.get(db_col, db_col)
        else:
            api_key = db_col
        upsert_api_keys.add(api_key)

    # Build labels from FIELD_LABEL_MAP (inverse lookup)
    label_map = FIELD_LABEL_MAP.get(model_slug, {})
    api_to_label = {}
    for label_text, api_key in label_map.items():
        if api_key not in api_to_label:
            # Pick the nicest label (longest, with accents, title-cased)
            api_to_label[api_key] = label_text.replace("_", " ").title()

    fields = []
    for key in api_keys:
        fields.append({
            "key": key,
            "label": api_to_label.get(key, key.replace("_", " ").title()),
            "required": key in upsert_api_keys,
            "is_upsert_key": key in upsert_api_keys,
        })
    fields.extend(EXTRA_IMPORT_FIELDS.get(model_slug, []))

    return fields


# ---------------------------------------------------------------------------
# Value coercion — convert string values to the correct Python type
# ---------------------------------------------------------------------------

_BOOL_TRUE = {"true", "1", "yes", "oui", "vrai", "t", "y", "o"}
_BOOL_FALSE = {"false", "0", "no", "non", "faux", "f", "n"}


def _coerce_value(model_class, db_col: str, value):
    """Coerce a raw (possibly string) value to match the SQLAlchemy column type."""
    import sqlalchemy as sa

    if value is None:
        return value

    # Get the column definition from the model
    col_attr = getattr(model_class, db_col, None)
    if col_attr is None:
        return value

    try:
        col_type = col_attr.property.columns[0].type
    except (AttributeError, IndexError):
        return value

    if isinstance(col_type, sa.Boolean):
        if isinstance(value, bool):
            return value
        s = str(value).strip().lower()
        if s in _BOOL_TRUE:
            return True
        if s in _BOOL_FALSE:
            return False
        return bool(value)  # fallback

    if isinstance(col_type, (sa.Integer, sa.BigInteger, sa.SmallInteger)):
        if isinstance(value, int):
            return value
        try:
            return int(float(str(value).strip()))
        except (ValueError, TypeError):
            return value

    if isinstance(col_type, (sa.Float, sa.Numeric)):
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(str(value).strip().replace(",", "."))
        except (ValueError, TypeError):
            return value

    # String types: ensure str
    if isinstance(col_type, (sa.String, sa.Text)):
        return str(value).strip() if value is not None else value

    return value


def _parse_decimal_import(value) -> Optional[float]:
    """Parse a French/Excel decimal value from an import row."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip().replace("%", "").replace(" ", "").replace(",", ".")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return None


def _normalise_rate(value) -> Optional[float]:
    rate = _parse_decimal_import(value)
    if rate is not None and 0 < rate <= 1:
        return round(rate * 100, 2)
    return rate


def _apply_product_extra_import_fields(product, mapped: Dict[str, Any]):
    if not hasattr(product, "extra_info"):
        return

    updates = {}
    public_price = _parse_decimal_import(mapped.get("public_price"))
    if public_price is not None:
        updates["prix_public"] = public_price

    presentation_unit = str(mapped.get("presentation_unit") or "").strip()
    if presentation_unit:
        updates["unite_presentation"] = presentation_unit

    if updates:
        extra_info = product.extra_info if isinstance(product.extra_info, dict) else {}
        product.extra_info = {**extra_info, **updates}


def _upsert_product_tarif(product, mapped: Dict[str, Any], user_id: Optional[int]):
    """Create or update the CNSS reimbursement tariff for an imported product."""
    base_price = _parse_decimal_import(mapped.get("base_price"))
    rate = _normalise_rate(mapped.get("rate"))
    public_price = _parse_decimal_import(mapped.get("public_price"))
    effective_base = base_price if base_price is not None else public_price

    _apply_product_extra_import_fields(product, mapped)

    if effective_base is None and rate is None:
        return None

    from models import Tarif

    rate_value = rate if rate is not None else 0
    inam_share = round(effective_base * rate_value / 100, 2) if effective_base is not None else None
    insured_share = round(effective_base - inam_share, 2) if effective_base is not None and inam_share is not None else None

    current = Tarif.query.filter_by(
        entity_type="medicament",
        entity_code=product.code,
        type_prestataire=None,
        date_fin=None,
    ).order_by(Tarif.date_debut.desc()).first()

    if current:
        same_values = (
            _parse_decimal_import(current.base_remboursement) == effective_base
            and _normalise_rate(current.taux_remboursement) == rate
            and _parse_decimal_import(current.part_inam) == inam_share
            and _parse_decimal_import(current.part_assure) == insured_share
        )
        if same_values:
            return None
        if current.date_debut == date.today():
            current.base_remboursement = effective_base
            current.taux_remboursement = str(rate) if rate is not None else None
            current.part_inam = inam_share
            current.part_assure = insured_share
            if hasattr(current, "updated_by_id"):
                current.updated_by_id = user_id
            return "update", current
        current.date_fin = date.today()

    tarif = Tarif(
        entity_type="medicament",
        entity_code=product.code,
        type_prestataire=None,
        base_remboursement=effective_base,
        taux_remboursement=str(rate) if rate is not None else None,
        part_inam=inam_share,
        part_assure=insured_share,
        date_debut=date.today(),
    )
    if hasattr(tarif, "created_by_id"):
        tarif.created_by_id = user_id
    if hasattr(tarif, "publish_status"):
        tarif.publish_status = "published"
        if hasattr(tarif, "published_by_id"):
            tarif.published_by_id = user_id
        if hasattr(tarif, "published_at"):
            tarif.published_at = datetime.utcnow()
    db.session.add(tarif)
    return "create", tarif


# ---------------------------------------------------------------------------
# Import worker
# ---------------------------------------------------------------------------

def run_import(app, import_id: str):
    """Background worker: process import in chunks with upsert logic."""
    from admin_api import MODEL_REGISTRY, _safe_set, _log_audit, _notify_subscribers

    with _lock:
        job = import_jobs.get(import_id)
        if not job:
            return

    model_slug = job["model"]
    config = MODEL_REGISTRY.get(model_slug)
    if not config:
        with _lock:
            job["status"] = "failed"
            job["completed_at"] = datetime.utcnow().isoformat()
            job["errors"].append({"row": 0, "field": "model", "message": f"Modèle inconnu: {model_slug}"})
        return

    Model = config["model"]
    field_map = config.get("field_map")
    writable = list(field_map.values()) if field_map else config.get("writable", [])
    to_dict_fn = config["to_dict"]
    tarif_to_dict_fn = MODEL_REGISTRY.get("tarifs", {}).get("to_dict")
    on_create = config.get("on_create")
    on_update = config.get("on_update")

    upsert_keys_db = IMPORT_UPSERT_KEYS.get(model_slug, [])

    # Build API key -> DB column resolver
    if field_map:
        api_to_db = dict(field_map)
        db_to_api = {v: k for k, v in field_map.items()}
    else:
        api_to_db = {f: f for f in writable}
        db_to_api = {f: f for f in writable}

    column_mapping = job["column_mapping"]  # file_col -> api_key
    static_values = job.get("static_values", {})  # api_key -> static_value
    raw_rows = job.get("_raw_rows", [])
    chunk_size = job["chunk_size"]
    user_id = job["user_id"]
    total_rows = len(raw_rows)
    total_chunks = max(1, math.ceil(total_rows / chunk_size))

    with _lock:
        job["status"] = "running"
        job["total_rows"] = total_rows
        job["total_chunks"] = total_chunks
        job["started_at"] = datetime.utcnow().isoformat()

    with app.app_context():
        for chunk_idx in range(total_chunks):
            # Check cancellation
            if job.get("cancel_requested"):
                with _lock:
                    job["status"] = "cancelled"
                    job["completed_at"] = datetime.utcnow().isoformat()
                return

            start = chunk_idx * chunk_size
            end = min(start + chunk_size, total_rows)
            chunk_rows = raw_rows[start:end]

            with _lock:
                job["current_chunk"] = chunk_idx + 1

            chunk_notifications = []

            for row_offset, raw_row in enumerate(chunk_rows):
                row_num = start + row_offset + 1  # 1-based

                # Map file columns to API keys
                mapped = {}
                for file_col, api_key in column_mapping.items():
                    if api_key and file_col in raw_row:
                        val = raw_row[file_col]
                        if val != "":
                            mapped[api_key] = val

                # Apply static values (overridden by file values if both present)
                for api_key, static_val in static_values.items():
                    if api_key not in mapped and static_val != "":
                        mapped[api_key] = static_val

                mapped = _normalize_import_dimensions(mapped, model_slug)

                # Check upsert keys are present
                filter_kwargs = {}
                skip = False
                for db_col in upsert_keys_db:
                    api_key = db_to_api.get(db_col, db_col)
                    val = mapped.get(api_key)
                    if val is None or str(val).strip() == "":
                        with _lock:
                            job["errors"].append({
                                "row": row_num,
                                "field": api_key,
                                "message": f"Clé unique manquante: {api_key}",
                            })
                            job["skipped"] += 1
                            job["processed"] += 1
                            job["progress_pct"] = round(job["processed"] / max(total_rows, 1) * 100, 1)
                        skip = True
                        break
                    filter_kwargs[db_col] = val
                if skip:
                    continue

                # Savepoint per row
                savepoint = db.session.begin_nested()
                try:
                    existing = Model.query.filter_by(**filter_kwargs).first()

                    if existing:
                        # UPDATE
                        if field_map:
                            for api_key, db_col_name in field_map.items():
                                if api_key in mapped and db_col_name not in upsert_keys_db:
                                    _safe_set(existing, db_col_name, _coerce_value(Model, db_col_name, mapped[api_key]))
                        else:
                            for field in writable:
                                if field in mapped and field not in upsert_keys_db:
                                    _safe_set(existing, field, _coerce_value(Model, field, mapped[field]))
                        if hasattr(existing, "updated_by_id"):
                            existing.updated_by_id = user_id
                        if on_update:
                            on_update(existing)
                        tarif_change = None
                        if model_slug == "produits":
                            tarif_change = _upsert_product_tarif(existing, mapped, user_id)
                        db.session.flush()
                        savepoint.commit()
                        chunk_notifications.append(("update", model_slug, existing.id, to_dict_fn(existing)))
                        if tarif_change and tarif_to_dict_fn:
                            tarif_action, tarif = tarif_change
                            chunk_notifications.append(("update", "tarifs", tarif.id, tarif_to_dict_fn(tarif)))
                        with _lock:
                            job["updated"] += 1
                    else:
                        # CREATE
                        item = Model()
                        if field_map:
                            for api_key, db_col_name in field_map.items():
                                if api_key in mapped:
                                    _safe_set(item, db_col_name, _coerce_value(Model, db_col_name, mapped[api_key]))
                        else:
                            for field in writable:
                                if field in mapped:
                                    _safe_set(item, field, _coerce_value(Model, field, mapped[field]))

                        if hasattr(item, "created_by_id"):
                            item.created_by_id = user_id
                        if hasattr(item, "publish_status"):
                            item.publish_status = "published"
                            if hasattr(item, "published_by_id"):
                                item.published_by_id = user_id
                            if hasattr(item, "published_at"):
                                item.published_at = datetime.utcnow()

                        db.session.add(item)
                        db.session.flush()  # get item.id for hooks
                        if on_create:
                            on_create(item)
                        tarif_change = None
                        if model_slug == "produits":
                            tarif_change = _upsert_product_tarif(item, mapped, user_id)
                        db.session.flush()
                        savepoint.commit()
                        chunk_notifications.append(("create", model_slug, item.id, to_dict_fn(item)))
                        if tarif_change and tarif_to_dict_fn:
                            tarif_action, tarif = tarif_change
                            chunk_notifications.append((tarif_action, "tarifs", tarif.id, tarif_to_dict_fn(tarif)))
                        with _lock:
                            job["created"] += 1

                except Exception as e:
                    savepoint.rollback()
                    with _lock:
                        job["errors"].append({
                            "row": row_num,
                            "field": "general",
                            "message": str(e)[:200],
                        })
                        job["skipped"] += 1

                with _lock:
                    job["processed"] += 1
                    job["progress_pct"] = round(job["processed"] / max(total_rows, 1) * 100, 1)

            # Commit the chunk
            try:
                db.session.commit()
                for action, entity_type, record_id, record_data in chunk_notifications:
                    _notify_subscribers(action, entity_type, record_id, record_data)
            except Exception as e:
                db.session.rollback()
                with _lock:
                    job["errors"].append({
                        "row": start + 1,
                        "field": "chunk",
                        "message": f"Erreur commit chunk {chunk_idx + 1}: {str(e)[:200]}",
                    })

    with _lock:
        job["status"] = "completed"
        job["completed_at"] = datetime.utcnow().isoformat()
        job["progress_pct"] = 100.0


def start_import(app, import_id: str) -> threading.Thread:
    """Start the import worker in a background daemon thread."""
    t = threading.Thread(target=run_import, args=(app, import_id), daemon=True)
    t.start()
    return t
