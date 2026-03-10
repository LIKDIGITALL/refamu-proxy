"""
Admin API v2 — CRUD, User Management, API Keys, Publish Workflow
=================================================================
Prefix: /api/v2/admin

Provides full CRUD on all data models with role-based access control
and a validation/publish workflow.
"""

from flask import Blueprint, request, jsonify, g
from datetime import datetime, timedelta, date as date_type
from decimal import Decimal, InvalidOperation
import logging
import os

from sqlalchemy import or_, func
from werkzeug.security import generate_password_hash

from extensions import db
from decorators import jwt_or_api_key_required, role_required, generate_api_key
from models import (
    User, ApiKey, AuditLog,
    ActeMedical, ProduitPharmaceutique, Tarif,
    SejourHospitalier, Prestataire, Prescripteur,
    TypePrestataire, Patient, Subscriber,
)
from tns.models import (
    TnsCategory, TnsActe, TnsActeTarifPrestataire,
    TnsActeHospitalisation, TnsProduitSante, TnsGroupe,
    TnsHistoriqueTarifHospitalisation,
)

admin_bp = Blueprint("admin_api", __name__, url_prefix="/api/v2/admin")


# ---------------------------------------------------------------------------
# Response helper
# ---------------------------------------------------------------------------

def _resp(data=None, message="OK", error=None, code=200):
    body = {
        "success": code < 400,
        "message": error or message,
        "code": code,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "data": data,
    }
    return jsonify(body), code


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def _serialize_value(v):
    """Serialize a value for JSON output."""
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


def _acte_to_dict(a):
    return {
        "id": a.id, "code": a.code, "label": a.libelle,
        "status": a.statut, "group_code": a.article, "category": a.chapitre,
        "group": a.titre, "extra_info": a.extra_info,
        "first_seen_at": _serialize_value(a.first_seen_at),
        "last_seen_at": _serialize_value(a.last_seen_at),
        "publish_status": a.publish_status,
        "created_by_id": a.created_by_id, "updated_by_id": a.updated_by_id,
        "published_by_id": a.published_by_id,
        "published_at": _serialize_value(a.published_at),
    }


def _produit_to_dict(p):
    return {
        "id": p.id, "code": p.code, "label": p.nom_commercial,
        "dci": p.dci, "form": p.forme, "drug_type": p.type_medicament,
        "dosage": p.dosage, "therapeutic_group": p.groupe_therapeutique,
        "packaging": p.type_emballage, "quantity": p.quantite,
        "status": p.statut, "extra_info": p.extra_info,
        "first_seen_at": _serialize_value(p.first_seen_at),
        "last_seen_at": _serialize_value(p.last_seen_at),
        "publish_status": p.publish_status,
        "created_by_id": p.created_by_id, "updated_by_id": p.updated_by_id,
        "published_by_id": p.published_by_id,
        "published_at": _serialize_value(p.published_at),
    }


def _tarif_to_dict(t):
    return {
        "id": t.id, "entity_type": t.entity_type, "entity_code": t.entity_code,
        "level_reference": t.type_prestataire,
        "base_price": float(t.base_remboursement) if t.base_remboursement else None,
        "rate": t.taux_remboursement,
        "inam_share": float(t.part_inam) if t.part_inam else None,
        "insured_share": float(t.part_assure) if t.part_assure else None,
        "start_date": _serialize_value(t.date_debut),
        "end_date": _serialize_value(t.date_fin),
        "publish_status": t.publish_status,
        "created_by_id": t.created_by_id, "updated_by_id": t.updated_by_id,
        "published_by_id": t.published_by_id,
        "published_at": _serialize_value(t.published_at),
    }


def _resolve_level(type_prestataire_name):
    """Resolve type_prestataire name → (level_name, niveau_soins).

    Returns:
        (level_name, niveau_soins) where:
        - level_name = type prestataire name (CHU, CLINIQUE, etc.)
        - niveau_soins = numeric level (1, 2, 3, etc.)
    """
    if not type_prestataire_name:
        return "", ""
    tp = TypePrestataire.query.filter(
        func.upper(TypePrestataire.nom) == type_prestataire_name.upper().strip()
    ).first()
    if tp:
        return type_prestataire_name, tp.niveau_soins
    return type_prestataire_name, type_prestataire_name


def _sejour_to_dict(s):
    from db_api import _parse_room_beds
    room_min, room_max = _parse_room_beds(s.salle_hospitalisation)
    level_name, level_ref = _resolve_level(s.type_prestataire)
    return {
        "id": s.id,
        "level": level_name,
        "level_reference": level_ref,
        "room_type": s.salle_hospitalisation or "",
        "room_name": s.salle_hospitalisation or "",
        "room_min": room_min,
        "room_max": room_max,
        "duration_name": s.libelle_duree_sejour or "",
        "duration_min": s.jour_debut or 0,
        "duration_max": s.jour_fin if s.jour_fin is not None else -1,
        "base_price": float(s.base_remboursement) if s.base_remboursement else 0,
        "rate": float(s.taux_prise_en_charge) if s.taux_prise_en_charge else 0,
        "ref_type": "CNSS",
        "publish_status": s.publish_status,
        "created_by_id": s.created_by_id, "updated_by_id": s.updated_by_id,
        "published_by_id": s.published_by_id,
        "published_at": _serialize_value(s.published_at),
    }


def _prestataire_to_dict(p):
    return {
        "id": p.id, "code": p.code, "reference": p.reference, "name": p.nom,
        "type": p.type_prestataire, "sector": p.secteur, "level": p.niveau_soins,
        "medical_region": p.region, "medical_district": p.district_sanitaire,
        "status": p.statut, "active": p.actif,
        "can_do_polyvalent_rea": p.can_do_polyvalent_rea,
        "phone": p.telephone, "email": p.email, "address": p.adresse,
        "insurance_number": p.numero_employeur,
        "bank_name": p.banque, "account_number": p.numero_compte,
        "agency_code": p.agence_code, "agency_name": p.agence_nom,
        "extra_info": p.extra_info,
        "first_seen_at": _serialize_value(p.first_seen_at),
        "last_seen_at": _serialize_value(p.last_seen_at),
        "publish_status": p.publish_status,
        "created_by_id": p.created_by_id, "updated_by_id": p.updated_by_id,
        "published_by_id": p.published_by_id,
        "published_at": _serialize_value(p.published_at),
    }


def _prescripteur_to_dict(p):
    return {
        "id": p.id, "code": p.code, "last_name": p.nom, "first_name": p.prenom,
        "speciality": p.specialite, "category": p.corps,
        "phone": p.telephone, "phone_2": p.telephone2,
        "email": p.email, "address": p.adresse, "fax": p.fax,
        "id_card_number": p.num_carte_identite, "status": p.statut,
        "publish_status": p.publish_status,
        "created_by_id": p.created_by_id, "updated_by_id": p.updated_by_id,
        "published_by_id": p.published_by_id,
        "published_at": _serialize_value(p.published_at),
    }


def _tns_category_to_dict(c):
    return {
        "id": c.id, "code": c.code, "nom": c.nom, "description": c.description,
        "parent_id": c.parent_id, "type": c.type,
        "publish_status": c.publish_status,
        "created_by_id": c.created_by_id, "updated_by_id": c.updated_by_id,
        "published_by_id": c.published_by_id,
        "published_at": _serialize_value(c.published_at),
    }


def _tns_acte_to_dict(a):
    return {
        "id": a.id, "code": a.code, "libelle": a.libelle,
        "description": a.description, "category_id": a.category_id,
        "unite": a.unite, "conditions": a.conditions,
        "is_section_header": a.is_section_header, "ordre": a.ordre,
        "actif": a.actif, "source_file": a.source_file,
        "publish_status": a.publish_status,
        "created_by_id": a.created_by_id, "updated_by_id": a.updated_by_id,
        "published_by_id": a.published_by_id,
        "published_at": _serialize_value(a.published_at),
    }


def _tns_tarif_to_dict(t):
    return {
        "id": t.id, "acte_id": t.acte_id,
        "type_prestataire": t.type_prestataire,
        "base_remboursement": float(t.base_remboursement) if t.base_remboursement else None,
        "taux_prise_en_charge": float(t.taux_prise_en_charge) if t.taux_prise_en_charge else None,
        "statut_remboursement": t.statut_remboursement, "actif": t.actif,
        "publish_status": t.publish_status,
        "created_by_id": t.created_by_id, "updated_by_id": t.updated_by_id,
        "published_by_id": t.published_by_id,
        "published_at": _serialize_value(t.published_at),
    }


def _tns_hospitalisation_to_dict(h):
    # Fetch pricing: prefer historique_tarifs on the hospitalisation, fallback to acte tarif
    type_prest = None
    base_remb = None
    taux_pc = None
    if h.historique_tarifs:
        ht = h.historique_tarifs[0]  # ordered by date_debut desc
        base_remb = float(ht.base_remboursement) if ht.base_remboursement else None
        taux_pc = float(ht.taux_prise_en_charge) if ht.taux_prise_en_charge else None
    if h.acte and h.acte.tarifs_prestataire:
        tp = h.acte.tarifs_prestataire[0]
        type_prest = tp.type_prestataire
        if base_remb is None:
            base_remb = float(tp.base_remboursement) if tp.base_remboursement else None
        if taux_pc is None:
            taux_pc = float(tp.taux_prise_en_charge) if tp.taux_prise_en_charge else None
    return {
        "id": h.id, "acte_id": h.acte_id,
        "type_prestataire": type_prest,
        "base_remboursement": base_remb,
        "taux_prise_en_charge": taux_pc,
        "salle_hospitalisation": h.salle_hospitalisation,
        "type_commodite": h.type_commodite,
        "bed_min": h.bed_min, "bed_max": h.bed_max,
        "duree_sejour": h.duree_sejour,
        "jour_debut": h.jour_debut, "jour_fin": h.jour_fin,
        "libelle": h.acte.libelle if h.acte else None,
        "publish_status": h.publish_status,
        "created_by_id": h.created_by_id, "updated_by_id": h.updated_by_id,
        "published_by_id": h.published_by_id,
        "published_at": _serialize_value(h.published_at),
    }


def _tns_produit_to_dict(p):
    return {
        "id": p.id, "code_produit": p.code_produit,
        "nom_medicament": p.nom_medicament, "dci": p.dci,
        "classe_pharmacotherapeutique": p.classe_pharmacotherapeutique,
        "forme": p.forme, "dosage": p.dosage, "quantite": p.quantite,
        "unite": p.unite, "emballage": p.emballage, "type_produit": p.type_produit,
        "prix_public": float(p.prix_public) if p.prix_public else None,
        "base_remboursement": float(p.base_remboursement) if p.base_remboursement else None,
        "taux_remboursement": float(p.taux_remboursement) if p.taux_remboursement else None,
        "statut_remboursement": p.statut_remboursement, "actif": p.actif,
        "publish_status": p.publish_status,
        "created_by_id": p.created_by_id, "updated_by_id": p.updated_by_id,
        "published_by_id": p.published_by_id,
        "published_at": _serialize_value(p.published_at),
    }


def _tns_groupe_to_dict(g_obj):
    return {
        "id": g_obj.id, "nom": g_obj.nom, "description": g_obj.description,
        "parent_id": g_obj.parent_id, "source_type": g_obj.source_type,
        "level": g_obj.level, "ordre": g_obj.ordre, "visible": g_obj.visible,
        "publish_status": g_obj.publish_status,
        "created_by_id": g_obj.created_by_id, "updated_by_id": g_obj.updated_by_id,
        "published_by_id": g_obj.published_by_id,
        "published_at": _serialize_value(g_obj.published_at),
    }


def _patient_to_dict(p):
    return {
        "id": p.id, "amu_number": p.amu_number,
        "first_name": p.first_name, "last_name": p.last_name,
        "full_name": p.full_name,
        "birth_date": _serialize_value(p.birth_date),
        "birth_place": p.birth_place, "sex": p.sex,
        "phone": p.phone, "email": p.email, "address": p.address,
        "citizenship": p.citizenship,
        "regime": p.regime, "is_tns": p.is_tns,
        "branch": p.branch, "branch_code": p.branch_code,
        "profile": p.profile, "profile_code": p.profile_code,
        "amu_profile": p.amu_profile, "member_type": p.member_type,
        "card_number": p.card_number, "card_type": p.card_type,
        "insurance_number": p.insurance_number,
        "employer_number": p.employer_number, "employer_name": p.employer_name,
        "main_insured_name": p.main_insured_name,
        "main_insured_card_number": p.main_insured_card_number,
        "family_id": p.family_id, "relation": p.relation, "relation_code": p.relation_code,
        "active": p.active, "is_deceased": p.is_deceased,
        "is_compliant": p.is_compliant,
        "state": p.state, "state_code": p.state_code,
        "blood_type": p.blood_type, "medical_history": p.medical_history,
        "sync_status": p.sync_status,
        "last_sync_date": _serialize_value(p.last_sync_date),
        "extra_info": p.extra_info,
        "created_at": _serialize_value(p.created_at),
        "publish_status": p.publish_status,
        "created_by_id": p.created_by_id, "updated_by_id": p.updated_by_id,
        "published_by_id": p.published_by_id,
        "published_at": _serialize_value(p.published_at),
    }


# ---------------------------------------------------------------------------
# Tarif on_create hook: close previous tarif for same entity + prestataire
# ---------------------------------------------------------------------------

def _tarif_on_create(new_tarif):
    """When a new tarif is created, set date_fin on the previous active tarif
    for the same entity_type + entity_code + type_prestataire."""
    if not new_tarif.date_debut:
        return
    # Parse date_debut if it's a string
    d = new_tarif.date_debut
    if isinstance(d, str):
        try:
            d = datetime.strptime(d, "%Y-%m-%d").date()
        except ValueError:
            return

    prev = Tarif.query.filter(
        Tarif.entity_type == new_tarif.entity_type,
        Tarif.entity_code == new_tarif.entity_code,
        Tarif.type_prestataire == new_tarif.type_prestataire,
        Tarif.id != new_tarif.id,
        Tarif.date_fin.is_(None),
    ).all()

    end_date = d - timedelta(days=1)
    for t in prev:
        t.date_fin = end_date


# ---------------------------------------------------------------------------
# TNS Hospitalisation price hooks
# ---------------------------------------------------------------------------

def _tns_hospi_save_price(hospi, data):
    """Create or update the latest historique_tarifs entry for a TNS hospitalisation."""
    base_remb = data.get("base_remboursement")
    taux_pc = data.get("taux_prise_en_charge")
    if base_remb is None and taux_pc is None:
        return

    # Try to update the latest entry
    if hospi.historique_tarifs:
        ht = hospi.historique_tarifs[0]
        if base_remb is not None:
            ht.base_remboursement = base_remb
        if taux_pc is not None:
            ht.taux_prise_en_charge = taux_pc
    else:
        # Create a new entry
        ht = TnsHistoriqueTarifHospitalisation(
            acte_hospitalisation_id=hospi.id,
            base_remboursement=base_remb or 0,
            taux_prise_en_charge=taux_pc or 0,
            date_debut=date_type.today(),
        )
        db.session.add(ht)


def _tns_hospi_on_create(item):
    """After creating a TNS hospitalisation, save price if provided."""
    data = request.get_json(silent=True) or {}
    _tns_hospi_save_price(item, data)


def _tns_hospi_on_update(item):
    """After updating a TNS hospitalisation, save price if provided."""
    data = request.get_json(silent=True) or {}
    _tns_hospi_save_price(item, data)


# ---------------------------------------------------------------------------
# Model registry
# ---------------------------------------------------------------------------

MODEL_REGISTRY = {
    "actes": {
        "model": ActeMedical,
        "field_map": {
            "code": "code", "label": "libelle", "status": "statut",
            "group_code": "article", "category": "chapitre", "group": "titre",
            "extra_info": "extra_info",
        },
        "search_fields": ["code", "libelle"],
        "to_dict": _acte_to_dict,
    },
    "produits": {
        "model": ProduitPharmaceutique,
        "field_map": {
            "code": "code", "label": "nom_commercial", "dci": "dci",
            "form": "forme", "drug_type": "type_medicament", "dosage": "dosage",
            "therapeutic_group": "groupe_therapeutique", "packaging": "type_emballage",
            "quantity": "quantite", "status": "statut", "extra_info": "extra_info",
        },
        "search_fields": ["code", "nom_commercial", "dci"],
        "to_dict": _produit_to_dict,
    },
    "tarifs": {
        "model": Tarif,
        "field_map": {
            "entity_type": "entity_type", "entity_code": "entity_code",
            "level_reference": "type_prestataire", "base_price": "base_remboursement",
            "rate": "taux_remboursement", "inam_share": "part_inam",
            "insured_share": "part_assure", "start_date": "date_debut", "end_date": "date_fin",
        },
        "search_fields": ["entity_code"],
        "to_dict": _tarif_to_dict,
        "on_create": _tarif_on_create,
    },
    "sejours": {
        "model": SejourHospitalier,
        "field_map": {
            "level_reference": "type_prestataire", "room_type": "salle_hospitalisation",
            "duration_name": "libelle_duree_sejour", "duration_min": "jour_debut",
            "duration_max": "jour_fin", "base_price": "base_remboursement",
            "rate": "taux_prise_en_charge",
        },
        "search_fields": ["type_prestataire", "salle_hospitalisation"],
        "to_dict": _sejour_to_dict,
    },
    "prestataires": {
        "model": Prestataire,
        "field_map": {
            "code": "code", "reference": "reference", "name": "nom",
            "type": "type_prestataire", "sector": "secteur", "level": "niveau_soins",
            "medical_region": "region", "medical_district": "district_sanitaire",
            "status": "statut", "active": "actif",
            "can_do_polyvalent_rea": "can_do_polyvalent_rea",
            "phone": "telephone", "email": "email", "address": "adresse",
            "insurance_number": "numero_employeur",
            "bank_name": "banque", "account_number": "numero_compte",
            "agency_code": "agence_code", "agency_name": "agence_nom",
            "extra_info": "extra_info",
        },
        "search_fields": ["code", "nom"],
        "to_dict": _prestataire_to_dict,
    },
    "prescripteurs": {
        "model": Prescripteur,
        "field_map": {
            "code": "code", "last_name": "nom", "first_name": "prenom",
            "speciality": "specialite", "category": "corps", "phone": "telephone",
            "phone_2": "telephone2", "email": "email", "address": "adresse",
            "fax": "fax", "id_card_number": "num_carte_identite", "status": "statut",
        },
        "search_fields": ["code", "nom", "prenom"],
        "to_dict": _prescripteur_to_dict,
    },
    "tns-categories": {
        "model": TnsCategory,
        "writable": ["code", "nom", "description", "parent_id", "type"],
        "search_fields": ["code", "nom"],
        "to_dict": _tns_category_to_dict,
    },
    "tns-actes": {
        "model": TnsActe,
        "writable": ["code", "libelle", "description", "category_id", "unite",
                      "conditions", "is_section_header", "ordre", "actif", "source_file"],
        "search_fields": ["code", "libelle"],
        "to_dict": _tns_acte_to_dict,
    },
    "tns-tarifs": {
        "model": TnsActeTarifPrestataire,
        "writable": ["acte_id", "type_prestataire", "base_remboursement",
                      "taux_prise_en_charge", "statut_remboursement", "actif", "source_file"],
        "search_fields": ["type_prestataire"],
        "to_dict": _tns_tarif_to_dict,
    },
    "tns-hospitalisation": {
        "model": TnsActeHospitalisation,
        "writable": ["acte_id", "salle_hospitalisation", "type_commodite",
                      "bed_min", "bed_max", "duree_sejour", "jour_debut", "jour_fin"],
        "search_fields": ["salle_hospitalisation", "type_commodite"],
        "to_dict": _tns_hospitalisation_to_dict,
        "on_create": _tns_hospi_on_create,
        "on_update": _tns_hospi_on_update,
    },
    "tns-produits": {
        "model": TnsProduitSante,
        "writable": ["code_produit", "nom_medicament", "dci", "classe_pharmacotherapeutique",
                      "forme", "dosage", "quantite", "unite", "emballage", "type_produit",
                      "prix_public", "base_remboursement", "taux_remboursement",
                      "statut_remboursement", "actif"],
        "search_fields": ["code_produit", "nom_medicament", "dci"],
        "to_dict": _tns_produit_to_dict,
    },
    "tns-groupes": {
        "model": TnsGroupe,
        "writable": ["nom", "description", "parent_id", "source_type", "level", "ordre", "visible"],
        "search_fields": ["nom"],
        "to_dict": _tns_groupe_to_dict,
    },
    "patients": {
        "model": Patient,
        "writable": [
            "amu_number", "first_name", "last_name", "full_name",
            "birth_date", "birth_place", "sex", "phone", "email", "address",
            "citizenship", "regime", "is_tns", "branch", "branch_code",
            "profile", "profile_code", "amu_profile", "member_type",
            "card_number", "card_type", "insurance_number",
            "employer_number", "employer_name",
            "main_insured_name", "main_insured_card_number",
            "family_id", "relation", "relation_code",
            "active", "is_deceased", "is_compliant", "state", "state_code",
            "blood_type", "medical_history",
            "sync_status", "extra_info",
        ],
        "search_fields": ["amu_number", "first_name", "last_name", "insurance_number", "card_number"],
        "to_dict": _patient_to_dict,
    },
}


# ---------------------------------------------------------------------------
# Audit logging
# ---------------------------------------------------------------------------

def _log_audit(action, entity_type, entity_id, changes=None):
    user = getattr(g, "current_user", None)
    log = AuditLog(
        user_id=user.id if user else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        changes=changes,
        ip_address=request.remote_addr,
    )
    db.session.add(log)


def _safe_set(item, field, value):
    """Set a field value with type coercion for Decimal/Date fields."""
    col = item.__class__.__dict__.get(field)
    if col is not None and hasattr(col, "property"):
        col_type = col.property.columns[0].type
        if isinstance(col_type, db.Numeric) and value is not None:
            try:
                value = Decimal(str(value))
            except (InvalidOperation, ValueError):
                pass
    setattr(item, field, value)


_admin_logger = logging.getLogger(__name__)


def _notify_subscribers(action, entity_type, record_id, record_data=None):
    """Send a data change notification to all subscribed clients via the publisher service."""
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
                "record_id": record_id,
                "data": record_data,
            },
            headers={"X-API-Key": api_key},
            timeout=5,
        )
        if resp.status_code == 200:
            _admin_logger.info(
                f"Notification sent: {entity_type}.{action} (id={record_id}) → {resp.json()}"
            )
        else:
            _admin_logger.warning(
                f"Notification failed: {entity_type}.{action} (id={record_id}) → "
                f"status={resp.status_code} body={resp.text}"
            )
    except Exception as e:
        _admin_logger.warning(f"Subscriber notification failed for {entity_type}.{action}: {e}")


# ---------------------------------------------------------------------------
# Generic CRUD registration
# ---------------------------------------------------------------------------

def _register_crud(bp, name, config):
    Model = config["model"]
    field_map = config.get("field_map")  # English API key -> French DB column
    writable = list(field_map.values()) if field_map else config.get("writable", [])
    reverse_map = {v: k for k, v in field_map.items()} if field_map else None
    search_fields = config["search_fields"]
    to_dict = config["to_dict"]
    on_create = config.get("on_create")
    on_update = config.get("on_update")

    def _resolve_db_col(api_key):
        """Map an English API key to its French DB column name."""
        if field_map and api_key in field_map:
            return field_map[api_key]
        return api_key  # fallback: key is already a DB column

    # LIST
    @bp.route(f"/{name}", methods=["GET"], endpoint=f"admin_{name}_list")
    @jwt_or_api_key_required
    @role_required("admin", "manager", "user")
    def list_items():
        page = max(1, int(request.args.get("page", 1)))
        page_size = min(100, max(1, int(request.args.get("page_size", 20))))
        search = request.args.get("search", "").strip()
        status_filter = request.args.get("publish_status", "").strip()

        filter_field = request.args.get("filter_field", "").strip()
        filter_value = request.args.get("filter_value", "").strip()

        # Allowlisted columns for filtering (search_fields + field_map values)
        allowed_filter_cols = set(search_fields or [])
        if field_map:
            allowed_filter_cols.update(field_map.values())

        q = Model.query
        if search and search_fields:
            # Escape LIKE wildcards in user input
            safe_search = search.replace("%", r"\%").replace("_", r"\_")
            conditions = [getattr(Model, f).ilike(f"%{safe_search}%", escape="\\") for f in search_fields if hasattr(Model, f)]
            if conditions:
                q = q.filter(or_(*conditions))
        if status_filter:
            q = q.filter(Model.publish_status == status_filter)
        if filter_field and filter_value:
            db_col = _resolve_db_col(filter_field)
            if db_col in allowed_filter_cols and hasattr(Model, db_col):
                q = q.filter(getattr(Model, db_col) == filter_value)

        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return _resp(data={
            "items": [to_dict(i) for i in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        })

    # GET by ID
    @bp.route(f"/{name}/<int:item_id>", methods=["GET"], endpoint=f"admin_{name}_detail")
    @jwt_or_api_key_required
    @role_required("admin", "manager", "user")
    def get_item(item_id):
        item = db.session.get(Model, item_id)
        if not item:
            return _resp(error="Not found", code=404)
        return _resp(data=to_dict(item))

    # CREATE
    @bp.route(f"/{name}", methods=["POST"], endpoint=f"admin_{name}_create")
    @jwt_or_api_key_required
    @role_required("admin", "manager", "user")
    def create_item():
        data = request.get_json(silent=True) or {}
        item = Model()
        if field_map:
            for api_key, db_col in field_map.items():
                if api_key in data:
                    _safe_set(item, db_col, data[api_key])
        else:
            for field in writable:
                if field in data:
                    _safe_set(item, field, data[field])

        user = g.current_user
        if user.has_any_role("admin", "manager"):
            item.publish_status = "published"
            item.published_by_id = user.id
            item.published_at = datetime.utcnow()
        else:
            item.publish_status = "pending"
        item.created_by_id = user.id

        db.session.add(item)
        db.session.flush()
        if on_create:
            on_create(item)
        _log_audit("create", name, item.id, data)
        db.session.commit()
        item_dict = to_dict(item)
        _notify_subscribers("create", name, item.id, item_dict)
        return _resp(data=item_dict, message="Created", code=201)

    # UPDATE
    @bp.route(f"/{name}/<int:item_id>", methods=["PUT"], endpoint=f"admin_{name}_update")
    @jwt_or_api_key_required
    @role_required("admin", "manager", "user")
    def update_item(item_id):
        item = db.session.get(Model, item_id)
        if not item:
            return _resp(error="Not found", code=404)
        data = request.get_json(silent=True) or {}
        old_values = {}
        if field_map:
            for api_key, db_col in field_map.items():
                if api_key in data:
                    old_val = getattr(item, db_col, None)
                    old_values[api_key] = _serialize_value(old_val)
                    _safe_set(item, db_col, data[api_key])
        else:
            for field in writable:
                if field in data:
                    old_val = getattr(item, field, None)
                    old_values[field] = _serialize_value(old_val)
                    _safe_set(item, field, data[field])

        user = g.current_user
        item.updated_by_id = user.id
        if not user.has_any_role("admin", "manager"):
            item.publish_status = "pending"

        if on_update:
            on_update(item)
        _log_audit("update", name, item.id, {"old": old_values, "new": {k: data[k] for k in old_values if k in data}})
        db.session.commit()
        item_dict = to_dict(item)
        _notify_subscribers("update", name, item.id, item_dict)
        return _resp(data=item_dict, message="Updated")

    # DELETE
    @bp.route(f"/{name}/<int:item_id>", methods=["DELETE"], endpoint=f"admin_{name}_delete")
    @jwt_or_api_key_required
    @role_required("admin", "manager")
    def delete_item(item_id):
        item = db.session.get(Model, item_id)
        if not item:
            return _resp(error="Not found", code=404)
        item_id_copy = item.id
        _log_audit("delete", name, item.id)
        db.session.delete(item)
        db.session.commit()
        _notify_subscribers("delete", name, item_id_copy)
        return _resp(message="Deleted")

    # PUBLISH (approve)
    @bp.route(f"/{name}/<int:item_id>/publish", methods=["POST"], endpoint=f"admin_{name}_publish")
    @jwt_or_api_key_required
    @role_required("admin", "manager")
    def publish_item(item_id):
        item = db.session.get(Model, item_id)
        if not item:
            return _resp(error="Not found", code=404)
        item.publish_status = "published"
        item.published_by_id = g.current_user.id
        item.published_at = datetime.utcnow()
        _log_audit("publish", name, item.id)
        db.session.commit()
        item_dict = to_dict(item)
        _notify_subscribers("publish", name, item.id, item_dict)
        return _resp(data=item_dict, message="Published")

    # REJECT (back to draft)
    @bp.route(f"/{name}/<int:item_id>/reject", methods=["POST"], endpoint=f"admin_{name}_reject")
    @jwt_or_api_key_required
    @role_required("admin", "manager")
    def reject_item(item_id):
        item = db.session.get(Model, item_id)
        if not item:
            return _resp(error="Not found", code=404)
        reason = (request.get_json(silent=True) or {}).get("reason", "")
        item.publish_status = "draft"
        _log_audit("reject", name, item.id, {"reason": reason})
        db.session.commit()
        item_dict = to_dict(item)
        _notify_subscribers("reject", name, item.id, item_dict)
        return _resp(data=item_dict, message="Rejected to draft")


# Register CRUD for all models
for _name, _config in MODEL_REGISTRY.items():
    _register_crud(admin_bp, _name, _config)


# ---------------------------------------------------------------------------
# Pending items dashboard
# ---------------------------------------------------------------------------

@admin_bp.route("/pending", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def pending_items():
    """List all pending records across all model types."""
    result = {}
    for model_name, config in MODEL_REGISTRY.items():
        Model = config["model"]
        count = Model.query.filter_by(publish_status="pending").count()
        if count > 0:
            items = Model.query.filter_by(publish_status="pending").limit(20).all()
            result[model_name] = {
                "count": count,
                "items": [config["to_dict"](i) for i in items],
            }
    return _resp(data=result, message="Pending items")


# ---------------------------------------------------------------------------
# Batch publish
# ---------------------------------------------------------------------------

@admin_bp.route("/batch-publish", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def batch_publish():
    """Publish multiple records. Body: {"items": [{"type": "actes", "id": 1}, ...]}"""
    data = request.get_json(silent=True) or {}
    items_spec = data.get("items", [])
    published = 0
    published_items = []
    for spec in items_spec:
        model_name = spec.get("type")
        item_id = spec.get("id")
        if model_name not in MODEL_REGISTRY:
            continue
        config = MODEL_REGISTRY[model_name]
        Model = config["model"]
        to_dict = config["to_dict"]
        item = db.session.get(Model, item_id)
        if item and hasattr(item, "publish_status"):
            item.publish_status = "published"
            item.published_by_id = g.current_user.id
            item.published_at = datetime.utcnow()
            _log_audit("publish", model_name, item.id)
            published_items.append((model_name, item.id, to_dict(item)))
            published += 1
    db.session.commit()
    for model_name, item_id, item_dict in published_items:
        _notify_subscribers("publish", model_name, item_id, item_dict)
    return _resp(data={"published": published}, message=f"{published} record(s) published")


# ---------------------------------------------------------------------------
# Audit log viewer
# ---------------------------------------------------------------------------

@admin_bp.route("/audit-log", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def audit_log():
    """View audit trail with filters."""
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    entity_type = request.args.get("entity_type", "").strip()
    action = request.args.get("action", "").strip()
    user_id = request.args.get("user_id", "").strip()

    q = AuditLog.query
    if entity_type:
        q = q.filter(AuditLog.entity_type == entity_type)
    if action:
        q = q.filter(AuditLog.action == action)
    if user_id:
        q = q.filter(AuditLog.user_id == int(user_id))

    q = q.order_by(AuditLog.created_at.desc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [{
            "id": l.id,
            "user_id": l.user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "changes": l.changes,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        } for l in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


# ---------------------------------------------------------------------------
# User management (admin only)
# ---------------------------------------------------------------------------

@admin_bp.route("/users", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def list_users():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()

    q = User.query
    if search:
        q = q.filter(User.username.ilike(f"%{search}%"))

    total = q.count()
    users = q.order_by(User.id).offset((page - 1) * page_size).limit(page_size).all()
    return _resp(data={
        "items": [u.to_dict() for u in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@admin_bp.route("/users", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def create_user():
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "")
    roles = data.get("roles", "user")

    if not username or not password:
        return _resp(error="Username and password required", code=400)
    if len(password) < 8:
        return _resp(error="Password must be at least 8 characters", code=400)

    valid_roles = {"admin", "manager", "user", "prestataire"}
    requested = [r.strip() for r in roles.split(",")]
    if not all(r in valid_roles for r in requested):
        return _resp(error=f"Invalid roles. Valid: {', '.join(valid_roles)}", code=400)

    # Privilege check: only admin can assign admin/manager roles
    creator = g.current_user
    privileged_roles = {"admin", "manager"}
    if privileged_roles & set(requested) and not creator.has_any_role("admin"):
        return _resp(
            error="Only admin can assign admin or manager roles", code=403
        )

    if User.query.filter_by(username=username).first():
        return _resp(error="Username already exists", code=409)

    user = User(
        username=username,
        password_hash=generate_password_hash(password),
        roles=",".join(requested),
    )
    db.session.add(user)
    db.session.commit()
    return _resp(data=user.to_dict(), message="User created", code=201)


@admin_bp.route("/users/<int:user_id>", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def get_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return _resp(error="User not found", code=404)
    return _resp(data=user.to_dict())


@admin_bp.route("/users/<int:user_id>", methods=["PUT"])
@jwt_or_api_key_required
@role_required("admin")
def update_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return _resp(error="User not found", code=404)
    data = request.get_json(silent=True) or {}

    if "roles" in data:
        valid_roles = {"admin", "manager", "user", "prestataire"}
        requested = [r.strip() for r in data["roles"].split(",")]
        if all(r in valid_roles for r in requested):
            user.roles = ",".join(requested)

    if "is_active" in data:
        user.is_active = bool(data["is_active"])

    if "password" in data and len(data["password"]) >= 8:
        user.password_hash = generate_password_hash(data["password"])

    db.session.commit()
    return _resp(data=user.to_dict(), message="User updated")


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@jwt_or_api_key_required
@role_required("admin")
def deactivate_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return _resp(error="User not found", code=404)
    user.is_active = False
    db.session.commit()
    return _resp(message=f"User '{user.username}' deactivated")


# ---------------------------------------------------------------------------
# API Key management (admin only)
# ---------------------------------------------------------------------------

@admin_bp.route("/users/<int:user_id>/api-keys", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin")
def list_api_keys(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return _resp(error="User not found", code=404)
    keys = ApiKey.query.filter_by(user_id=user.id).all()
    return _resp(data=[{
        "id": k.id,
        "prefix": k.prefix,
        "label": k.label,
        "is_active": k.is_active,
        "created_at": k.created_at.isoformat() if k.created_at else None,
        "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
        "expires_at": k.expires_at.isoformat() if k.expires_at else None,
    } for k in keys])


@admin_bp.route("/users/<int:user_id>/api-keys", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def create_api_key(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return _resp(error="User not found", code=404)
    if not user.has_role("prestataire"):
        return _resp(error="Only users with 'prestataire' role can have API keys", code=400)

    data = request.get_json(silent=True) or {}
    label = data.get("label", "")

    plain_key, key_hash, prefix = generate_api_key()

    expires_at = None
    if data.get("expires_in_days"):
        from datetime import timedelta
        expires_at = datetime.utcnow() + timedelta(days=int(data["expires_in_days"]))

    api_key = ApiKey(
        user_id=user.id,
        key_hash=key_hash,
        prefix=prefix,
        label=label,
        expires_at=expires_at,
    )
    db.session.add(api_key)
    db.session.commit()

    return _resp(data={
        "id": api_key.id,
        "key": plain_key,
        "prefix": prefix,
        "label": label,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "warning": "Store this key securely. It will not be shown again.",
    }, message="API key created", code=201)


@admin_bp.route("/users/<int:user_id>/api-keys/<int:key_id>", methods=["DELETE"])
@jwt_or_api_key_required
@role_required("admin")
def revoke_api_key(user_id, key_id):
    api_key = ApiKey.query.filter_by(id=key_id, user_id=user_id).first()
    if not api_key:
        return _resp(error="API key not found", code=404)
    api_key.is_active = False
    db.session.commit()
    return _resp(message="API key revoked")


# ---------------------------------------------------------------------------
# Actes Chapitres (categories) management
# ---------------------------------------------------------------------------

@admin_bp.route("/actes/chapitres", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager", "user")
def list_chapitres():
    rows = (
        db.session.query(ActeMedical.chapitre, func.count(ActeMedical.id))
        .filter(ActeMedical.chapitre.isnot(None), ActeMedical.chapitre != "")
        .group_by(ActeMedical.chapitre)
        .order_by(ActeMedical.chapitre)
        .all()
    )
    return _resp(data=[{"chapitre": r[0], "count": r[1]} for r in rows])


@admin_bp.route("/actes/chapitres", methods=["PUT"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def rename_chapitre():
    data = request.get_json(silent=True) or {}
    old_name = (data.get("old_name") or "").strip()
    new_name = (data.get("new_name") or "").strip()
    if not old_name or not new_name:
        return _resp(error="old_name and new_name are required", code=400)
    if old_name == new_name:
        return _resp(error="old_name and new_name must be different", code=400)

    count = ActeMedical.query.filter(ActeMedical.chapitre == old_name).update(
        {ActeMedical.chapitre: new_name}, synchronize_session="fetch"
    )
    db.session.commit()
    _log_audit("update", "chapitre", 0, {"old_name": old_name, "new_name": new_name, "affected": count})
    return _resp(data={"updated": count}, message=f"{count} acte(s) updated")


@admin_bp.route("/actes/chapitres", methods=["DELETE"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def delete_chapitre():
    data = request.get_json(silent=True) or {}
    chapitre = (data.get("chapitre") or "").strip()
    if not chapitre:
        return _resp(error="chapitre is required", code=400)

    count = ActeMedical.query.filter(ActeMedical.chapitre == chapitre).update(
        {ActeMedical.chapitre: None}, synchronize_session="fetch"
    )
    db.session.commit()
    _log_audit("delete", "chapitre", 0, {"chapitre": chapitre, "affected": count})
    return _resp(data={"updated": count}, message=f"{count} acte(s) updated")


@admin_bp.route("/actes/backfill-libelle", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def backfill_actes_libelle():
    """Backfill libelle from extra_info for actes that have no libelle."""
    actes = ActeMedical.query.filter(
        (ActeMedical.libelle.is_(None)) | (ActeMedical.libelle == ""),
        ActeMedical.extra_info.isnot(None),
    ).all()
    count = 0
    for acte in actes:
        info = acte.extra_info if isinstance(acte.extra_info, dict) else {}
        libelle = info.get("libelle") or info.get("libellé")
        if libelle:
            acte.libelle = libelle
            count += 1
    db.session.commit()
    return _resp(data={"updated": count}, message=f"{count} acte(s) backfilled")


# ---------------------------------------------------------------------------
# Update / Sync management
# ---------------------------------------------------------------------------

@admin_bp.route("/update/status", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def update_status():
    """Return consumer state + table row counts."""
    from models import ConsumerState

    # Consumer state
    consumer = {}
    for state in ConsumerState.query.all():
        consumer[state.module] = {
            "current_prefix": state.current_prefix,
            "current_offset": state.current_offset,
            "total_processed": state.total_processed,
            "cycle_count": state.cycle_count,
            "last_run_at": _serialize_value(state.last_run_at),
        }

    # Table counts
    counts = {
        "actes": ActeMedical.query.count(),
        "produits": ProduitPharmaceutique.query.count(),
        "tarifs": Tarif.query.count(),
        "sejours": SejourHospitalier.query.count(),
        "prestataires": Prestataire.query.count(),
        "prescripteurs": Prescripteur.query.count(),
        "patients": Patient.query.count(),
    }

    # TNS counts
    counts["tns_categories"] = TnsCategory.query.count()
    counts["tns_actes"] = TnsActe.query.count()
    counts["tns_tarifs"] = TnsActeTarifPrestataire.query.count()
    counts["tns_hospitalisation"] = TnsActeHospitalisation.query.count()
    counts["tns_produits"] = TnsProduitSante.query.count()
    counts["tns_groupes"] = TnsGroupe.query.count()

    # File availability
    import os
    files = {
        "sejours": {
            "path": "data/Séjour_CategorieChambre_AMU.xlsx",
            "exists": os.path.exists("data/Séjour_CategorieChambre_AMU.xlsx"),
        },
        "prescripteurs": {
            "path": "data/BasePrescripteurs_18022024_INAM.xlsx",
            "exists": os.path.exists("data/BasePrescripteurs_18022024_INAM.xlsx"),
        },
    }

    # TNS files
    try:
        from tns.import_tns import TNS_DEFAULT_FILES
        for key, path in TNS_DEFAULT_FILES.items():
            files[f"tns_{key}"] = {"path": path, "exists": os.path.exists(path)}
    except ImportError:
        pass

    return _resp(data={"consumer": consumer, "counts": counts, "files": files})


@admin_bp.route("/update/consumer-sync", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def consumer_sync():
    """Trigger one batch of consumer sync (actes + medicaments + prestataires)."""
    from consumer import process_batch, process_prestataires
    from app import PrestaPlusFetcher
    from config import Config as AppConfig

    results = {}
    batch_size = AppConfig.CONSUMER_BATCH_SIZE

    for module in ["actes", "medicaments"]:
        try:
            fetcher_instance = PrestaPlusFetcher(AppConfig)
            count = process_batch(fetcher_instance, module, batch_size)
            results[module] = {"success": True, "processed": count}
        except Exception as e:
            results[module] = {"success": False, "error": str(e)}

    try:
        count = process_prestataires()
        results["prestataires"] = {"success": True, "processed": count}
    except Exception as e:
        results["prestataires"] = {"success": False, "error": str(e)}

    return _resp(data=results, message="Synchronisation terminée")


@admin_bp.route("/update/import-sejours", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def import_sejours_endpoint():
    """Re-import séjours hospitaliers from Excel file on disk."""
    import os
    from import_sejours import run_sejours_import

    filepath = "data/Séjour_CategorieChambre_AMU.xlsx"
    if not os.path.exists(filepath):
        return _resp(error=f"Fichier non trouvé: {filepath}", code=404)

    try:
        result = run_sejours_import(filepath)
        _log_audit("update", "sejours", 0, result)
        return _resp(data=result, message=f"{result['imported']} séjours importés")
    except Exception as e:
        return _resp(error=str(e), code=500)


@admin_bp.route("/update/import-prescripteurs", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def import_prescripteurs_endpoint():
    """Re-import prescripteurs from Excel file on disk."""
    import os
    from import_prescripteurs import run_prescripteurs_import

    filepath = "data/BasePrescripteurs_18022024_INAM.xlsx"
    if not os.path.exists(filepath):
        return _resp(error=f"Fichier non trouvé: {filepath}", code=404)

    try:
        result = run_prescripteurs_import(filepath)
        _log_audit("update", "prescripteurs", 0, result)
        return _resp(data=result, message=f"{result['created']} créés, {result['updated']} mis à jour")
    except Exception as e:
        return _resp(error=str(e), code=500)


# ---------------------------------------------------------------------------
# Types Prestataire management
# ---------------------------------------------------------------------------

@admin_bp.route("/tns/cleanup-actes-sans-code", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def cleanup_tns_actes_sans_code():
    """Delete all TNS actes that have no code (section headers / empty rows)."""
    actes = TnsActe.query.filter(
        (TnsActe.code.is_(None)) | (TnsActe.code == "")
    ).all()
    count = len(actes)
    for a in actes:
        db.session.delete(a)
    db.session.commit()
    _log_audit("cleanup", "tns_actes", 0, {"deleted": count, "reason": "no code"})
    return _resp(data={"deleted": count}, message=f"{count} acte(s) TNS sans code supprimés")


@admin_bp.route("/types-prestataire", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager", "user")
def list_types_prestataire():
    types = TypePrestataire.query.order_by(TypePrestataire.niveau_soins, TypePrestataire.nom).all()
    return _resp(data=[
        {"id": t.id, "nom": t.nom, "niveau_soins": t.niveau_soins}
        for t in types
    ])


@admin_bp.route("/types-prestataire", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def create_type_prestataire():
    data = request.get_json(silent=True) or {}
    nom = (data.get("nom") or "").strip()
    if not nom:
        return _resp(error="Le nom est obligatoire", code=400)
    niveau = int(data.get("niveau_soins", 1))

    existing = TypePrestataire.query.filter(func.upper(TypePrestataire.nom) == nom.upper()).first()
    if existing:
        return _resp(error=f"Le type '{nom}' existe déjà", code=409)

    t = TypePrestataire(nom=nom, niveau_soins=niveau)
    db.session.add(t)
    db.session.flush()
    _log_audit("create", "type_prestataire", t.id, {"nom": nom, "niveau_soins": niveau})
    db.session.commit()
    return _resp(data={"id": t.id, "nom": t.nom, "niveau_soins": t.niveau_soins}, code=201)


@admin_bp.route("/types-prestataire/<int:type_id>", methods=["PUT"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def update_type_prestataire(type_id):
    t = db.session.get(TypePrestataire, type_id)
    if not t:
        return _resp(error="Not found", code=404)
    data = request.get_json(silent=True) or {}

    old_nom = t.nom
    if "nom" in data:
        new_nom = (data["nom"] or "").strip()
        if new_nom and new_nom != t.nom:
            dup = TypePrestataire.query.filter(
                func.upper(TypePrestataire.nom) == new_nom.upper(),
                TypePrestataire.id != t.id,
            ).first()
            if dup:
                return _resp(error=f"Le type '{new_nom}' existe déjà", code=409)
            t.nom = new_nom
    if "niveau_soins" in data:
        t.niveau_soins = int(data["niveau_soins"])

    _log_audit("update", "type_prestataire", t.id, {
        "old_nom": old_nom, "nom": t.nom, "niveau_soins": t.niveau_soins
    })
    db.session.commit()
    return _resp(data={"id": t.id, "nom": t.nom, "niveau_soins": t.niveau_soins})


@admin_bp.route("/types-prestataire/<int:type_id>", methods=["DELETE"])
@jwt_or_api_key_required
@role_required("admin")
def delete_type_prestataire(type_id):
    t = db.session.get(TypePrestataire, type_id)
    if not t:
        return _resp(error="Not found", code=404)
    _log_audit("delete", "type_prestataire", t.id, {"nom": t.nom})
    db.session.delete(t)
    db.session.commit()
    return _resp(message=f"Type '{t.nom}' supprimé")


# ---------------------------------------------------------------------------
# Patient import (batch upsert)
# ---------------------------------------------------------------------------

@admin_bp.route("/patients/import", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def import_patients():
    """Batch upsert patients. Body: {"patients": [{...}, ...]}"""
    data = request.get_json(silent=True) or {}
    patients_data = data.get("patients", [])

    if not patients_data:
        return _resp(error="No patients provided", code=400)

    created = 0
    updated = 0
    errors = []

    for idx, pdata in enumerate(patients_data):
        amu_number = (pdata.get("amu_number") or pdata.get("name") or "").strip()
        if not amu_number:
            errors.append({"index": idx, "error": "Missing amu_number"})
            continue

        # Determine regime from is_tns flag
        is_tns = pdata.get("is_tns", False)
        regime = "tns" if is_tns else pdata.get("regime", "cnss")

        existing = Patient.query.filter_by(amu_number=amu_number).first()
        if existing:
            # Update
            for field in [
                "first_name", "last_name", "full_name", "birth_date", "birth_place",
                "sex", "phone", "email", "address", "citizenship",
                "is_tns", "branch", "branch_code", "profile", "profile_code",
                "amu_profile", "member_type",
                "card_number", "card_type", "insurance_number",
                "employer_number", "employer_name",
                "main_insured_name", "main_insured_card_number",
                "family_id", "relation", "relation_code",
                "active", "is_deceased", "is_compliant", "state", "state_code",
                "blood_type", "medical_history", "extra_info",
            ]:
                if field in pdata:
                    _safe_set(existing, field, pdata[field])
            existing.regime = regime
            existing.sync_status = "synced"
            existing.last_sync_date = datetime.utcnow()
            existing.updated_by_id = g.current_user.id
            updated += 1
        else:
            # Create
            patient = Patient(amu_number=amu_number, regime=regime)
            for field in [
                "first_name", "last_name", "full_name", "birth_date", "birth_place",
                "sex", "phone", "email", "address", "citizenship",
                "is_tns", "branch", "branch_code", "profile", "profile_code",
                "amu_profile", "member_type",
                "card_number", "card_type", "insurance_number",
                "employer_number", "employer_name",
                "main_insured_name", "main_insured_card_number",
                "family_id", "relation", "relation_code",
                "active", "is_deceased", "is_compliant", "state", "state_code",
                "blood_type", "medical_history", "extra_info",
            ]:
                if field in pdata:
                    _safe_set(patient, field, pdata[field])
            patient.sync_status = "synced"
            patient.last_sync_date = datetime.utcnow()
            patient.publish_status = "published"
            patient.created_by_id = g.current_user.id
            patient.published_by_id = g.current_user.id
            patient.published_at = datetime.utcnow()
            db.session.add(patient)
            created += 1

    db.session.commit()
    _log_audit("import", "patients", 0, {"created": created, "updated": updated, "errors": len(errors)})

    return _resp(data={
        "created": created,
        "updated": updated,
        "errors": errors,
        "total_processed": created + updated,
    }, message=f"{created} cree(s), {updated} mis a jour")


# ---------------------------------------------------------------------------
# Subscribers management
# ---------------------------------------------------------------------------

def _subscriber_to_dict(s):
    return {
        "id": s.id,
        "reply_exchange": s.reply_exchange,
        "entity_type": s.entity_type,
        "registered_at": s.registered_at.isoformat() if s.registered_at else None,
        "last_notified_at": s.last_notified_at.isoformat() if s.last_notified_at else None,
        "active": s.active,
    }


@admin_bp.route("/subscribers", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def list_subscribers():
    """List all subscribers, optionally filtered by exchange or entity_type."""
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 50))))
    search = request.args.get("search", "").strip()
    entity_filter = request.args.get("entity_type", "").strip()
    active_filter = request.args.get("active", "").strip()

    q = Subscriber.query
    if search:
        q = q.filter(Subscriber.reply_exchange.ilike(f"%{search}%"))
    if entity_filter:
        q = q.filter(Subscriber.entity_type == entity_filter)
    if active_filter:
        q = q.filter(Subscriber.active == (active_filter.lower() == "true"))

    q = q.order_by(Subscriber.registered_at.desc())
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_subscriber_to_dict(s) for s in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@admin_bp.route("/subscribers/summary", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def subscribers_summary():
    """Get a summary of subscribers grouped by exchange and entity type."""
    # Group by reply_exchange
    from sqlalchemy import func as sqla_func

    exchanges = (
        db.session.query(
            Subscriber.reply_exchange,
            sqla_func.count(Subscriber.id).label("subscription_count"),
            sqla_func.max(Subscriber.registered_at).label("last_registered"),
            sqla_func.max(Subscriber.last_notified_at).label("last_notified"),
            sqla_func.bool_or(Subscriber.active).label("has_active"),
        )
        .group_by(Subscriber.reply_exchange)
        .order_by(sqla_func.max(Subscriber.registered_at).desc())
        .all()
    )

    clients = []
    for ex in exchanges:
        # Get entity types for this exchange
        subs = Subscriber.query.filter_by(reply_exchange=ex.reply_exchange).all()
        entities = [
            {
                "entity_type": s.entity_type,
                "active": s.active,
                "registered_at": s.registered_at.isoformat() if s.registered_at else None,
                "last_notified_at": s.last_notified_at.isoformat() if s.last_notified_at else None,
            }
            for s in subs
        ]
        clients.append({
            "reply_exchange": ex.reply_exchange,
            "subscription_count": ex.subscription_count,
            "last_registered": ex.last_registered.isoformat() if ex.last_registered else None,
            "last_notified": ex.last_notified.isoformat() if ex.last_notified else None,
            "has_active": bool(ex.has_active),
            "entities": entities,
        })

    # Count by entity type
    entity_counts = (
        db.session.query(
            Subscriber.entity_type,
            sqla_func.count(Subscriber.id).label("count"),
            sqla_func.sum(db.cast(Subscriber.active, db.Integer)).label("active_count"),
        )
        .group_by(Subscriber.entity_type)
        .all()
    )
    by_entity = {
        ec.entity_type: {"total": ec.count, "active": int(ec.active_count or 0)}
        for ec in entity_counts
    }

    total_subscribers = Subscriber.query.count()
    active_subscribers = Subscriber.query.filter_by(active=True).count()
    unique_exchanges = db.session.query(
        sqla_func.count(sqla_func.distinct(Subscriber.reply_exchange))
    ).scalar() or 0

    return _resp(data={
        "clients": clients,
        "by_entity": by_entity,
        "total_subscribers": total_subscribers,
        "active_subscribers": active_subscribers,
        "unique_exchanges": unique_exchanges,
    })


@admin_bp.route("/subscribers/<int:sub_id>/deactivate", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def deactivate_subscriber(sub_id):
    """Deactivate a single subscriber."""
    sub = db.session.get(Subscriber, sub_id)
    if not sub:
        return _resp(error="Subscriber not found", code=404)
    sub.active = False
    db.session.commit()
    _log_audit("deactivate", "subscriber", sub_id, {
        "reply_exchange": sub.reply_exchange,
        "entity_type": sub.entity_type,
    })
    return _resp(data=_subscriber_to_dict(sub), message="Subscriber deactivated")


@admin_bp.route("/subscribers/<int:sub_id>/activate", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def activate_subscriber(sub_id):
    """Re-activate a subscriber."""
    sub = db.session.get(Subscriber, sub_id)
    if not sub:
        return _resp(error="Subscriber not found", code=404)
    sub.active = True
    sub.registered_at = datetime.utcnow()
    db.session.commit()
    _log_audit("activate", "subscriber", sub_id, {
        "reply_exchange": sub.reply_exchange,
        "entity_type": sub.entity_type,
    })
    return _resp(data=_subscriber_to_dict(sub), message="Subscriber activated")


@admin_bp.route("/subscribers/exchange/<path:exchange_name>/deactivate", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def deactivate_exchange(exchange_name):
    """Deactivate all subscriptions for a given exchange (client)."""
    count = Subscriber.query.filter_by(reply_exchange=exchange_name).update({"active": False})
    db.session.commit()
    _log_audit("deactivate_exchange", "subscriber", 0, {
        "reply_exchange": exchange_name,
        "count": count,
    })
    return _resp(data={"deactivated": count}, message=f"{count} subscription(s) deactivated")


# ---------------------------------------------------------------------------
# Data Import (chunked async with SSE progress)
# ---------------------------------------------------------------------------

import json
import math
import time
import uuid

from flask import Response, stream_with_context
try:
    from import_service import (
        import_jobs, parse_file, auto_map_columns, get_model_fields,
        start_import, IMPORT_UPSERT_KEYS, _cleanup_old_jobs, _lock,
    )
except ImportError:
    # Consumer services load admin_api via create_app() but don't need import
    import_jobs = parse_file = auto_map_columns = get_model_fields = None
    start_import = IMPORT_UPSERT_KEYS = _cleanup_old_jobs = _lock = None


@admin_bp.route("/import/upload", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def import_upload():
    """Upload a file, parse it, auto-map columns, return preview."""
    _cleanup_old_jobs()

    if "file" not in request.files:
        return _resp(error="Aucun fichier fourni", code=400)

    file = request.files["file"]
    if not file.filename:
        return _resp(error="Nom de fichier vide", code=400)

    # File size limit (50 MB)
    MAX_IMPORT_FILE_SIZE = 50 * 1024 * 1024
    file.seek(0, 2)
    file_size = file.tell()
    file.seek(0)
    if file_size > MAX_IMPORT_FILE_SIZE:
        return _resp(
            error=f"Fichier trop volumineux ({file_size // (1024*1024)} MB). Maximum: 50 MB",
            code=400,
        )

    model_slug = request.form.get("model", "").strip()
    if model_slug not in MODEL_REGISTRY:
        return _resp(error=f"Modèle inconnu: {model_slug}", code=400)
    if model_slug not in IMPORT_UPSERT_KEYS:
        return _resp(error=f"Import non supporté pour: {model_slug}", code=400)

    chunk_size = int(request.form.get("chunk_size", 200))
    chunk_size = max(50, min(1000, chunk_size))

    try:
        columns, rows = parse_file(file, file.filename)
    except ValueError as e:
        return _resp(error=str(e), code=400)
    except Exception as e:
        return _resp(error=f"Erreur de lecture du fichier: {str(e)[:200]}", code=400)

    if not columns or not rows:
        return _resp(error="Le fichier est vide ou ne contient pas de données", code=400)

    # Auto-map columns
    suggested_mapping = auto_map_columns(columns, model_slug, MODEL_REGISTRY)

    # Get model field metadata
    model_fields = get_model_fields(model_slug, MODEL_REGISTRY)

    # Upsert keys (in API key form)
    config = MODEL_REGISTRY[model_slug]
    field_map = config.get("field_map")
    upsert_keys_db = IMPORT_UPSERT_KEYS[model_slug]
    if field_map:
        reverse = {v: k for k, v in field_map.items()}
        upsert_keys_api = [reverse.get(db_col, db_col) for db_col in upsert_keys_db]
    else:
        upsert_keys_api = list(upsert_keys_db)

    # Create import job
    import_id = str(uuid.uuid4())
    job = {
        "id": import_id,
        "status": "ready",
        "model": model_slug,
        "filename": file.filename,
        "total_rows": len(rows),
        "chunk_size": chunk_size,
        "processed": 0,
        "created": 0,
        "updated": 0,
        "skipped": 0,
        "errors": [],
        "current_chunk": 0,
        "total_chunks": max(1, math.ceil(len(rows) / chunk_size)),
        "column_mapping": {},
        "static_values": {},
        "preview_rows": rows[:20],
        "file_columns": columns,
        "_raw_rows": rows,
        "started_at": None,
        "completed_at": None,
        "progress_pct": 0.0,
        "user_id": g.current_user.id,
        "cancel_requested": False,
    }
    with _lock:
        import_jobs[import_id] = job

    return _resp(data={
        "import_id": import_id,
        "file_columns": columns,
        "model_fields": model_fields,
        "suggested_mapping": suggested_mapping,
        "preview_rows": rows[:20],
        "total_rows": len(rows),
        "upsert_keys": upsert_keys_api,
    }, message=f"{len(rows)} lignes détectées", code=200)


@admin_bp.route("/import/<import_id>/start", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def import_start(import_id):
    """Start the actual import with finalized column mapping."""
    job = import_jobs.get(import_id)
    if not job:
        return _resp(error="Import non trouvé", code=404)
    if job["status"] not in ("ready",):
        return _resp(error=f"Import ne peut pas être démarré (statut: {job['status']})", code=400)

    data = request.get_json(silent=True) or {}
    column_mapping = data.get("column_mapping", {})
    static_values = data.get("static_values", {})  # {api_key: static_value}
    if not column_mapping and not static_values:
        return _resp(error="Mapping de colonnes ou valeurs statiques requis", code=400)

    # Validate that upsert keys are mapped (via column_mapping or static_values)
    model_slug = job["model"]
    config = MODEL_REGISTRY[model_slug]
    field_map_cfg = config.get("field_map")
    upsert_keys_db = IMPORT_UPSERT_KEYS[model_slug]
    if field_map_cfg:
        reverse = {v: k for k, v in field_map_cfg.items()}
        upsert_keys_api = [reverse.get(db_col, db_col) for db_col in upsert_keys_db]
    else:
        upsert_keys_api = list(upsert_keys_db)

    mapped_targets = set(column_mapping.values())
    static_keys = set(static_values.keys())
    covered_keys = mapped_targets | static_keys
    missing_keys = [k for k in upsert_keys_api if k not in covered_keys]
    if missing_keys:
        return _resp(
            error=f"Clé(s) unique(s) non mappée(s): {', '.join(missing_keys)}",
            code=400,
        )

    # Update chunk_size if provided
    if "chunk_size" in data:
        cs = int(data["chunk_size"])
        job["chunk_size"] = max(50, min(1000, cs))
        job["total_chunks"] = max(1, math.ceil(job["total_rows"] / job["chunk_size"]))

    with _lock:
        job["column_mapping"] = column_mapping
        job["static_values"] = static_values
        job["user_id"] = g.current_user.id

    # Start background import
    from flask import current_app
    start_import(current_app._get_current_object(), import_id)

    return _resp(data={
        "import_id": import_id,
        "status": "running",
        "total_rows": job["total_rows"],
        "total_chunks": job["total_chunks"],
    }, message="Import démarré")


@admin_bp.route("/import/<import_id>/progress", methods=["GET"])
def import_progress(import_id):
    """SSE endpoint for real-time import progress.
    Auth via query param ?token=xxx (EventSource does not support custom headers).
    """
    # Manual JWT check from query param
    from flask_jwt_extended import decode_token, get_jwt_identity
    token = request.args.get("token", "")
    if not token:
        return _resp(error="Token requis", code=401)
    try:
        decoded = decode_token(token)
        user_id = decoded.get("sub")
        if not user_id:
            return _resp(error="Token invalide", code=401)
        user = db.session.get(User, int(user_id))
        if not user or not user.has_any_role("admin", "manager"):
            return _resp(error="Accès refusé", code=403)
    except Exception:
        return _resp(error="Token invalide ou expiré", code=401)

    def generate():
        last_processed = -1
        while True:
            job = import_jobs.get(import_id)
            if not job:
                yield f"data: {json.dumps({'error': 'not_found'})}\n\n"
                break

            current_processed = job["processed"]
            status = job["status"]

            # Only emit when something changed or terminal state
            if current_processed != last_processed or status in ("completed", "failed", "cancelled"):
                last_processed = current_processed
                event = {
                    "status": status,
                    "processed": job["processed"],
                    "total_rows": job["total_rows"],
                    "created": job["created"],
                    "updated": job["updated"],
                    "skipped": job["skipped"],
                    "error_count": len(job["errors"]),
                    "current_chunk": job["current_chunk"],
                    "total_chunks": job["total_chunks"],
                    "progress_pct": job["progress_pct"],
                    "recent_errors": job["errors"][-5:],
                }
                if status in ("completed", "failed", "cancelled"):
                    event["errors"] = job["errors"]
                    event["completed_at"] = job.get("completed_at")
                    event["started_at"] = job.get("started_at")

                yield f"data: {json.dumps(event, default=str)}\n\n"

                if status in ("completed", "failed", "cancelled"):
                    break

            time.sleep(0.3)

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@admin_bp.route("/import/<import_id>/status", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def import_status(import_id):
    """Polling fallback for import progress."""
    job = import_jobs.get(import_id)
    if not job:
        return _resp(error="Import non trouvé", code=404)

    event = {
        "status": job["status"],
        "processed": job["processed"],
        "total_rows": job["total_rows"],
        "created": job["created"],
        "updated": job["updated"],
        "skipped": job["skipped"],
        "error_count": len(job["errors"]),
        "current_chunk": job["current_chunk"],
        "total_chunks": job["total_chunks"],
        "progress_pct": job["progress_pct"],
        "recent_errors": job["errors"][-5:],
    }
    if job["status"] in ("completed", "failed", "cancelled"):
        event["errors"] = job["errors"]
        event["completed_at"] = job.get("completed_at")
        event["started_at"] = job.get("started_at")

    return _resp(data=event)


@admin_bp.route("/import/<import_id>/cancel", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def import_cancel(import_id):
    """Cancel a running import."""
    job = import_jobs.get(import_id)
    if not job:
        return _resp(error="Import non trouvé", code=404)
    if job["status"] != "running":
        return _resp(error="L'import n'est pas en cours", code=400)

    with _lock:
        job["cancel_requested"] = True

    return _resp(message="Annulation demandée")
