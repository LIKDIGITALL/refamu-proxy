"""
DB API v2 — Query stored data from PostgreSQL
===============================================
These endpoints serve data stored by the consumer crawler,
not live data from prestaplus.inam.tg.
"""

from flask import Blueprint, request, jsonify, g
from sqlalchemy import or_, func, case, literal
from datetime import datetime

from extensions import db
from decorators import jwt_or_api_key_required, apply_publish_filter
from models import ActeMedical, ProduitPharmaceutique, Tarif, ConsumerState, SearchLog, SejourHospitalier, Prestataire, Prescripteur, TypePrestataire, Patient, Disease, AldRef, Region, Prefecture, Commune
from price_dimension_utils import (
    resolve_price_dimensions,
    resolve_provider_type_default_level,
)

db_bp = Blueprint("db_api", __name__, url_prefix="/api/v2/db")


def resolve_provider_care_level(type_prestataire=None, niveau_soins=None):
    """Resolve explicit provider level without inferring it from provider type."""
    explicit = str(niveau_soins or "").strip()
    type_name = str(type_prestataire or "").strip()
    type_default_level = resolve_provider_type_default_level(type_name)
    if explicit:
        return {
            "level": explicit,
            "ref_level_reference": explicit,
            "ref_level_name": type_name,
            "current_level_name": explicit,
            "provider_type_default_level_reference": type_default_level,
        }
    return {
        "level": "",
        "ref_level_reference": "",
        "ref_level_name": type_name,
        "current_level_name": "",
        "provider_type_default_level_reference": type_default_level,
    }


def _resp(data=None, message="OK", error=None, code=200, meta=None):
    body = {
        "success": code < 400,
        "message": error or message,
        "code": code,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "data": data,
    }
    if meta:
        body["meta"] = meta
    return jsonify(body), code


def _tarif_to_dict(t):
    dims = resolve_price_dimensions(t.type_prestataire)
    return {
        "id": t.id,
        "entity_type": t.entity_type or "",
        "entity_code": t.entity_code or "",
        **dims,
        "base_price": float(t.base_remboursement) if t.base_remboursement else 0.0,
        "rate": _safe_float(t.taux_remboursement),
        "inam_share": float(t.part_inam) if t.part_inam else 0.0,
        "insured_share": float(t.part_assure) if t.part_assure else 0.0,
        "start_date": t.date_debut.isoformat() if t.date_debut else None,
        "end_date": t.date_fin.isoformat() if t.date_fin else None,
        "active": t.date_fin is None,
        "ref_type": "CNSS",
    }


def _safe_float(value, default=0.0):
    """Convert a value to float, handling strings like '80%'."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        cleaned = value.strip().rstrip('%').strip().replace(',', '.').replace(' ', '')
        if not cleaned:
            return default
        try:
            return float(cleaned)
        except (ValueError, TypeError):
            return default
    return default


def _acte_to_dict(a, include_tarifs=True):
    d = {
        "id": a.id,
        "code": a.code or "",
        "label": a.libelle or "",
        "status": a.statut or "",
        "group_code": a.article or "",
        "category": a.chapitre or "",
        "group": a.titre or "",
        "description": a.extra_info or "",
        "first_seen_at": a.first_seen_at.isoformat() if a.first_seen_at else None,
        "last_seen_at": a.last_seen_at.isoformat() if a.last_seen_at else None,
    }
    if include_tarifs:
        tarifs = Tarif.query.filter_by(
            entity_type="acte", entity_code=a.code, date_fin=None
        ).all()
        d["prices"] = [_tarif_to_dict(t) for t in tarifs]
    return d


def _produit_to_dict(p, include_tarifs=True):
    d = {
        "id": p.id,
        "code": p.code or "",
        "label": p.nom_commercial or p.dci or "",
        "dci": p.dci or "",
        "form": p.forme or "",
        "drug_type": p.type_medicament or "",
        "dosage": p.dosage or "",
        "therapeutic_group": p.groupe_therapeutique or "",
        "packaging": p.type_emballage or "",
        "quantity": str(p.quantite or ""),
        "status": p.statut or "",
        "extra_info": p.extra_info,
        "first_seen_at": p.first_seen_at.isoformat() if p.first_seen_at else None,
        "last_seen_at": p.last_seen_at.isoformat() if p.last_seen_at else None,
    }
    if include_tarifs:
        tarifs = Tarif.query.filter_by(
            entity_type="medicament", entity_code=p.code, date_fin=None
        ).all()
        d["prices"] = [_tarif_to_dict(t) for t in tarifs]
    return d


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

@db_bp.route("/stats", methods=["GET"])
@jwt_or_api_key_required
def stats():
    actes_count = apply_publish_filter(ActeMedical.query, ActeMedical).count()
    produits_count = apply_publish_filter(ProduitPharmaceutique.query, ProduitPharmaceutique).count()
    sejours_count = apply_publish_filter(SejourHospitalier.query, SejourHospitalier).count()
    prestataires_count = apply_publish_filter(Prestataire.query, Prestataire).count()
    prescripteurs_count = apply_publish_filter(Prescripteur.query, Prescripteur).count()
    patients_count = apply_publish_filter(Patient.query, Patient).count()
    diseases_count = apply_publish_filter(Disease.query, Disease).count()
    ald_count = apply_publish_filter(AldRef.query, AldRef).count()
    tarifs_count = Tarif.query.filter_by(date_fin=None).count()
    tarifs_history = Tarif.query.count()
    searches_count = SearchLog.query.count()

    consumer_states = ConsumerState.query.all()
    consumer = {}
    for s in consumer_states:
        consumer[s.module] = {
            "current_prefix": s.current_prefix,
            "current_offset": s.current_offset,
            "total_processed": s.total_processed,
            "cycle_count": s.cycle_count,
            "last_run_at": s.last_run_at.isoformat() if s.last_run_at else None,
        }

    # Dernière mise à jour (max last_seen_at across actes and produits)
    derniere_acte = db.session.query(func.max(ActeMedical.last_seen_at)).scalar()
    derniere_produit = db.session.query(func.max(ProduitPharmaceutique.last_seen_at)).scalar()
    dates = [d for d in [derniere_acte, derniere_produit] if d]
    derniere_mise_a_jour = max(dates).isoformat() + "Z" if dates else None

    return _resp(data={
        "actes_count": actes_count,
        "produits_count": produits_count,
        "sejours_count": sejours_count,
        "prestataires_count": prestataires_count,
        "prescripteurs_count": prescripteurs_count,
        "patients_count": patients_count,
        "diseases_count": diseases_count,
        "ald_count": ald_count,
        "tarifs_active": tarifs_count,
        "tarifs_total": tarifs_history,
        "searches_count": searches_count,
        "consumer": consumer,
        "derniere_mise_a_jour": derniere_mise_a_jour,
    })


# ---------------------------------------------------------------------------
# Actes
# ---------------------------------------------------------------------------

@db_bp.route("/actes", methods=["GET"])
@jwt_or_api_key_required
def list_actes():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    chapitre = request.args.get("chapitre", "").strip()
    statut = request.args.get("statut", "").strip()
    type_prestataire = request.args.get("type_prestataire", "").strip()

    q = apply_publish_filter(ActeMedical.query, ActeMedical)

    if search:
        q = q.filter(or_(
            ActeMedical.code.ilike(f"%{search}%"),
            ActeMedical.libelle.ilike(f"%{search}%"),
        ))
    if chapitre:
        q = q.filter(ActeMedical.chapitre == chapitre)
    if statut:
        q = q.filter(ActeMedical.statut == statut)
    if type_prestataire:
        q = q.filter(ActeMedical.code.in_(
            db.session.query(Tarif.entity_code).filter(
                Tarif.entity_type == "acte",
                Tarif.type_prestataire == type_prestataire,
                Tarif.date_fin.is_(None),
            )
        ))

    q = q.order_by(ActeMedical.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    def acte_dict(a):
        d = _acte_to_dict(a, include_tarifs=not type_prestataire)
        if type_prestataire:
            tarifs = Tarif.query.filter_by(
                entity_type="acte", entity_code=a.code,
                type_prestataire=type_prestataire, date_fin=None
            ).all()
            d["prices"] = [_tarif_to_dict(t) for t in tarifs]
        return d

    return _resp(
        data={
            "items": [acte_dict(a) for a in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        },
        message=f"{total} acte(s) trouvé(s)",
    )


@db_bp.route("/actes/chapitres", methods=["GET"])
@jwt_or_api_key_required
def actes_chapitres():
    rows = db.session.query(ActeMedical.chapitre).filter(
        ActeMedical.chapitre.isnot(None),
        ActeMedical.chapitre != "",
        ActeMedical.publish_status == "published",
    ).distinct().order_by(ActeMedical.chapitre).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/actes/statuts", methods=["GET"])
@jwt_or_api_key_required
def actes_statuts():
    rows = db.session.query(ActeMedical.statut).filter(
        ActeMedical.statut.isnot(None),
        ActeMedical.statut != "",
        ActeMedical.publish_status == "published",
    ).distinct().order_by(ActeMedical.statut).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/actes/export", methods=["GET"])
@jwt_or_api_key_required
def export_actes():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = ActeMedical.query.filter_by(publish_status="published").order_by(ActeMedical.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_acte_to_dict(a, include_tarifs=True) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@db_bp.route("/actes/<string:code>", methods=["GET"])
@jwt_or_api_key_required
def get_acte(code):
    q = apply_publish_filter(ActeMedical.query, ActeMedical)
    acte = q.filter_by(code=code.strip()).first()
    if not acte:
        return _resp(error="Acte not found", code=404)

    d = _acte_to_dict(acte, include_tarifs=False)
    all_tarifs = Tarif.query.filter_by(
        entity_type="acte", entity_code=acte.code
    ).order_by(Tarif.date_debut.desc()).all()
    d["prices"] = [_tarif_to_dict(t) for t in all_tarifs]
    return _resp(data=d)


# ---------------------------------------------------------------------------
# Produits
# ---------------------------------------------------------------------------

@db_bp.route("/produits", methods=["GET"])
@jwt_or_api_key_required
def list_produits():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    type_medicament = request.args.get("type_medicament", "").strip()
    forme = request.args.get("forme", "").strip()
    statut = request.args.get("statut", "").strip()
    groupe_therapeutique = request.args.get("groupe_therapeutique", "").strip()

    q = apply_publish_filter(ProduitPharmaceutique.query, ProduitPharmaceutique)

    if search:
        q = q.filter(or_(
            ProduitPharmaceutique.code.ilike(f"%{search}%"),
            ProduitPharmaceutique.nom_commercial.ilike(f"%{search}%"),
            ProduitPharmaceutique.dci.ilike(f"%{search}%"),
        ))
    if type_medicament:
        q = q.filter(ProduitPharmaceutique.type_medicament == type_medicament)
    if forme:
        q = q.filter(ProduitPharmaceutique.forme == forme)
    if statut:
        q = q.filter(ProduitPharmaceutique.statut == statut)
    if groupe_therapeutique:
        q = q.filter(ProduitPharmaceutique.groupe_therapeutique == groupe_therapeutique)

    q = q.order_by(ProduitPharmaceutique.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(
        data={
            "items": [_produit_to_dict(p) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        },
        message=f"{total} produit(s) trouvé(s)",
    )


@db_bp.route("/produits/types", methods=["GET"])
@jwt_or_api_key_required
def produits_types():
    rows = db.session.query(ProduitPharmaceutique.type_medicament).filter(
        ProduitPharmaceutique.type_medicament.isnot(None),
        ProduitPharmaceutique.type_medicament != "",
        ProduitPharmaceutique.publish_status == "published",
    ).distinct().order_by(ProduitPharmaceutique.type_medicament).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/produits/formes", methods=["GET"])
@jwt_or_api_key_required
def produits_formes():
    rows = db.session.query(ProduitPharmaceutique.forme).filter(
        ProduitPharmaceutique.forme.isnot(None),
        ProduitPharmaceutique.forme != "",
        ProduitPharmaceutique.publish_status == "published",
    ).distinct().order_by(ProduitPharmaceutique.forme).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/produits/statuts", methods=["GET"])
@jwt_or_api_key_required
def produits_statuts():
    rows = db.session.query(ProduitPharmaceutique.statut).filter(
        ProduitPharmaceutique.statut.isnot(None),
        ProduitPharmaceutique.statut != "",
        ProduitPharmaceutique.publish_status == "published",
    ).distinct().order_by(ProduitPharmaceutique.statut).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/produits/groupes-therapeutiques", methods=["GET"])
@jwt_or_api_key_required
def produits_groupes_therapeutiques():
    rows = db.session.query(ProduitPharmaceutique.groupe_therapeutique).filter(
        ProduitPharmaceutique.groupe_therapeutique.isnot(None),
        ProduitPharmaceutique.groupe_therapeutique != "",
        ProduitPharmaceutique.publish_status == "published",
    ).distinct().order_by(ProduitPharmaceutique.groupe_therapeutique).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/produits/export", methods=["GET"])
@jwt_or_api_key_required
def export_produits():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = ProduitPharmaceutique.query.filter_by(publish_status="published").order_by(ProduitPharmaceutique.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_produit_to_dict(p, include_tarifs=True) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@db_bp.route("/produits/<string:code>", methods=["GET"])
@jwt_or_api_key_required
def get_produit(code):
    q = apply_publish_filter(ProduitPharmaceutique.query, ProduitPharmaceutique)
    prod = q.filter_by(code=code.strip()).first()
    if not prod:
        return _resp(error="Produit not found", code=404)

    d = _produit_to_dict(prod, include_tarifs=False)
    all_tarifs = Tarif.query.filter_by(
        entity_type="medicament", entity_code=prod.code
    ).order_by(Tarif.date_debut.desc()).all()
    d["prices"] = [_tarif_to_dict(t) for t in all_tarifs]
    return _resp(data=d)


# ---------------------------------------------------------------------------
# Séjours Hospitaliers
# ---------------------------------------------------------------------------

def _parse_room_beds(salle):
    """Compatibility wrapper for room capacity parsing."""
    from hospitalisation_room_types import parse_room_capacity
    return parse_room_capacity(salle)


def _sejour_to_dict(s):
    from hospitalisation_room_types import client_room_type, normalize_type_commodite
    parsed_room_min, parsed_room_max = _parse_room_beds(s.salle_hospitalisation)
    room_min = s.room_min if s.room_min is not None else parsed_room_min
    room_max = s.room_max if s.room_max is not None else parsed_room_max
    dims = resolve_price_dimensions(s.type_prestataire)
    type_commodite = normalize_type_commodite(s.type_commodite, s.salle_hospitalisation)
    return {
        "id": s.id,
        **dims,
        "type_commodite": type_commodite,
        "room_type": s.salle_hospitalisation or "",
        "room_type_code": client_room_type(type_commodite, s.salle_hospitalisation),
        "room_name": s.salle_hospitalisation or "",
        "salle_hospitalisation": s.salle_hospitalisation or "",
        "room_min": room_min,
        "room_max": room_max,
        "bed_min": room_min,
        "bed_max": room_max,
        "duration_name": s.libelle_duree_sejour or "",
        "duration_min": s.jour_debut or 0,
        "duration_max": s.jour_fin if s.jour_fin is not None else -1,
        "base_price": float(s.base_remboursement) if s.base_remboursement else 0.0,
        "rate": float(s.taux_prise_en_charge) if s.taux_prise_en_charge else 0.0,
        "start_date": None,
        "ref_type": "CNSS",
    }


@db_bp.route("/sejours", methods=["GET"])
@jwt_or_api_key_required
def list_sejours():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    type_prestataire = request.args.get("type_prestataire", "").strip()
    salle = request.args.get("salle", "").strip()
    duree = request.args.get("duree", "").strip()
    search = request.args.get("search", "").strip()

    q = apply_publish_filter(SejourHospitalier.query, SejourHospitalier)

    if type_prestataire:
        q = q.filter(SejourHospitalier.type_prestataire == type_prestataire)
    if salle:
        q = q.filter(SejourHospitalier.salle_hospitalisation == salle)
    if duree:
        q = q.filter(SejourHospitalier.libelle_duree_sejour == duree)
    if search:
        q = q.filter(or_(
            SejourHospitalier.type_prestataire.ilike(f"%{search}%"),
            SejourHospitalier.salle_hospitalisation.ilike(f"%{search}%"),
        ))

    q = q.order_by(SejourHospitalier.type_prestataire, SejourHospitalier.salle_hospitalisation, SejourHospitalier.jour_debut)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(
        data={
            "items": [_sejour_to_dict(s) for s in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        },
        message=f"{total} séjour(s) trouvé(s)",
    )


@db_bp.route("/sejours/types-prestataire", methods=["GET"])
@jwt_or_api_key_required
def sejours_types_prestataire():
    rows = db.session.query(SejourHospitalier.type_prestataire).filter(
        SejourHospitalier.publish_status == "published",
    ).distinct().order_by(
        SejourHospitalier.type_prestataire
    ).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/sejours/salles", methods=["GET"])
@jwt_or_api_key_required
def sejours_salles():
    rows = db.session.query(SejourHospitalier.salle_hospitalisation).filter(
        SejourHospitalier.publish_status == "published",
    ).distinct().order_by(
        SejourHospitalier.salle_hospitalisation
    ).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/sejours/types-commodite", methods=["GET"])
@jwt_or_api_key_required
def sejours_types_commodite():
    from hospitalisation_room_types import ROOM_COMMODITY_OPTIONS
    return _resp(data=ROOM_COMMODITY_OPTIONS)


@db_bp.route("/sejours/durees", methods=["GET"])
@jwt_or_api_key_required
def sejours_durees():
    rows = db.session.query(
        SejourHospitalier.libelle_duree_sejour,
        func.min(SejourHospitalier.jour_debut).label("min_debut"),
    ).filter(
        SejourHospitalier.publish_status == "published",
    ).group_by(
        SejourHospitalier.libelle_duree_sejour
    ).order_by("min_debut").all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/sejours/export", methods=["GET"])
@jwt_or_api_key_required
def export_sejours():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = SejourHospitalier.query.filter_by(publish_status="published").order_by(
        SejourHospitalier.type_prestataire, SejourHospitalier.salle_hospitalisation, SejourHospitalier.jour_debut
    )
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_sejour_to_dict(s) for s in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


# ---------------------------------------------------------------------------
# Prestataires conventionnés
# ---------------------------------------------------------------------------

def _prestataire_to_dict(p):
    level_info = resolve_provider_care_level(
        p.type_prestataire, p.niveau_soins)
    return {
        "id": p.id,
        "code": p.code or "",
        "reference": p.reference or "",
        "name": p.nom or "",
        "type": p.type_prestataire or "",
        "sector": p.secteur or "",
        "level": level_info["level"],
        "ref_level_reference": level_info["ref_level_reference"],
        "ref_level_name": level_info["ref_level_name"],
        "current_level_name": level_info["current_level_name"],
        "provider_type_default_level_reference": level_info[
            "provider_type_default_level_reference"
        ],
        "medical_region": p.region or "",
        "medical_district": p.district_sanitaire or "",
        "status": p.statut or "",
        "active": p.actif,
        "can_do_polyvalent_rea": p.can_do_polyvalent_rea,
        "phone": p.telephone or "",
        "email": p.email or "",
        "address": p.adresse or "",
        "insurance_number": p.numero_employeur or "",
        "bank_name": p.banque or "",
        "account_number": p.numero_compte or "",
        "agency_code": p.agence_code or "",
        "agency_name": p.agence_nom or "",
        "description": p.extra_info or "",
        "first_seen_at": p.first_seen_at.isoformat() if p.first_seen_at else None,
        "last_seen_at": p.last_seen_at.isoformat() if p.last_seen_at else None,
    }


@db_bp.route("/prestataires", methods=["GET"])
@jwt_or_api_key_required
def list_prestataires():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    region = request.args.get("region", "").strip()
    type_prestataire = request.args.get("type_prestataire", "").strip()
    statut = request.args.get("statut", "").strip()
    secteur = request.args.get("secteur", "").strip()
    district = request.args.get("district_sanitaire", "").strip()
    niveau = request.args.get("niveau_soins", "").strip()
    actif = request.args.get("actif", "").strip()

    q = apply_publish_filter(Prestataire.query, Prestataire)

    if search:
        q = q.filter(or_(
            Prestataire.code.ilike(f"%{search}%"),
            Prestataire.nom.ilike(f"%{search}%"),
        ))
    if region:
        q = q.filter(Prestataire.region == region)
    if type_prestataire:
        q = q.filter(Prestataire.type_prestataire == type_prestataire)
    if statut:
        q = q.filter(Prestataire.statut == statut)
    if secteur:
        q = q.filter(Prestataire.secteur == secteur)
    if district:
        q = q.filter(Prestataire.district_sanitaire == district)
    if niveau:
        q = q.filter(Prestataire.niveau_soins == niveau)
    if actif:
        q = q.filter(Prestataire.actif == (actif.lower() in ("true", "1", "oui")))

    q = q.order_by(Prestataire.nom)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(
        data={
            "items": [_prestataire_to_dict(p) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        },
        message=f"{total} prestataire(s) trouvé(s)",
    )


@db_bp.route("/prestataires/regions", methods=["GET"])
@jwt_or_api_key_required
def prestataires_regions():
    rows = db.session.query(Prestataire.region).filter(
        Prestataire.region.isnot(None),
        Prestataire.region != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.region).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/types", methods=["GET"])
@jwt_or_api_key_required
def prestataires_types():
    rows = db.session.query(Prestataire.type_prestataire).filter(
        Prestataire.type_prestataire.isnot(None),
        Prestataire.type_prestataire != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.type_prestataire).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/statuts", methods=["GET"])
@jwt_or_api_key_required
def prestataires_statuts():
    rows = db.session.query(Prestataire.statut).filter(
        Prestataire.statut.isnot(None),
        Prestataire.statut != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.statut).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/secteurs", methods=["GET"])
@jwt_or_api_key_required
def prestataires_secteurs():
    rows = db.session.query(Prestataire.secteur).filter(
        Prestataire.secteur.isnot(None),
        Prestataire.secteur != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.secteur).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/districts", methods=["GET"])
@jwt_or_api_key_required
def prestataires_districts():
    rows = db.session.query(Prestataire.district_sanitaire).filter(
        Prestataire.district_sanitaire.isnot(None),
        Prestataire.district_sanitaire != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.district_sanitaire).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/niveaux", methods=["GET"])
@jwt_or_api_key_required
def prestataires_niveaux():
    rows = db.session.query(Prestataire.niveau_soins).filter(
        Prestataire.niveau_soins.isnot(None),
        Prestataire.niveau_soins != "",
        Prestataire.publish_status == "published",
    ).distinct().order_by(Prestataire.niveau_soins).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/prestataires/export", methods=["GET"])
@jwt_or_api_key_required
def export_prestataires():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = Prestataire.query.filter_by(publish_status="published").order_by(Prestataire.nom)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_prestataire_to_dict(p) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@db_bp.route("/prestataires/<string:code>", methods=["GET"])
@jwt_or_api_key_required
def get_prestataire(code):
    q = apply_publish_filter(Prestataire.query, Prestataire)
    prest = q.filter_by(code=code.strip()).first()
    if not prest:
        return _resp(error="Prestataire not found", code=404)
    return _resp(data=_prestataire_to_dict(prest))


# ---------------------------------------------------------------------------
# Global types prestataire (union of actes tarifs + séjours)
# ---------------------------------------------------------------------------

@db_bp.route("/types-prestataire", methods=["GET"])
@jwt_or_api_key_required
def global_types_prestataire():
    # Return all types from lookup table with their level
    types = TypePrestataire.query.order_by(TypePrestataire.niveau_soins, TypePrestataire.nom).all()
    return _resp(data=[
        {"nom": t.nom, "level": t.niveau_soins}
        for t in types
    ])


# ---------------------------------------------------------------------------
# Tarifs history
# ---------------------------------------------------------------------------

@db_bp.route("/tarifs/history/<string:entity_type>/<string:entity_code>", methods=["GET"])
@jwt_or_api_key_required
def tarifs_history(entity_type, entity_code):
    tarifs = Tarif.query.filter_by(
        entity_type=entity_type, entity_code=entity_code.strip()
    ).order_by(Tarif.type_prestataire, Tarif.date_debut.desc()).all()

    return _resp(data={
        "entity_type": entity_type,
        "entity_code": entity_code,
        "prices": [_tarif_to_dict(t) for t in tarifs],
        "count": len(tarifs),
    })


# ---------------------------------------------------------------------------
# Simulation: Séjour Hospitalier
# ---------------------------------------------------------------------------

@db_bp.route("/simulation/sejour", methods=["GET"])
@jwt_or_api_key_required
def simulation_sejour():
    type_prestataire = request.args.get("type_prestataire", "").strip()
    salle = request.args.get("salle", "").strip()
    duree = int(request.args.get("duree_sejour", 1))
    prix_journalier = request.args.get("prix_journalier", "").strip()

    if not type_prestataire or not salle or duree < 1:
        return _resp(error="type_prestataire, salle, duree_sejour required", code=400)

    duree = min(duree, 365)

    tranches = SejourHospitalier.query.filter_by(
        type_prestataire=type_prestataire,
        salle_hospitalisation=salle,
    ).filter(
        SejourHospitalier.publish_status == "published",
    ).order_by(SejourHospitalier.jour_debut).all()

    if not tranches:
        return _resp(data={"message": "Aucun tarif trouvé pour cette combinaison"})

    tranche_ranges = []
    for i, t in enumerate(tranches):
        start = t.jour_debut
        if t.jour_fin:
            end = t.jour_fin
        elif i + 1 < len(tranches):
            end = tranches[i + 1].jour_debut - 1
        else:
            end = 999
        tranche_ranges.append({
            "label": t.libelle_duree_sejour,
            "jour_debut": start,
            "jour_fin": end,
            "tarif_unitaire": float(t.base_remboursement) if t.base_remboursement else 0,
            "taux_prise_en_charge": float(t.taux_prise_en_charge) if t.taux_prise_en_charge else 0,
        })

    prix_j = float(prix_journalier) if prix_journalier else None
    detail_jours = []
    tranche_stats = {}
    cumul = 0

    for day in range(1, duree + 1):
        current_tranche = tranche_ranges[-1]
        for tr in tranche_ranges:
            if tr["jour_debut"] <= day <= tr["jour_fin"]:
                current_tranche = tr
                break

        tarif = current_tranche["tarif_unitaire"]
        tarif_jour = prix_j if prix_j is not None else tarif
        cumul += tarif_jour

        label = current_tranche["label"]
        if label not in tranche_stats:
            tranche_stats[label] = {
                "label": label,
                "jour_debut": current_tranche["jour_debut"],
                "jour_fin": current_tranche["jour_fin"],
                "tarif_unitaire": tarif,
                "taux_prise_en_charge": current_tranche["taux_prise_en_charge"],
                "nb_jours_appliques": 0,
                "sous_total": 0,
                "sous_total_sejour": 0,
            }
        tranche_stats[label]["nb_jours_appliques"] += 1
        tranche_stats[label]["sous_total"] += tarif
        tranche_stats[label]["sous_total_sejour"] += tarif_jour

        detail_jours.append({
            "jour": day,
            "tranche": label,
            "tarif_unitaire": tarif,
            "tarif_jour_total": tarif_jour,
            "cumul": cumul,
            "taux_prise_en_charge": current_tranche["taux_prise_en_charge"],
        })

    total_pbr = sum(s["sous_total"] for s in tranche_stats.values())
    total_sejour = sum(s["sous_total_sejour"] for s in tranche_stats.values())
    base_calcul = min(total_sejour, total_pbr)

    total_remboursable = 0
    for s in tranche_stats.values():
        base_tranche = min(s["sous_total_sejour"], s["sous_total"])
        total_remboursable += (s["taux_prise_en_charge"] / 100) * base_tranche

    total_remboursable = round(total_remboursable)
    part_patient = total_sejour - total_remboursable
    taux_moyen = (total_remboursable / base_calcul * 100) if base_calcul > 0 else 0

    tranches_result = []
    for tr in tranche_ranges:
        label = tr["label"]
        if label in tranche_stats:
            s = tranche_stats[label]
            tranches_result.append({
                "label": s["label"],
                "jour_debut": s["jour_debut"],
                "jour_fin": min(s["jour_fin"], duree) if s["jour_fin"] < 999 else duree,
                "tarif_unitaire": s["tarif_unitaire"],
                "taux_prise_en_charge": s["taux_prise_en_charge"],
                "nb_jours_appliques": s["nb_jours_appliques"],
                "sous_total": s["sous_total"],
                "sous_total_sejour": s["sous_total_sejour"] if prix_j is not None else None,
            })

    return _resp(data={
        "type_prestataire": type_prestataire,
        "salle": salle,
        "duree_sejour": duree,
        "tranches": tranches_result,
        "detail_jours": detail_jours,
        "total_sejour": total_sejour,
        "total_pbr": total_pbr,
        "base_calcul_remboursement": base_calcul,
        "total_remboursable": total_remboursable,
        "part_patient": part_patient,
        "taux_moyen": round(taux_moyen, 2),
        "message": None,
    })


# ---------------------------------------------------------------------------
# Cross-module DB search
# ---------------------------------------------------------------------------

@db_bp.route("/search", methods=["GET"])
@jwt_or_api_key_required
def db_search():
    q = request.args.get("q", "").strip()
    limit = min(50, max(1, int(request.args.get("limit", 10))))

    if not q:
        return _resp(error="Parameter 'q' is required", code=400)

    actes = apply_publish_filter(ActeMedical.query, ActeMedical).filter(or_(
        ActeMedical.code.ilike(f"%{q}%"),
        ActeMedical.libelle.ilike(f"%{q}%"),
    )).limit(limit).all()

    produits = apply_publish_filter(ProduitPharmaceutique.query, ProduitPharmaceutique).filter(or_(
        ProduitPharmaceutique.code.ilike(f"%{q}%"),
        ProduitPharmaceutique.nom_commercial.ilike(f"%{q}%"),
        ProduitPharmaceutique.dci.ilike(f"%{q}%"),
    )).limit(limit).all()

    prestataires = apply_publish_filter(Prestataire.query, Prestataire).filter(or_(
        Prestataire.code.ilike(f"%{q}%"),
        Prestataire.nom.ilike(f"%{q}%"),
    )).limit(limit).all()

    prescripteurs = apply_publish_filter(Prescripteur.query, Prescripteur).filter(or_(
        Prescripteur.code.ilike(f"%{q}%"),
        Prescripteur.nom.ilike(f"%{q}%"),
        Prescripteur.prenom.ilike(f"%{q}%"),
        Prescripteur.specialite.ilike(f"%{q}%"),
    )).limit(limit).all()

    patients = apply_publish_filter(Patient.query, Patient).filter(or_(
        Patient.amu_number.ilike(f"%{q}%"),
        Patient.first_name.ilike(f"%{q}%"),
        Patient.last_name.ilike(f"%{q}%"),
        Patient.insurance_number.ilike(f"%{q}%"),
    )).limit(limit).all()

    diseases = apply_publish_filter(Disease.query, Disease).filter(or_(
        Disease.code.ilike(f"%{q}%"),
        Disease.name.ilike(f"%{q}%"),
    )).limit(limit).all()

    alds = apply_publish_filter(AldRef.query, AldRef).filter(or_(
        AldRef.code.ilike(f"%{q}%"),
        AldRef.name.ilike(f"%{q}%"),
    )).limit(limit).all()

    return _resp(data={
        "actes": [_acte_to_dict(a) for a in actes],
        "produits": [_produit_to_dict(p) for p in produits],
        "prestataires": [_prestataire_to_dict(p) for p in prestataires],
        "prescripteurs": [_prescripteur_to_dict(p) for p in prescripteurs],
        "patients": [_patient_to_dict(p) for p in patients],
        "diseases": [_disease_to_dict(d) for d in diseases],
        "ald": [_ald_to_dict(a) for a in alds],
        "actes_count": len(actes),
        "produits_count": len(produits),
        "prestataires_count": len(prestataires),
        "prescripteurs_count": len(prescripteurs),
        "patients_count": len(patients),
        "diseases_count": len(diseases),
        "ald_count": len(alds),
    })


# ---------------------------------------------------------------------------
# Prescripteurs
# ---------------------------------------------------------------------------

def _prescripteur_to_dict(p):
    return {
        "id": p.id,
        "code": p.code or "",
        "last_name": p.nom or "",
        "first_name": p.prenom or "",
        "speciality": p.specialite or "",
        "category": p.corps or "",
        "phone": p.telephone or "",
        "phone_2": p.telephone2 or "",
        "email": p.email or "",
        "address": p.adresse or "",
        "status": str(p.statut or "0"),
    }


@db_bp.route("/prescripteurs", methods=["GET"])
@jwt_or_api_key_required
def list_prescripteurs():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    specialite = request.args.get("specialite", "").strip()
    corps = request.args.get("corps", "").strip()
    statut = request.args.get("statut", "").strip()

    q = apply_publish_filter(Prescripteur.query, Prescripteur)

    if search:
        q = q.filter(or_(
            Prescripteur.code.ilike(f"%{search}%"),
            Prescripteur.nom.ilike(f"%{search}%"),
            Prescripteur.prenom.ilike(f"%{search}%"),
            Prescripteur.specialite.ilike(f"%{search}%"),
        ))
    if specialite:
        q = q.filter(Prescripteur.specialite == specialite)
    if corps:
        q = q.filter(Prescripteur.corps == corps)
    if statut:
        q = q.filter(Prescripteur.statut == int(statut))

    total = q.count()
    items = q.order_by(Prescripteur.nom, Prescripteur.prenom).offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_prescripteur_to_dict(p) for p in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@db_bp.route("/prescripteurs/export", methods=["GET"])
@jwt_or_api_key_required
def export_prescripteurs():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = Prescripteur.query.filter_by(publish_status="published").order_by(Prescripteur.nom, Prescripteur.prenom)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_prescripteur_to_dict(p) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@db_bp.route("/prescripteurs/<code>", methods=["GET"])
@jwt_or_api_key_required
def get_prescripteur(code):
    q = apply_publish_filter(Prescripteur.query, Prescripteur)
    p = q.filter_by(code=code).first()
    if not p:
        return _resp(error="Prescripteur non trouvé", code=404)
    return _resp(data=_prescripteur_to_dict(p))


@db_bp.route("/prescripteurs/specialites", methods=["GET"])
@jwt_or_api_key_required
def prescripteurs_specialites():
    rows = db.session.query(Prescripteur.specialite).filter(
        Prescripteur.specialite.isnot(None),
        Prescripteur.publish_status == "published",
    ).distinct().order_by(Prescripteur.specialite).all()
    return _resp(data=[r[0] for r in rows if r[0]])


@db_bp.route("/prescripteurs/corps", methods=["GET"])
@jwt_or_api_key_required
def prescripteurs_corps():
    rows = db.session.query(Prescripteur.corps).filter(
        Prescripteur.corps.isnot(None),
        Prescripteur.publish_status == "published",
    ).distinct().order_by(Prescripteur.corps).all()
    return _resp(data=[r[0] for r in rows if r[0]])


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------

def _patient_to_dict(p):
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
        "citizenship": p.citizenship,
        "region": p.region,
        "prefecture": p.prefecture,
        "commune": p.commune,
        "ville": p.ville,
        "quartier": p.quartier,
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


@db_bp.route("/patients", methods=["GET"])
@jwt_or_api_key_required
def list_patients():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    regime = request.args.get("regime", "").strip()
    card_type = request.args.get("card_type", "").strip()
    sex = request.args.get("sex", "").strip()
    active_filter = request.args.get("active", "").strip()

    q = apply_publish_filter(Patient.query, Patient)

    if search:
        q = q.filter(or_(
            Patient.amu_number.ilike(f"%{search}%"),
            Patient.first_name.ilike(f"%{search}%"),
            Patient.last_name.ilike(f"%{search}%"),
            Patient.insurance_number.ilike(f"%{search}%"),
            Patient.card_number.ilike(f"%{search}%"),
        ))
    if regime:
        q = q.filter(Patient.regime == regime)
    if card_type:
        q = q.filter(Patient.card_type == card_type)
    if sex:
        q = q.filter(Patient.sex == sex)
    if active_filter:
        q = q.filter(Patient.active == (active_filter.lower() == "true"))

    q = q.order_by(Patient.regime, Patient.last_name, Patient.first_name)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(
        data={
            "items": [_patient_to_dict(p) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        },
        message=f"{total} patient(s) trouve(s)",
    )


@db_bp.route("/patients/regimes", methods=["GET"])
@jwt_or_api_key_required
def patients_regimes():
    rows = db.session.query(Patient.regime).filter(
        Patient.regime.isnot(None),
        Patient.regime != "",
        Patient.publish_status == "published",
    ).distinct().order_by(Patient.regime).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/patients/card-types", methods=["GET"])
@jwt_or_api_key_required
def patients_card_types():
    rows = db.session.query(Patient.card_type).filter(
        Patient.card_type.isnot(None),
        Patient.card_type != "",
        Patient.publish_status == "published",
    ).distinct().order_by(Patient.card_type).all()
    return _resp(data=[r[0] for r in rows])


@db_bp.route("/patients/export", methods=["GET"])
@jwt_or_api_key_required
def export_patients():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = Patient.query.filter_by(publish_status="published").order_by(
        Patient.regime, Patient.last_name, Patient.first_name
    )
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_patient_to_dict(p) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@db_bp.route("/patients/<string:amu_number>", methods=["GET"])
@jwt_or_api_key_required
def get_patient(amu_number):
    q = apply_publish_filter(Patient.query, Patient)
    patient = q.filter_by(amu_number=amu_number.strip()).first()
    if not patient:
        return _resp(error="Patient non trouve", code=404)
    return _resp(data=_patient_to_dict(patient))


# --- Patient stats cache (in-memory, TTL-based) ---
_patient_stats_cache: dict = {}  # key: regime -> {"data": ..., "ts": float}
_PATIENT_STATS_TTL = 300  # 5 minutes

import time as _time
from dateutil.relativedelta import relativedelta as _relativedelta


@db_bp.route("/patients/stats", methods=["GET"])
@jwt_or_api_key_required
def patients_stats():
    """Stats par regime en une seule requete SQL agrege + cache 5 min."""
    regime = request.args.get("regime", "").strip()
    cache_key = regime or "__all__"

    # Serve from cache if fresh
    cached = _patient_stats_cache.get(cache_key)
    if cached and (_time.time() - cached["ts"]) < _PATIENT_STATS_TTL:
        return _resp(data=cached["data"])

    today = datetime.now().date()
    limit_6m = today - _relativedelta(months=6)
    limit_21 = today - _relativedelta(years=21)
    limit_26 = today - _relativedelta(years=26)

    filters = [Patient.publish_status == "published"]
    if regime:
        filters.append(Patient.regime == regime)

    # Single aggregated query: total, sex breakdown, age breakdown
    row = db.session.query(
        func.count(Patient.id).label("total"),
        func.count(case((Patient.sex == "M", 1))).label("male"),
        func.count(case((Patient.sex == "F", 1))).label("female"),
        func.count(case((Patient.birth_date > limit_6m, 1))).label("age_0_6m"),
        func.count(case(((Patient.birth_date <= limit_6m) & (Patient.birth_date > limit_21), 1))).label("age_6m_21"),
        func.count(case(((Patient.birth_date <= limit_21) & (Patient.birth_date > limit_26), 1))).label("age_21_26"),
        func.count(case((Patient.birth_date <= limit_26, 1))).label("age_26_plus"),
        func.count(case((Patient.birth_date.is_(None), 1))).label("age_unknown"),
        func.count(case((Patient.card_type == "P", 1))).label("principaux"),
        func.count(case((Patient.card_type == "A", 1))).label("ayants_droit"),
    ).filter(*filters).one()

    other_sex = row.total - row.male - row.female
    by_sex = {"M": row.male, "F": row.female}
    if other_sex > 0:
        by_sex["inconnu"] = other_sex

    result = {
        "total": row.total,
        "principaux": row.principaux,
        "ayants_droit": row.ayants_droit,
        "by_sex": by_sex,
        "by_age": {
            "0-6mois": row.age_0_6m,
            "6mois-21ans": row.age_6m_21,
            "21-26ans": row.age_21_26,
            "26ans+": row.age_26_plus,
            "inconnu": row.age_unknown,
        },
    }

    _patient_stats_cache[cache_key] = {"data": result, "ts": _time.time()}
    return _resp(data=result)


# ---------------------------------------------------------------------------
# Diseases (Pathologies)
# ---------------------------------------------------------------------------

def _disease_to_dict(d):
    return {
        "id": d.id, "code": d.code, "name": d.name,
        "description": d.description, "icd_version": d.icd_version,
        "icd_year": d.icd_year, "symptoms": d.symptoms,
        "treatment": d.treatment, "prevention": d.prevention,
        "complications": d.complications, "active": d.active,
        "is_longterm": d.is_longterm, "extra_info": d.extra_info,
        "first_seen_at": d.first_seen_at.isoformat() if d.first_seen_at else None,
        "last_seen_at": d.last_seen_at.isoformat() if d.last_seen_at else None,
    }


@db_bp.route("/diseases", methods=["GET"])
@jwt_or_api_key_required
def list_diseases():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    is_longterm = request.args.get("is_longterm", "").strip()
    active_filter = request.args.get("active", "").strip()
    icd_version = request.args.get("icd_version", "").strip()

    q = apply_publish_filter(Disease.query, Disease)

    if search:
        q = q.filter(or_(
            Disease.code.ilike(f"%{search}%"),
            Disease.name.ilike(f"%{search}%"),
            Disease.description.ilike(f"%{search}%"),
        ))
    if is_longterm:
        q = q.filter(Disease.is_longterm == (is_longterm.lower() in ("true", "1", "oui")))
    if active_filter:
        q = q.filter(Disease.active == (active_filter.lower() in ("true", "1", "oui")))
    if icd_version:
        q = q.filter(Disease.icd_version == icd_version)
    else:
        # Use default ICD version if not specified
        from models import Config, DEFAULT_ICD_VERSION_KEY
        default_version = Config.get(DEFAULT_ICD_VERSION_KEY, "icd10")
        q = q.filter(Disease.icd_version == default_version)

    q = q.order_by(Disease.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_disease_to_dict(d) for d in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@db_bp.route("/diseases/export", methods=["GET"])
@jwt_or_api_key_required
def export_diseases():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(5000, max(1, int(request.args.get("page_size", 1000))))
    q = apply_publish_filter(Disease.query, Disease).order_by(Disease.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return _resp(data={
        "items": [_disease_to_dict(d) for d in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@db_bp.route("/diseases/<string:code>", methods=["GET"])
@jwt_or_api_key_required
def get_disease(code):
    q = apply_publish_filter(Disease.query, Disease)
    disease = q.filter_by(code=code.strip()).first()
    if not disease:
        return _resp(error="Pathologie non trouvée", code=404)
    # Include linked ALDs
    alds = AldRef.query.filter_by(disease_code=disease.code).all()
    data = _disease_to_dict(disease)
    data["alds"] = [_ald_to_dict(a) for a in alds]
    return _resp(data=data)


# ---------------------------------------------------------------------------
# ALD (Affections de Longue Durée)
# ---------------------------------------------------------------------------

def _ald_to_dict(a):
    return {
        "id": a.id, "code": a.code, "name": a.name,
        "active": a.active, "is_longterm": a.is_longterm,
        "disease_code": a.disease_code, "extra_info": a.extra_info,
        "first_seen_at": a.first_seen_at.isoformat() if a.first_seen_at else None,
        "last_seen_at": a.last_seen_at.isoformat() if a.last_seen_at else None,
    }


@db_bp.route("/ald", methods=["GET"])
@jwt_or_api_key_required
def list_ald():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    active_filter = request.args.get("active", "").strip()
    disease_code = request.args.get("disease_code", "").strip()

    q = apply_publish_filter(AldRef.query, AldRef)

    if search:
        q = q.filter(or_(
            AldRef.code.ilike(f"%{search}%"),
            AldRef.name.ilike(f"%{search}%"),
        ))
    if active_filter:
        q = q.filter(AldRef.active == (active_filter.lower() in ("true", "1", "oui")))
    if disease_code:
        q = q.filter(AldRef.disease_code == disease_code)

    q = q.order_by(AldRef.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_ald_to_dict(a) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@db_bp.route("/ald/export", methods=["GET"])
@jwt_or_api_key_required
def export_ald():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(5000, max(1, int(request.args.get("page_size", 1000))))
    q = apply_publish_filter(AldRef.query, AldRef).order_by(AldRef.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return _resp(data={
        "items": [_ald_to_dict(a) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@db_bp.route("/ald/<string:code>", methods=["GET"])
@jwt_or_api_key_required
def get_ald(code):
    q = apply_publish_filter(AldRef.query, AldRef)
    ald = q.filter_by(code=code.strip()).first()
    if not ald:
        return _resp(error="ALD non trouvée", code=404)
    data = _ald_to_dict(ald)
    if ald.disease:
        data["disease"] = _disease_to_dict(ald.disease)
    return _resp(data=data)


# ---------------------------------------------------------------------------
# Découpage administratif togolais (référentiel pour autocomplétion)
# ---------------------------------------------------------------------------

@db_bp.route("/regions", methods=["GET"])
@jwt_or_api_key_required
def list_regions():
    """Liste les 5 régions du Togo."""
    items = Region.query.order_by(Region.name).all()
    return _resp(data={
        "items": [{"id": r.id, "code": r.code, "name": r.name} for r in items],
        "total": len(items),
    })


@db_bp.route("/regions/<int:region_id>/prefectures", methods=["GET"])
@jwt_or_api_key_required
def list_prefectures_by_region(region_id):
    """Liste les préfectures d'une région."""
    region = Region.query.get(region_id)
    if not region:
        return _resp(error="Région non trouvée", code=404)
    items = Prefecture.query.filter_by(region_id=region_id).order_by(Prefecture.name).all()
    return _resp(data={
        "region": {"id": region.id, "code": region.code, "name": region.name},
        "items": [{"id": p.id, "code": p.code, "name": p.name} for p in items],
        "total": len(items),
    })


@db_bp.route("/prefectures", methods=["GET"])
@jwt_or_api_key_required
def list_prefectures():
    """Liste toutes les préfectures avec leur région (filtrable par ?region_id=)."""
    region_id = request.args.get("region_id", type=int)
    q = Prefecture.query
    if region_id:
        q = q.filter_by(region_id=region_id)
    items = q.order_by(Prefecture.name).all()
    return _resp(data={
        "items": [
            {"id": p.id, "code": p.code, "name": p.name,
             "region": {"id": p.region.id, "code": p.region.code, "name": p.region.name}}
            for p in items
        ],
        "total": len(items),
    })


@db_bp.route("/prefectures/<int:prefecture_id>/communes", methods=["GET"])
@jwt_or_api_key_required
def list_communes_by_prefecture(prefecture_id):
    """Liste les communes d'une préfecture."""
    prefecture = Prefecture.query.get(prefecture_id)
    if not prefecture:
        return _resp(error="Préfecture non trouvée", code=404)
    items = Commune.query.filter_by(prefecture_id=prefecture_id).order_by(Commune.name).all()
    return _resp(data={
        "prefecture": {"id": prefecture.id, "code": prefecture.code, "name": prefecture.name},
        "items": [{"id": c.id, "code": c.code, "name": c.name} for c in items],
        "total": len(items),
    })


@db_bp.route("/communes", methods=["GET"])
@jwt_or_api_key_required
def list_communes():
    """Liste toutes les communes (filtrable par ?prefecture_id= ou ?region_id=)."""
    prefecture_id = request.args.get("prefecture_id", type=int)
    region_id = request.args.get("region_id", type=int)
    q = Commune.query
    if prefecture_id:
        q = q.filter_by(prefecture_id=prefecture_id)
    elif region_id:
        q = q.join(Prefecture).filter(Prefecture.region_id == region_id)
    items = q.order_by(Commune.name).all()
    return _resp(data={
        "items": [
            {"id": c.id, "code": c.code, "name": c.name,
             "prefecture": {"id": c.prefecture.id, "code": c.prefecture.code, "name": c.prefecture.name}}
            for c in items
        ],
        "total": len(items),
    })
