"""
TNS Référentiel API v2
=======================
Blueprint providing /api/v2/tns/ endpoints for the TNS referential data.
"""

from flask import Blueprint, request, jsonify, g
from sqlalchemy import or_, func, text
from datetime import datetime, date

from extensions import db
from decorators import jwt_or_api_key_required, role_required, apply_publish_filter
from tns.models import (
    TnsCategory, TnsActe, TnsActeTarifPrestataire, TnsActeHospitalisation,
    TnsProduitSante, TnsGroupe, TnsActeGroupe,
    TnsHistoriquePrixActe, TnsHistoriquePrixProduit, TnsHistoriqueTarifHospitalisation,
)

tns_bp = Blueprint("tns_api", __name__, url_prefix="/api/v2/tns")


# ---------------------------------------------------------------------------
# Response helper (same envelope as db_api.py)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Dict helpers
# ---------------------------------------------------------------------------

def _category_to_dict(c):
    return {
        "id": c.id, "code": c.code, "nom": c.nom,
        "description": c.description, "parent_id": c.parent_id,
        "type": c.type,
    }


def _tarif_prest_to_dict(t):
    return {
        "id": t.id, "acte_id": t.acte_id,
        "type_prestataire": t.type_prestataire,
        "base_remboursement": float(t.base_remboursement) if t.base_remboursement else None,
        "taux_prise_en_charge": float(t.taux_prise_en_charge) if t.taux_prise_en_charge else None,
        "statut_remboursement": t.statut_remboursement,
        "actif": t.actif,
    }


def _acte_to_dict(a, include_tarifs=True):
    d = {
        "id": a.id, "code": a.code, "libelle": a.libelle,
        "description": a.description, "category_id": a.category_id,
        "unite": a.unite, "conditions": a.conditions,
        "is_section_header": a.is_section_header, "ordre": a.ordre,
        "actif": a.actif, "source_file": a.source_file,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }
    if include_tarifs:
        d["tarifs_prestataire"] = [_tarif_prest_to_dict(t) for t in a.tarifs_prestataire]
    if a.category:
        d["category_nom"] = a.category.nom
        d["category_type"] = a.category.type
    return d


def _produit_to_dict(p):
    return {
        "id": p.id, "code_produit": p.code_produit,
        "nom_medicament": p.nom_medicament, "dci": p.dci,
        "classe_pharmacotherapeutique": p.classe_pharmacotherapeutique,
        "forme": p.forme, "dosage": p.dosage,
        "quantite": p.quantite, "unite": p.unite,
        "emballage": p.emballage, "type_produit": p.type_produit,
        "prix_public": float(p.prix_public) if p.prix_public else None,
        "base_remboursement": float(p.base_remboursement) if p.base_remboursement else None,
        "taux_remboursement": float(p.taux_remboursement) if p.taux_remboursement else None,
        "statut_remboursement": p.statut_remboursement,
        "actif": p.actif,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


def _groupe_to_dict(g, include_children=False):
    d = {
        "id": g.id, "nom": g.nom, "description": g.description,
        "parent_id": g.parent_id, "source_type": g.source_type,
        "level": g.level, "ordre": g.ordre, "visible": g.visible,
    }
    if include_children:
        d["children"] = [_groupe_to_dict(c, include_children=True) for c in g.children]
        own = TnsActeGroupe.query.filter_by(groupe_id=g.id).count()
        children_total = sum(c.get("actes_count", 0) for c in d["children"])
        d["actes_count"] = own + children_total
    return d


def _historique_prix_acte_to_dict(h):
    return {
        "id": h.id, "tarif_prestataire_id": h.tarif_prestataire_id,
        "base_remboursement": float(h.base_remboursement) if h.base_remboursement else None,
        "taux_prise_en_charge": float(h.taux_prise_en_charge) if h.taux_prise_en_charge else None,
        "date_debut": h.date_debut.isoformat() if h.date_debut else None,
        "date_fin": h.date_fin.isoformat() if h.date_fin else None,
        "motif_changement": h.motif_changement,
        "created_by": h.created_by,
    }


def _historique_prix_produit_to_dict(h):
    return {
        "id": h.id, "produit_id": h.produit_id,
        "prix_public": float(h.prix_public) if h.prix_public else None,
        "base_remboursement": float(h.base_remboursement) if h.base_remboursement else None,
        "taux_remboursement": float(h.taux_remboursement) if h.taux_remboursement else None,
        "date_debut": h.date_debut.isoformat() if h.date_debut else None,
        "date_fin": h.date_fin.isoformat() if h.date_fin else None,
        "motif_changement": h.motif_changement,
    }


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

@tns_bp.route("/stats", methods=["GET"])
@jwt_or_api_key_required
def tns_stats():
    data = {
        "categories": apply_publish_filter(TnsCategory.query, TnsCategory).count(),
        "actes": apply_publish_filter(TnsActe.query.filter_by(actif=True, is_section_header=False), TnsActe).count(),
        "actes_total": apply_publish_filter(TnsActe.query, TnsActe).count(),
        "tarifs_prestataire": apply_publish_filter(TnsActeTarifPrestataire.query, TnsActeTarifPrestataire).count(),
        "produits_sante": apply_publish_filter(TnsProduitSante.query.filter_by(actif=True), TnsProduitSante).count(),
        "groupes": apply_publish_filter(TnsGroupe.query, TnsGroupe).count(),
        "historique_prix_actes": TnsHistoriquePrixActe.query.count(),
        "historique_prix_produits": TnsHistoriquePrixProduit.query.count(),
    }
    # Actes par type de catégorie
    rows = db.session.execute(text("""
        SELECT c.type, COUNT(a.id) as cnt
        FROM tns_actes a JOIN tns_categories c ON a.category_id = c.id
        WHERE a.actif = true AND a.is_section_header = false
        GROUP BY c.type ORDER BY c.type
    """)).fetchall()
    data["actes_par_type"] = {r[0]: r[1] for r in rows}

    # Dernière mise à jour
    derniere = db.session.query(func.max(TnsActe.updated_at)).scalar()
    data["derniere_mise_a_jour"] = derniere.isoformat() + "Z" if derniere else None

    return _resp(data=data, message="Statistiques TNS")


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

@tns_bp.route("/categories", methods=["GET"])
@jwt_or_api_key_required
def tns_categories_list():
    q = apply_publish_filter(TnsCategory.query, TnsCategory)
    cat_type = request.args.get("type")
    parent_id = request.args.get("parent_id")
    if cat_type:
        q = q.filter(TnsCategory.type == cat_type)
    if parent_id:
        q = q.filter(TnsCategory.parent_id == int(parent_id))
    cats = q.order_by(TnsCategory.nom).all()
    return _resp(data=[_category_to_dict(c) for c in cats])


@tns_bp.route("/categories/tree", methods=["GET"])
@jwt_or_api_key_required
def tns_categories_tree():
    cat_type = request.args.get("type")
    q = apply_publish_filter(TnsCategory.query.filter(TnsCategory.parent_id.is_(None)), TnsCategory)
    if cat_type:
        q = q.filter(TnsCategory.type == cat_type)
    roots = q.order_by(TnsCategory.nom).all()

    def build_tree(cat):
        d = _category_to_dict(cat)
        children = TnsCategory.query.filter_by(parent_id=cat.id).order_by(TnsCategory.nom).all()
        d["children"] = [build_tree(c) for c in children]
        own = TnsActe.query.filter_by(category_id=cat.id, actif=True, is_section_header=False).count()
        children_total = sum(c["actes_count"] for c in d["children"])
        d["actes_count"] = own + children_total
        return d

    return _resp(data=[build_tree(r) for r in roots])


# ---------------------------------------------------------------------------
# Groupes
# ---------------------------------------------------------------------------

@tns_bp.route("/groupes/source-types", methods=["GET"])
@jwt_or_api_key_required
def tns_groupes_source_types():
    rows = apply_publish_filter(db.session.query(TnsGroupe.source_type), TnsGroupe).distinct().all()
    return _resp(data=[r[0] for r in rows if r[0]])


@tns_bp.route("/groupes/tree", methods=["GET"])
@jwt_or_api_key_required
def tns_groupes_tree():
    source_type = request.args.get("source_type")
    include_hidden = request.args.get("include_hidden", "false").lower() == "true"

    q = apply_publish_filter(TnsGroupe.query.filter(TnsGroupe.parent_id.is_(None)), TnsGroupe)
    if source_type:
        q = q.filter(TnsGroupe.source_type == source_type)
    if not include_hidden:
        q = q.filter(TnsGroupe.visible == True)
    roots = q.order_by(TnsGroupe.ordre, TnsGroupe.nom).all()
    return _resp(data=[_groupe_to_dict(g, include_children=True) for g in roots])


@tns_bp.route("/groupes/<int:gid>", methods=["GET"])
@jwt_or_api_key_required
def tns_groupe_detail(gid):
    g = TnsGroupe.query.get_or_404(gid)
    d = _groupe_to_dict(g, include_children=True)
    # Breadcrumb
    breadcrumb = []
    current = g
    while current:
        breadcrumb.insert(0, {"id": current.id, "nom": current.nom})
        current = TnsGroupe.query.get(current.parent_id) if current.parent_id else None
    d["breadcrumb"] = breadcrumb
    return _resp(data=d)


@tns_bp.route("/groupes/<int:gid>/actes", methods=["GET"])
@jwt_or_api_key_required
def tns_groupe_actes(gid):
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    include_children = request.args.get("include_children", "true").lower() == "true"

    groupe_ids = [gid]
    if include_children:
        def collect_ids(pid):
            children = TnsGroupe.query.filter_by(parent_id=pid).all()
            for c in children:
                groupe_ids.append(c.id)
                collect_ids(c.id)
        collect_ids(gid)

    q = apply_publish_filter(TnsActe.query.join(TnsActeGroupe, TnsActeGroupe.acte_id == TnsActe.id).filter(
        TnsActeGroupe.groupe_id.in_(groupe_ids),
        TnsActe.actif == True,
    ), TnsActe).order_by(TnsActeGroupe.ordre, TnsActe.ordre)

    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_acte_to_dict(a) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


# ---------------------------------------------------------------------------
# Actes
# ---------------------------------------------------------------------------

@tns_bp.route("/actes", methods=["GET"])
@jwt_or_api_key_required
def tns_actes_list():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    category_id = request.args.get("category_id")
    type_prestataire = request.args.get("type_prestataire")
    code = request.args.get("code", "").strip()
    groupe_id = request.args.get("groupe_id")
    exclude_hospitalisation = request.args.get("exclude_hospitalisation", "false").lower() == "true"
    view_mode = request.args.get("view_mode", "code")  # code | sections
    actif = request.args.get("actif", "true").lower()

    q = apply_publish_filter(TnsActe.query, TnsActe)

    if actif == "true":
        q = q.filter(TnsActe.actif == True)

    if view_mode == "code":
        q = q.filter(TnsActe.is_section_header == False)

    if search:
        q = q.filter(or_(
            TnsActe.libelle.ilike(f"%{search}%"),
            TnsActe.code.ilike(f"%{search}%"),
        ))

    if code:
        q = q.filter(TnsActe.code.ilike(f"%{code}%"))

    if category_id:
        # Include child categories
        cat_ids = [int(category_id)]
        children = TnsCategory.query.filter_by(parent_id=int(category_id)).all()
        cat_ids.extend([c.id for c in children])
        q = q.filter(TnsActe.category_id.in_(cat_ids))

    if type_prestataire:
        q = q.filter(TnsActe.tarifs_prestataire.any(
            TnsActeTarifPrestataire.type_prestataire == type_prestataire
        ))

    if exclude_hospitalisation:
        hospi_ids = [c.id for c in TnsCategory.query.filter_by(type="HOSPITALISATION").all()]
        if hospi_ids:
            q = q.filter(~TnsActe.category_id.in_(hospi_ids))

    if groupe_id:
        gids = [int(groupe_id)]
        include_children = request.args.get("include_children", "true").lower() == "true"
        if include_children:
            def collect(pid):
                ch = TnsGroupe.query.filter_by(parent_id=pid).all()
                for c in ch:
                    gids.append(c.id)
                    collect(c.id)
            collect(int(groupe_id))
        q = q.filter(TnsActe.groupe_associations.any(TnsActeGroupe.groupe_id.in_(gids)))

    q = q.order_by(TnsActe.ordre.nullslast(), TnsActe.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_acte_to_dict(a) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@tns_bp.route("/actes/types-prestataires", methods=["GET"])
@jwt_or_api_key_required
def tns_actes_types_prestataires():
    rows = apply_publish_filter(db.session.query(TnsActeTarifPrestataire.type_prestataire), TnsActeTarifPrestataire).distinct().all()
    return _resp(data=sorted([r[0] for r in rows if r[0]]))


@tns_bp.route("/actes/<int:aid>", methods=["GET"])
@jwt_or_api_key_required
def tns_acte_detail(aid):
    a = TnsActe.query.get_or_404(aid)
    d = _acte_to_dict(a)
    # Add groupes info
    d["groupes"] = []
    for ag in a.groupe_associations:
        g = TnsGroupe.query.get(ag.groupe_id)
        if g:
            d["groupes"].append({"id": g.id, "nom": g.nom, "source_type": g.source_type})
    # Hospitalisation details
    if a.hospitalisation_details:
        hd = a.hospitalisation_details
        d["hospitalisation"] = {
            "id": hd.id, "salle_hospitalisation": hd.salle_hospitalisation,
            "type_commodite": hd.type_commodite, "bed_min": hd.bed_min,
            "bed_max": hd.bed_max, "duree_sejour": hd.duree_sejour,
            "jour_debut": hd.jour_debut, "jour_fin": hd.jour_fin,
        }
    return _resp(data=d)


@tns_bp.route("/actes/<int:aid>/prix", methods=["GET"])
@jwt_or_api_key_required
def tns_acte_prix(aid):
    type_prest = request.args.get("type_prestataire")
    date_str = request.args.get("date")
    target = date.fromisoformat(date_str) if date_str else date.today()

    tp_q = TnsActeTarifPrestataire.query.filter_by(acte_id=aid)
    if type_prest:
        tp_q = tp_q.filter_by(type_prestataire=type_prest)
    tarif_prest = tp_q.first()

    if not tarif_prest:
        return _resp(error="Tarif prestataire non trouvé", code=404)

    h = TnsHistoriquePrixActe.query.filter(
        TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prest.id,
        TnsHistoriquePrixActe.date_debut <= target,
        or_(TnsHistoriquePrixActe.date_fin.is_(None), TnsHistoriquePrixActe.date_fin >= target)
    ).order_by(TnsHistoriquePrixActe.date_debut.desc()).first()

    if h:
        return _resp(data={
            "base_remboursement": float(h.base_remboursement) if h.base_remboursement else None,
            "taux_prise_en_charge": float(h.taux_prise_en_charge) if h.taux_prise_en_charge else None,
            "date_debut": h.date_debut.isoformat(), "date_fin": h.date_fin.isoformat() if h.date_fin else None,
        })

    # Fallback to current tarif
    return _resp(data={
        "base_remboursement": float(tarif_prest.base_remboursement) if tarif_prest.base_remboursement else None,
        "taux_prise_en_charge": float(tarif_prest.taux_prise_en_charge) if tarif_prest.taux_prise_en_charge else None,
        "date_debut": None, "date_fin": None,
    })


@tns_bp.route("/actes/<int:aid>/historique-prix", methods=["GET"])
@jwt_or_api_key_required
def tns_acte_historique_prix(aid):
    type_prest = request.args.get("type_prestataire")
    tp_q = TnsActeTarifPrestataire.query.filter_by(acte_id=aid)
    if type_prest:
        tp_q = tp_q.filter_by(type_prestataire=type_prest)
    tarifs = tp_q.all()

    result = {}
    for tp in tarifs:
        hists = TnsHistoriquePrixActe.query.filter_by(
            tarif_prestataire_id=tp.id
        ).order_by(TnsHistoriquePrixActe.date_debut.desc()).all()
        result[tp.type_prestataire] = [_historique_prix_acte_to_dict(h) for h in hists]

    return _resp(data=result)


@tns_bp.route("/actes/<int:aid>/evolution-prix", methods=["GET"])
@jwt_or_api_key_required
def tns_acte_evolution_prix(aid):
    type_prest = request.args.get("type_prestataire")
    tp_q = TnsActeTarifPrestataire.query.filter_by(acte_id=aid)
    if type_prest:
        tp_q = tp_q.filter_by(type_prestataire=type_prest)
    tp = tp_q.first()
    if not tp:
        return _resp(data=[])

    hists = TnsHistoriquePrixActe.query.filter_by(
        tarif_prestataire_id=tp.id
    ).order_by(TnsHistoriquePrixActe.date_debut.asc()).all()

    return _resp(data=[{
        "date": h.date_debut.isoformat(),
        "base_remboursement": float(h.base_remboursement) if h.base_remboursement else 0,
        "taux": float(h.taux_prise_en_charge) if h.taux_prise_en_charge else 0,
    } for h in hists])


# ---------------------------------------------------------------------------
# Produits
# ---------------------------------------------------------------------------

@tns_bp.route("/produits", methods=["GET"])
@jwt_or_api_key_required
def tns_produits_list():
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search = request.args.get("search", "").strip()
    classe = request.args.get("classe", "").strip()
    forme = request.args.get("forme", "").strip()
    type_produit = request.args.get("type_produit", "").strip()
    code = request.args.get("code", "").strip()
    actif = request.args.get("actif", "true").lower()

    q = apply_publish_filter(TnsProduitSante.query, TnsProduitSante)

    if actif == "true":
        q = q.filter(TnsProduitSante.actif == True)

    if search:
        q = q.filter(or_(
            TnsProduitSante.nom_medicament.ilike(f"%{search}%"),
            TnsProduitSante.dci.ilike(f"%{search}%"),
            TnsProduitSante.code_produit.ilike(f"%{search}%"),
        ))

    if code:
        q = q.filter(TnsProduitSante.code_produit.ilike(f"%{code}%"))
    if classe:
        q = q.filter(TnsProduitSante.classe_pharmacotherapeutique.ilike(f"%{classe}%"))
    if forme:
        q = q.filter(TnsProduitSante.forme.ilike(f"%{forme}%"))
    if type_produit:
        q = q.filter(TnsProduitSante.type_produit == type_produit)

    q = q.order_by(TnsProduitSante.nom_medicament)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_produit_to_dict(p) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@tns_bp.route("/produits/classes", methods=["GET"])
@jwt_or_api_key_required
def tns_produits_classes():
    rows = apply_publish_filter(db.session.query(TnsProduitSante.classe_pharmacotherapeutique).filter(
        TnsProduitSante.classe_pharmacotherapeutique.isnot(None),
        TnsProduitSante.actif == True,
    ), TnsProduitSante).distinct().order_by(TnsProduitSante.classe_pharmacotherapeutique).all()
    return _resp(data=[r[0] for r in rows if r[0]])


@tns_bp.route("/produits/formes", methods=["GET"])
@jwt_or_api_key_required
def tns_produits_formes():
    rows = apply_publish_filter(db.session.query(TnsProduitSante.forme).filter(
        TnsProduitSante.forme.isnot(None),
        TnsProduitSante.actif == True,
    ), TnsProduitSante).distinct().order_by(TnsProduitSante.forme).all()
    return _resp(data=[r[0] for r in rows if r[0]])


@tns_bp.route("/produits/<int:pid>", methods=["GET"])
@jwt_or_api_key_required
def tns_produit_detail(pid):
    p = TnsProduitSante.query.get_or_404(pid)
    return _resp(data=_produit_to_dict(p))


@tns_bp.route("/produits/<int:pid>/prix", methods=["GET"])
@jwt_or_api_key_required
def tns_produit_prix(pid):
    date_str = request.args.get("date")
    target = date.fromisoformat(date_str) if date_str else date.today()

    h = TnsHistoriquePrixProduit.query.filter(
        TnsHistoriquePrixProduit.produit_id == pid,
        TnsHistoriquePrixProduit.date_debut <= target,
        or_(TnsHistoriquePrixProduit.date_fin.is_(None), TnsHistoriquePrixProduit.date_fin >= target)
    ).order_by(TnsHistoriquePrixProduit.date_debut.desc()).first()

    if h:
        return _resp(data=_historique_prix_produit_to_dict(h))

    p = TnsProduitSante.query.get_or_404(pid)
    return _resp(data={
        "prix_public": float(p.prix_public) if p.prix_public else None,
        "base_remboursement": float(p.base_remboursement) if p.base_remboursement else None,
        "taux_remboursement": float(p.taux_remboursement) if p.taux_remboursement else None,
    })


@tns_bp.route("/produits/<int:pid>/historique-prix", methods=["GET"])
@jwt_or_api_key_required
def tns_produit_historique_prix(pid):
    hists = TnsHistoriquePrixProduit.query.filter_by(produit_id=pid).order_by(
        TnsHistoriquePrixProduit.date_debut.desc()
    ).all()
    return _resp(data=[_historique_prix_produit_to_dict(h) for h in hists])


@tns_bp.route("/produits/<int:pid>/evolution-prix", methods=["GET"])
@jwt_or_api_key_required
def tns_produit_evolution_prix(pid):
    hists = TnsHistoriquePrixProduit.query.filter_by(produit_id=pid).order_by(
        TnsHistoriquePrixProduit.date_debut.asc()
    ).all()
    return _resp(data=[{
        "date": h.date_debut.isoformat(),
        "prix_public": float(h.prix_public) if h.prix_public else 0,
        "base_remboursement": float(h.base_remboursement) if h.base_remboursement else 0,
        "taux": float(h.taux_remboursement) if h.taux_remboursement else 0,
    } for h in hists])


# ---------------------------------------------------------------------------
# Hospitalisation
# ---------------------------------------------------------------------------

@tns_bp.route("/hospitalisation/options", methods=["GET"])
@jwt_or_api_key_required
def tns_hospitalisation_options():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()
    return _resp(data=svc.get_options())


@tns_bp.route("/hospitalisation/tarifs", methods=["GET"])
@jwt_or_api_key_required
def tns_hospitalisation_simuler():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()

    type_prest = request.args.get("type_prestataire", "")
    type_commodite = request.args.get("type_commodite", "")
    nombre_lits = int(request.args.get("nombre_lits", 1))
    duree_sejour = int(request.args.get("duree_sejour", 1))
    prix_str = request.args.get("prix_journalier_prestataire")
    date_str = request.args.get("date")

    from decimal import Decimal
    prix = Decimal(prix_str) if prix_str else None
    target = date.fromisoformat(date_str) if date_str else None

    result = svc.calculer_cout(
        type_prestataire=type_prest,
        type_commodite=type_commodite,
        nombre_lits=nombre_lits,
        duree_sejour=duree_sejour,
        date_cible=target,
        prix_journalier_prestataire=prix,
    )
    return _resp(data=result)


@tns_bp.route("/hospitalisation/liste", methods=["GET"])
@jwt_or_api_key_required
def tns_hospitalisation_liste():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()

    type_prest = request.args.get("type_prestataire")
    type_commodite = request.args.get("type_commodite")
    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))

    result = svc.get_liste_tarifs(
        type_prestataire=type_prest,
        type_commodite=type_commodite,
        page=page,
        page_size=page_size,
    )
    return _resp(data=result)


@tns_bp.route("/hospitalisation/actes/options", methods=["GET"])
@jwt_or_api_key_required
def tns_hospitalisation_actes_options():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()
    return _resp(data=svc.get_actes_options())


@tns_bp.route("/hospitalisation/actes/simuler", methods=["GET"])
@jwt_or_api_key_required
def tns_hospitalisation_acte_simuler():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()
    from decimal import Decimal

    acte_id = int(request.args.get("acte_id", 0))
    type_prest = request.args.get("type_prestataire")
    prix_str = request.args.get("prix_prestataire")
    quantite = int(request.args.get("quantite", 1))
    date_str = request.args.get("date")

    result = svc.simuler_acte({
        "acte_id": acte_id,
        "type_prestataire": type_prest,
        "prix_prestataire": Decimal(prix_str) if prix_str else None,
        "quantite": quantite,
        "date_calcul": date.fromisoformat(date_str) if date_str else None,
    })
    return _resp(data=result)


@tns_bp.route("/hospitalisation/actes/simuler-multi", methods=["POST"])
@jwt_or_api_key_required
def tns_hospitalisation_actes_simuler_multi():
    from tns.hospitalisation_service import HospitalisationService
    svc = HospitalisationService()

    body = request.get_json(silent=True) or {}
    result = svc.simuler_multi_actes(body)
    return _resp(data=result)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

@tns_bp.route("/search", methods=["GET"])
@jwt_or_api_key_required
def tns_search():
    q_term = request.args.get("q", "").strip()
    if not q_term:
        return _resp(data={"actes": [], "produits": [], "total_actes": 0, "total_produits": 0})

    page = max(1, int(request.args.get("page", 1)))
    page_size = min(100, max(1, int(request.args.get("page_size", 20))))
    search_type = request.args.get("type", "all")

    result = {"actes": [], "produits": [], "total_actes": 0, "total_produits": 0}

    if search_type in ("all", "actes"):
        aq = apply_publish_filter(TnsActe.query.filter(
            TnsActe.actif == True, TnsActe.is_section_header == False,
            or_(TnsActe.libelle.ilike(f"%{q_term}%"), TnsActe.code.ilike(f"%{q_term}%"))
        ), TnsActe)
        result["total_actes"] = aq.count()
        actes = aq.order_by(TnsActe.code).offset((page - 1) * page_size).limit(page_size).all()
        result["actes"] = [_acte_to_dict(a) for a in actes]

    if search_type in ("all", "produits"):
        pq = apply_publish_filter(TnsProduitSante.query.filter(
            TnsProduitSante.actif == True,
            or_(
                TnsProduitSante.nom_medicament.ilike(f"%{q_term}%"),
                TnsProduitSante.dci.ilike(f"%{q_term}%"),
                TnsProduitSante.code_produit.ilike(f"%{q_term}%"),
            )
        ), TnsProduitSante)
        result["total_produits"] = pq.count()
        produits = pq.order_by(TnsProduitSante.nom_medicament).offset((page - 1) * page_size).limit(page_size).all()
        result["produits"] = [_produit_to_dict(p) for p in produits]

    return _resp(data=result)


@tns_bp.route("/search/suggestions", methods=["GET"])
@jwt_or_api_key_required
def tns_search_suggestions():
    q_term = request.args.get("q", "").strip()
    limit = min(20, int(request.args.get("limit", 10)))
    if not q_term:
        return _resp(data=[])

    suggestions = set()

    codes = apply_publish_filter(db.session.query(TnsActe.code).filter(
        TnsActe.code.ilike(f"%{q_term}%"), TnsActe.code.isnot(None), TnsActe.actif == True
    ), TnsActe).limit(limit).all()
    suggestions.update(c[0] for c in codes if c[0])

    libelles = apply_publish_filter(db.session.query(TnsActe.libelle).filter(
        TnsActe.libelle.ilike(f"%{q_term}%"), TnsActe.actif == True
    ), TnsActe).limit(limit).all()
    suggestions.update(l[0] for l in libelles)

    noms = apply_publish_filter(db.session.query(TnsProduitSante.nom_medicament).filter(
        TnsProduitSante.nom_medicament.ilike(f"%{q_term}%"), TnsProduitSante.actif == True
    ), TnsProduitSante).limit(limit).all()
    suggestions.update(n[0] for n in noms)

    return _resp(data=sorted(suggestions)[:limit])


# ---------------------------------------------------------------------------
# Import (admin-only)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Bulk export endpoints (for Odoo sync — large page_size)
# ---------------------------------------------------------------------------

@tns_bp.route("/actes/export", methods=["GET"])
@jwt_or_api_key_required
def tns_export_actes():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))
    actif = request.args.get("actif", "true").lower()

    hospitalisation_category_ids = [
        c.id for c in TnsCategory.query.filter_by(type="HOSPITALISATION").all()
    ]

    q = TnsActe.query.filter_by(publish_status="published", is_section_header=False)
    if hospitalisation_category_ids:
        q = q.filter(~TnsActe.category_id.in_(hospitalisation_category_ids))
    if actif == "true":
        q = q.filter(TnsActe.actif == True)

    q = q.order_by(TnsActe.code)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_acte_to_dict(a, include_tarifs=True) for a in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@tns_bp.route("/produits/export", methods=["GET"])
@jwt_or_api_key_required
def tns_export_produits():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))
    actif = request.args.get("actif", "true").lower()

    q = TnsProduitSante.query.filter_by(publish_status="published")
    if actif == "true":
        q = q.filter(TnsProduitSante.actif == True)

    q = q.order_by(TnsProduitSante.nom_medicament)
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    return _resp(data={
        "items": [_produit_to_dict(p) for p in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


@tns_bp.route("/hospitalisation/export", methods=["GET"])
@jwt_or_api_key_required
def tns_export_hospitalisation():
    page = max(1, request.args.get("page", 1, type=int))
    page_size = min(5000, max(1, request.args.get("page_size", 1000, type=int)))

    q = TnsActeHospitalisation.query.filter_by(publish_status="published").join(
        TnsActe, TnsActeHospitalisation.acte_id == TnsActe.id
    ).filter(TnsActe.actif == True).order_by(TnsActeHospitalisation.id)

    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    def _hospi_export_dict(h):
        d = {
            "id": h.id, "acte_id": h.acte_id,
            "salle_hospitalisation": h.salle_hospitalisation,
            "type_commodite": h.type_commodite,
            "bed_min": h.bed_min, "bed_max": h.bed_max,
            "duree_sejour": h.duree_sejour,
            "jour_debut": h.jour_debut, "jour_fin": h.jour_fin,
        }
        if h.acte:
            d["code"] = h.acte.code
            d["libelle"] = h.acte.libelle
            d["description"] = h.acte.description
            d["conditions"] = h.acte.conditions
            d["tarifs_prestataire"] = [_tarif_prest_to_dict(t) for t in h.acte.tarifs_prestataire]
        return d

    return _resp(data={
        "items": [_hospi_export_dict(h) for h in items],
        "total": total, "page": page, "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    })


# ---------------------------------------------------------------------------
# Import (admin-only)
# ---------------------------------------------------------------------------

@tns_bp.route("/import/status", methods=["GET"])
@jwt_or_api_key_required
@role_required("admin", "manager")
def tns_import_status():
    from tns.import_service import ImportService
    svc = ImportService()
    return _resp(data=svc.get_import_stats())


@tns_bp.route("/import/all", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def tns_import_all():
    from tns.import_tns import run_import
    results = run_import("all")
    return _resp(data=results, message="Import TNS terminé")


@tns_bp.route("/import/<import_type>", methods=["POST"])
@jwt_or_api_key_required
@role_required("admin")
def tns_import_single(import_type):
    valid = {"actes-hospitalisation": "hospitalisation", "actes-labo-imagerie": "labo",
             "actes-non-ionisants": "non-ionisants", "produits-sante": "produits",
             "actes-specifiques": "specifiques"}
    ft = valid.get(import_type)
    if not ft:
        return _resp(error=f"Type d'import inconnu: {import_type}", code=400)

    from tns.import_tns import run_import
    results = run_import(ft)
    return _resp(data=results, message=f"Import TNS {import_type} terminé")
