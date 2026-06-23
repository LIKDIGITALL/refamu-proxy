"""
RefAMU Data Provider
=====================
Bridges the async RabbitMQ consumer with synchronous Flask-SQLAlchemy queries.
Each query runs in a ThreadPoolExecutor wrapped in a Flask app context.

Reuses the existing _to_dict helpers from db_api.py and tns/api.py.
"""

import asyncio
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Dict, Optional

# Add parent directory to sys.path so we can import from the main app
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

logger = logging.getLogger(__name__)


class DataProvider:
    """Runs synchronous SQLAlchemy queries from async code via thread pool."""

    def __init__(self, database_url: str, pool_size: int = 4):
        self._database_url = database_url
        self._app = None
        self._executor = ThreadPoolExecutor(
            max_workers=pool_size,
            thread_name_prefix="db-query",
        )

    def initialize(self):
        """Create a minimal Flask app for SQLAlchemy context. Call once."""
        os.environ["DATABASE_URL"] = self._database_url
        from app import create_app

        self._app = create_app()
        logger.info("DataProvider: Flask app context initialized")

    def shutdown(self):
        """Shutdown the thread pool."""
        self._executor.shutdown(wait=False)

    async def execute(self, func, *args, **kwargs) -> Any:
        """Run a synchronous DB function in the thread pool with app context."""
        loop = asyncio.get_event_loop()

        def _run():
            with self._app.app_context():
                return func(*args, **kwargs)

        return await loop.run_in_executor(self._executor, _run)

    # ===================================================================
    # CNSS Referential (db_api.py mirrors)
    # ===================================================================

    async def get_acte(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_acte, params)

    async def list_actes(self, params: dict) -> dict:
        return await self.execute(self._list_actes, params)

    async def export_actes(self, params: dict) -> dict:
        return await self.execute(self._export_actes, params)

    async def actes_chapitres(self) -> list:
        return await self.execute(self._actes_chapitres)

    async def actes_statuts(self) -> list:
        return await self.execute(self._actes_statuts)

    async def get_produit(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_produit, params)

    async def list_produits(self, params: dict) -> dict:
        return await self.execute(self._list_produits, params)

    async def export_produits(self, params: dict) -> dict:
        return await self.execute(self._export_produits, params)

    async def produits_types(self) -> list:
        return await self.execute(self._produits_types)

    async def produits_formes(self) -> list:
        return await self.execute(self._produits_formes)

    async def produits_statuts(self) -> list:
        return await self.execute(self._produits_statuts)

    async def produits_groupes(self) -> list:
        return await self.execute(self._produits_groupes)

    async def list_sejours(self, params: dict) -> dict:
        return await self.execute(self._list_sejours, params)

    async def export_sejours(self, params: dict) -> dict:
        return await self.execute(self._export_sejours, params)

    async def sejours_types(self) -> list:
        return await self.execute(self._sejours_types)

    async def sejours_salles(self) -> list:
        return await self.execute(self._sejours_salles)

    async def sejours_durees(self) -> list:
        return await self.execute(self._sejours_durees)

    async def get_prestataire(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_prestataire, params)

    async def list_prestataires(self, params: dict) -> dict:
        return await self.execute(self._list_prestataires, params)

    async def export_prestataires(self, params: dict) -> dict:
        return await self.execute(self._export_prestataires, params)

    async def prestataires_regions(self) -> list:
        return await self.execute(self._prestataires_regions)

    async def prestataires_types(self) -> list:
        return await self.execute(self._prestataires_types)

    async def prestataires_statuts(self) -> list:
        return await self.execute(self._prestataires_statuts)

    async def prestataires_secteurs(self) -> list:
        return await self.execute(self._prestataires_secteurs)

    async def prestataires_districts(self) -> list:
        return await self.execute(self._prestataires_districts)

    async def prestataires_niveaux(self) -> list:
        return await self.execute(self._prestataires_niveaux)

    async def get_prescripteur(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_prescripteur, params)

    async def list_prescripteurs(self, params: dict) -> dict:
        return await self.execute(self._list_prescripteurs, params)

    async def export_prescripteurs(self, params: dict) -> dict:
        return await self.execute(self._export_prescripteurs, params)

    async def prescripteurs_specialites(self) -> list:
        return await self.execute(self._prescripteurs_specialites)

    async def prescripteurs_corps(self) -> list:
        return await self.execute(self._prescripteurs_corps)

    async def types_prestataire_global(self) -> list:
        return await self.execute(self._types_prestataire_global)

    async def tarif_history(self, params: dict) -> dict:
        return await self.execute(self._tarif_history, params)

    async def stats(self) -> dict:
        return await self.execute(self._stats)

    async def search(self, params: dict) -> dict:
        return await self.execute(self._search, params)

    async def simulation_sejour(self, params: dict) -> dict:
        return await self.execute(self._simulation_sejour, params)

    # ===================================================================
    # Patients
    # ===================================================================

    async def get_patient(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_patient, params)

    async def list_patients(self, params: dict) -> dict:
        return await self.execute(self._list_patients, params)

    async def export_patients(self, params: dict) -> dict:
        return await self.execute(self._export_patients, params)

    async def patient_regimes(self) -> list:
        return await self.execute(self._patient_regimes)

    async def patient_card_types(self) -> list:
        return await self.execute(self._patient_card_types)

    async def search_patients(self, params: dict) -> dict:
        return await self.execute(self._search_patients, params)

    # ===================================================================
    # Diseases & ALD
    # ===================================================================

    async def get_disease(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_disease, params)

    async def list_diseases(self, params: dict) -> dict:
        return await self.execute(self._list_diseases, params)

    async def export_diseases(self, params: dict) -> dict:
        return await self.execute(self._export_diseases, params)

    async def get_ald(self, params: dict) -> Optional[dict]:
        return await self.execute(self._get_ald, params)

    async def list_ald(self, params: dict) -> dict:
        return await self.execute(self._list_ald, params)

    async def export_ald(self, params: dict) -> dict:
        return await self.execute(self._export_ald, params)

    # ===================================================================
    # Upsert (ingest from external sources)
    # ===================================================================

    async def upsert_acte(self, data: dict) -> dict:
        return await self.execute(self._upsert_acte, data)

    async def upsert_produit(self, data: dict) -> dict:
        return await self.execute(self._upsert_produit, data)

    async def upsert_prestataire(self, data: dict) -> dict:
        return await self.execute(self._upsert_prestataire, data)

    async def upsert_prescripteur(self, data: dict) -> dict:
        return await self.execute(self._upsert_prescripteur, data)

    async def upsert_disease(self, data: dict) -> dict:
        return await self.execute(self._upsert_disease, data)

    async def upsert_ald(self, data: dict) -> dict:
        return await self.execute(self._upsert_ald, data)

    # ===================================================================
    # TNS Referential (tns/api.py mirrors)
    # ===================================================================

    async def tns_list_actes(self, params: dict) -> dict:
        return await self.execute(self._tns_list_actes, params)

    async def tns_list_produits(self, params: dict) -> dict:
        return await self.execute(self._tns_list_produits, params)

    async def tns_search(self, params: dict) -> dict:
        return await self.execute(self._tns_search, params)

    async def export_tns_actes(self, params: dict) -> dict:
        return await self.execute(self._export_tns_actes, params)

    async def export_tns_produits(self, params: dict) -> dict:
        return await self.execute(self._export_tns_produits, params)

    async def export_tns_sejours(self, params: dict) -> dict:
        return await self.execute(self._export_tns_sejours, params)

    # ===================================================================
    # Synchronous implementations — run inside Flask app context
    # ===================================================================

    @staticmethod
    def _get_acte(params):
        from db_api import _acte_to_dict, _tarif_to_dict
        from models import ActeMedical, Tarif

        code = (params.get("code") or "").strip()
        a = ActeMedical.query.filter_by(
            code=code, publish_status="published"
        ).first()
        if not a:
            return None
        d = _acte_to_dict(a, include_tarifs=False)
        all_tarifs = Tarif.query.filter_by(
            entity_type="acte", entity_code=a.code
        ).order_by(Tarif.date_debut.desc()).all()
        d["prices"] = [_tarif_to_dict(t) for t in all_tarifs]
        return d

    @staticmethod
    def _list_actes(params):
        from db_api import _acte_to_dict, _tarif_to_dict
        from models import ActeMedical, Tarif
        from extensions import db
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        chapitre = (params.get("chapitre") or "").strip()
        statut = (params.get("statut") or "").strip()
        type_prestataire = (params.get("type_prestataire") or "").strip()

        q = ActeMedical.query.filter(ActeMedical.publish_status == "published")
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

        return {
            "items": [acte_dict(a) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_actes(params):
        from db_api import _acte_to_dict
        from models import ActeMedical

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = ActeMedical.query.filter_by(publish_status="published").order_by(ActeMedical.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_acte_to_dict(a, include_tarifs=True) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _actes_chapitres():
        from models import ActeMedical
        from extensions import db

        rows = db.session.query(ActeMedical.chapitre).filter(
            ActeMedical.chapitre.isnot(None), ActeMedical.chapitre != "",
            ActeMedical.publish_status == "published",
        ).distinct().order_by(ActeMedical.chapitre).all()
        return [r[0] for r in rows]

    @staticmethod
    def _actes_statuts():
        from models import ActeMedical
        from extensions import db

        rows = db.session.query(ActeMedical.statut).filter(
            ActeMedical.statut.isnot(None), ActeMedical.statut != "",
            ActeMedical.publish_status == "published",
        ).distinct().order_by(ActeMedical.statut).all()
        return [r[0] for r in rows]

    # ---- Produits ----

    @staticmethod
    def _get_produit(params):
        from db_api import _produit_to_dict, _tarif_to_dict
        from models import ProduitPharmaceutique, Tarif

        code = (params.get("code") or "").strip()
        p = ProduitPharmaceutique.query.filter_by(
            code=code, publish_status="published"
        ).first()
        if not p:
            return None
        d = _produit_to_dict(p, include_tarifs=False)
        all_tarifs = Tarif.query.filter_by(
            entity_type="medicament", entity_code=p.code
        ).order_by(Tarif.date_debut.desc()).all()
        d["prices"] = [_tarif_to_dict(t) for t in all_tarifs]
        return d

    @staticmethod
    def _list_produits(params):
        from db_api import _produit_to_dict
        from models import ProduitPharmaceutique
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        type_medicament = (params.get("type_medicament") or "").strip()
        forme = (params.get("forme") or "").strip()
        statut = (params.get("statut") or "").strip()
        groupe = (params.get("groupe_therapeutique") or "").strip()

        q = ProduitPharmaceutique.query.filter(
            ProduitPharmaceutique.publish_status == "published"
        )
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
        if groupe:
            q = q.filter(ProduitPharmaceutique.groupe_therapeutique == groupe)

        q = q.order_by(ProduitPharmaceutique.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_produit_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_produits(params):
        from db_api import _produit_to_dict
        from models import ProduitPharmaceutique

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = ProduitPharmaceutique.query.filter_by(publish_status="published").order_by(
            ProduitPharmaceutique.code
        )
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_produit_to_dict(p, include_tarifs=True) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _produits_types():
        from models import ProduitPharmaceutique
        from extensions import db
        rows = db.session.query(ProduitPharmaceutique.type_medicament).filter(
            ProduitPharmaceutique.type_medicament.isnot(None),
            ProduitPharmaceutique.type_medicament != "",
            ProduitPharmaceutique.publish_status == "published",
        ).distinct().order_by(ProduitPharmaceutique.type_medicament).all()
        return [r[0] for r in rows]

    @staticmethod
    def _produits_formes():
        from models import ProduitPharmaceutique
        from extensions import db
        rows = db.session.query(ProduitPharmaceutique.forme).filter(
            ProduitPharmaceutique.forme.isnot(None),
            ProduitPharmaceutique.forme != "",
            ProduitPharmaceutique.publish_status == "published",
        ).distinct().order_by(ProduitPharmaceutique.forme).all()
        return [r[0] for r in rows]

    @staticmethod
    def _produits_statuts():
        from models import ProduitPharmaceutique
        from extensions import db
        rows = db.session.query(ProduitPharmaceutique.statut).filter(
            ProduitPharmaceutique.statut.isnot(None),
            ProduitPharmaceutique.statut != "",
            ProduitPharmaceutique.publish_status == "published",
        ).distinct().order_by(ProduitPharmaceutique.statut).all()
        return [r[0] for r in rows]

    @staticmethod
    def _produits_groupes():
        from models import ProduitPharmaceutique
        from extensions import db
        rows = db.session.query(ProduitPharmaceutique.groupe_therapeutique).filter(
            ProduitPharmaceutique.groupe_therapeutique.isnot(None),
            ProduitPharmaceutique.groupe_therapeutique != "",
            ProduitPharmaceutique.publish_status == "published",
        ).distinct().order_by(ProduitPharmaceutique.groupe_therapeutique).all()
        return [r[0] for r in rows]

    # ---- Séjours ----

    @staticmethod
    def _list_sejours(params):
        from db_api import _sejour_to_dict
        from models import SejourHospitalier
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        type_prestataire = (params.get("type_prestataire") or "").strip()
        salle = (params.get("salle") or "").strip()
        duree = (params.get("duree") or "").strip()
        search = (params.get("search") or "").strip()

        q = SejourHospitalier.query.filter(SejourHospitalier.publish_status == "published")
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

        q = q.order_by(
            SejourHospitalier.type_prestataire,
            SejourHospitalier.salle_hospitalisation,
            SejourHospitalier.jour_debut,
        )
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_sejour_to_dict(s) for s in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_sejours(params):
        from db_api import _sejour_to_dict
        from models import SejourHospitalier, TypePrestataire

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = SejourHospitalier.query.filter_by(publish_status="published").order_by(
            SejourHospitalier.type_prestataire,
            SejourHospitalier.salle_hospitalisation,
            SejourHospitalier.jour_debut,
        )
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()

        # Build case-insensitive name → niveau_soins mapping
        tp_name_to_level = {}
        for tp in TypePrestataire.query.all():
            tp_name_to_level[tp.nom.upper().strip()] = tp.niveau_soins

        def _sejour_with_level(s):
            d = _sejour_to_dict(s)
            # Resolve type_prestataire name → niveau_soins
            raw = d.get("level_reference", "")
            d["level_reference"] = tp_name_to_level.get(
                raw.upper().strip() if isinstance(raw, str) else raw, raw
            )
            return d

        return {
            "items": [_sejour_with_level(s) for s in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _sejours_types():
        from models import SejourHospitalier
        from extensions import db
        rows = db.session.query(SejourHospitalier.type_prestataire).filter(
            SejourHospitalier.publish_status == "published",
        ).distinct().order_by(SejourHospitalier.type_prestataire).all()
        return [r[0] for r in rows]

    @staticmethod
    def _sejours_salles():
        from models import SejourHospitalier
        from extensions import db
        rows = db.session.query(SejourHospitalier.salle_hospitalisation).filter(
            SejourHospitalier.publish_status == "published",
        ).distinct().order_by(SejourHospitalier.salle_hospitalisation).all()
        return [r[0] for r in rows]

    @staticmethod
    def _sejours_durees():
        from models import SejourHospitalier
        from extensions import db
        from sqlalchemy import func
        rows = db.session.query(
            SejourHospitalier.libelle_duree_sejour,
            func.min(SejourHospitalier.jour_debut).label("min_debut"),
        ).filter(
            SejourHospitalier.publish_status == "published",
        ).group_by(
            SejourHospitalier.libelle_duree_sejour
        ).order_by("min_debut").all()
        return [r[0] for r in rows]

    # ---- Prestataires ----

    @staticmethod
    def _get_prestataire(params):
        from db_api import _prestataire_to_dict
        from models import Prestataire

        code = (params.get("code") or "").strip()
        p = Prestataire.query.filter_by(
            code=code, publish_status="published"
        ).first()
        return _prestataire_to_dict(p) if p else None

    @staticmethod
    def _list_prestataires(params):
        from db_api import _prestataire_to_dict
        from models import Prestataire
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        region = (params.get("region") or "").strip()
        type_prestataire = (params.get("type_prestataire") or "").strip()
        statut = (params.get("statut") or "").strip()
        secteur = (params.get("secteur") or "").strip()
        district = (params.get("district_sanitaire") or "").strip()
        niveau = (params.get("niveau_soins") or "").strip()
        actif = (params.get("actif") or "").strip()

        q = Prestataire.query.filter(Prestataire.publish_status == "published")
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
        return {
            "items": [_prestataire_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_prestataires(params):
        from db_api import _prestataire_to_dict
        from models import Prestataire

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = Prestataire.query.filter_by(publish_status="published").order_by(Prestataire.nom)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_prestataire_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _prestataires_regions():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.region).filter(
            Prestataire.region.isnot(None), Prestataire.region != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.region).all()
        return [r[0] for r in rows]

    @staticmethod
    def _prestataires_types():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.type_prestataire).filter(
            Prestataire.type_prestataire.isnot(None),
            Prestataire.type_prestataire != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.type_prestataire).all()
        return [r[0] for r in rows]

    @staticmethod
    def _prestataires_statuts():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.statut).filter(
            Prestataire.statut.isnot(None), Prestataire.statut != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.statut).all()
        return [r[0] for r in rows]

    @staticmethod
    def _prestataires_secteurs():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.secteur).filter(
            Prestataire.secteur.isnot(None), Prestataire.secteur != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.secteur).all()
        return [r[0] for r in rows]

    @staticmethod
    def _prestataires_districts():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.district_sanitaire).filter(
            Prestataire.district_sanitaire.isnot(None),
            Prestataire.district_sanitaire != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.district_sanitaire).all()
        return [r[0] for r in rows]

    @staticmethod
    def _prestataires_niveaux():
        from models import Prestataire
        from extensions import db
        rows = db.session.query(Prestataire.niveau_soins).filter(
            Prestataire.niveau_soins.isnot(None),
            Prestataire.niveau_soins != "",
            Prestataire.publish_status == "published",
        ).distinct().order_by(Prestataire.niveau_soins).all()
        return [r[0] for r in rows]

    # ---- Prescripteurs ----

    @staticmethod
    def _get_prescripteur(params):
        from db_api import _prescripteur_to_dict
        from models import Prescripteur

        code = (params.get("code") or "").strip()
        p = Prescripteur.query.filter_by(
            code=code, publish_status="published"
        ).first()
        return _prescripteur_to_dict(p) if p else None

    @staticmethod
    def _list_prescripteurs(params):
        from db_api import _prescripteur_to_dict
        from models import Prescripteur
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        specialite = (params.get("specialite") or "").strip()
        corps = (params.get("corps") or "").strip()
        statut = (params.get("statut") or "").strip()

        q = Prescripteur.query.filter(Prescripteur.publish_status == "published")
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
        items = q.order_by(Prescripteur.nom, Prescripteur.prenom).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        return {
            "items": [_prescripteur_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_prescripteurs(params):
        from db_api import _prescripteur_to_dict
        from models import Prescripteur

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = Prescripteur.query.filter_by(publish_status="published").order_by(
            Prescripteur.nom, Prescripteur.prenom
        )
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_prescripteur_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _prescripteurs_specialites():
        from models import Prescripteur
        from extensions import db
        rows = db.session.query(Prescripteur.specialite).filter(
            Prescripteur.specialite.isnot(None),
            Prescripteur.publish_status == "published",
        ).distinct().order_by(Prescripteur.specialite).all()
        return [r[0] for r in rows if r[0]]

    @staticmethod
    def _prescripteurs_corps():
        from models import Prescripteur
        from extensions import db
        rows = db.session.query(Prescripteur.corps).filter(
            Prescripteur.corps.isnot(None),
            Prescripteur.publish_status == "published",
        ).distinct().order_by(Prescripteur.corps).all()
        return [r[0] for r in rows if r[0]]

    # ---- Types prestataire global ----

    @staticmethod
    def _types_prestataire_global():
        from models import TypePrestataire
        types = TypePrestataire.query.order_by(
            TypePrestataire.niveau_soins, TypePrestataire.nom
        ).all()
        return [{"nom": t.nom, "level": t.niveau_soins} for t in types]

    # ---- Tarifs history ----

    @staticmethod
    def _tarif_history(params):
        from db_api import _tarif_to_dict
        from models import Tarif

        entity_type = (params.get("entity_type") or "").strip()
        entity_code = (params.get("entity_code") or "").strip()
        tarifs = Tarif.query.filter_by(
            entity_type=entity_type, entity_code=entity_code
        ).order_by(Tarif.type_prestataire, Tarif.date_debut.desc()).all()
        return {
            "entity_type": entity_type,
            "entity_code": entity_code,
            "prices": [_tarif_to_dict(t) for t in tarifs],
            "count": len(tarifs),
        }

    # ---- Stats ----

    @staticmethod
    def _stats():
        from models import (
            ActeMedical, ProduitPharmaceutique, Tarif, SejourHospitalier,
            Prestataire, Prescripteur, SearchLog, ConsumerState, Patient,
        )
        from extensions import db
        from sqlalchemy import func

        actes_count = ActeMedical.query.filter_by(publish_status="published").count()
        produits_count = ProduitPharmaceutique.query.filter_by(publish_status="published").count()
        sejours_count = SejourHospitalier.query.filter_by(publish_status="published").count()
        prestataires_count = Prestataire.query.filter_by(publish_status="published").count()
        prescripteurs_count = Prescripteur.query.filter_by(publish_status="published").count()
        patients_count = Patient.query.filter_by(publish_status="published").count()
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

        derniere_acte = db.session.query(func.max(ActeMedical.last_seen_at)).scalar()
        derniere_produit = db.session.query(func.max(ProduitPharmaceutique.last_seen_at)).scalar()
        dates = [d for d in [derniere_acte, derniere_produit] if d]
        derniere_mise_a_jour = max(dates).isoformat() + "Z" if dates else None

        return {
            "actes_count": actes_count,
            "produits_count": produits_count,
            "sejours_count": sejours_count,
            "prestataires_count": prestataires_count,
            "prescripteurs_count": prescripteurs_count,
            "patients_count": patients_count,
            "tarifs_active": tarifs_count,
            "tarifs_total": tarifs_history,
            "searches_count": searches_count,
            "consumer": consumer,
            "derniere_mise_a_jour": derniere_mise_a_jour,
        }

    # ---- Cross-module search ----

    @staticmethod
    def _search(params):
        from db_api import (
            _acte_to_dict, _produit_to_dict,
            _prestataire_to_dict, _prescripteur_to_dict,
            _patient_to_dict,
        )
        from models import ActeMedical, ProduitPharmaceutique, Prestataire, Prescripteur, Patient
        from sqlalchemy import or_

        q = (params.get("q") or "").strip()
        limit = min(50, max(1, int(params.get("limit", 10))))

        actes = ActeMedical.query.filter(
            ActeMedical.publish_status == "published",
            or_(ActeMedical.code.ilike(f"%{q}%"), ActeMedical.libelle.ilike(f"%{q}%")),
        ).limit(limit).all()

        produits = ProduitPharmaceutique.query.filter(
            ProduitPharmaceutique.publish_status == "published",
            or_(
                ProduitPharmaceutique.code.ilike(f"%{q}%"),
                ProduitPharmaceutique.nom_commercial.ilike(f"%{q}%"),
                ProduitPharmaceutique.dci.ilike(f"%{q}%"),
            ),
        ).limit(limit).all()

        prestataires = Prestataire.query.filter(
            Prestataire.publish_status == "published",
            or_(Prestataire.code.ilike(f"%{q}%"), Prestataire.nom.ilike(f"%{q}%")),
        ).limit(limit).all()

        prescripteurs = Prescripteur.query.filter(
            Prescripteur.publish_status == "published",
            or_(
                Prescripteur.code.ilike(f"%{q}%"),
                Prescripteur.nom.ilike(f"%{q}%"),
                Prescripteur.prenom.ilike(f"%{q}%"),
                Prescripteur.specialite.ilike(f"%{q}%"),
            ),
        ).limit(limit).all()

        patients = Patient.query.filter(
            Patient.publish_status == "published",
            or_(
                Patient.amu_number.ilike(f"%{q}%"),
                Patient.first_name.ilike(f"%{q}%"),
                Patient.last_name.ilike(f"%{q}%"),
                Patient.insurance_number.ilike(f"%{q}%"),
            ),
        ).limit(limit).all()

        return {
            "actes": [_acte_to_dict(a) for a in actes],
            "produits": [_produit_to_dict(p) for p in produits],
            "prestataires": [_prestataire_to_dict(p) for p in prestataires],
            "prescripteurs": [_prescripteur_to_dict(p) for p in prescripteurs],
            "patients": [_patient_to_dict(p) for p in patients],
            "actes_count": len(actes),
            "produits_count": len(produits),
            "prestataires_count": len(prestataires),
            "prescripteurs_count": len(prescripteurs),
            "patients_count": len(patients),
        }

    # ---- Simulation séjour ----

    @staticmethod
    def _simulation_sejour(params):
        from models import SejourHospitalier

        type_prestataire = (params.get("type_prestataire") or "").strip()
        salle = (params.get("salle") or "").strip()
        duree = int(params.get("duree_sejour", 1))
        prix_journalier = (params.get("prix_journalier") or "").strip()

        if not type_prestataire or not salle or duree < 1:
            return {"error": "type_prestataire, salle, duree_sejour required"}

        duree = min(duree, 365)
        tranches = SejourHospitalier.query.filter_by(
            type_prestataire=type_prestataire,
            salle_hospitalisation=salle,
        ).filter(
            SejourHospitalier.publish_status == "published",
        ).order_by(SejourHospitalier.jour_debut).all()

        if not tranches:
            return {"message": "Aucun tarif trouvé pour cette combinaison"}

        tranche_ranges = []
        for i, t in enumerate(tranches):
            start = t.jour_debut
            end = t.jour_fin if t.jour_fin else (tranches[i + 1].jour_debut - 1 if i + 1 < len(tranches) else 999)
            tranche_ranges.append({
                "label": t.libelle_duree_sejour,
                "jour_debut": start, "jour_fin": end,
                "tarif_unitaire": float(t.base_remboursement) if t.base_remboursement else 0,
                "taux_prise_en_charge": float(t.taux_prise_en_charge) if t.taux_prise_en_charge else 0,
            })

        prix_j = float(prix_journalier) if prix_journalier else None
        detail_jours, tranche_stats, cumul = [], {}, 0

        for day in range(1, duree + 1):
            current = tranche_ranges[-1]
            for tr in tranche_ranges:
                if tr["jour_debut"] <= day <= tr["jour_fin"]:
                    current = tr
                    break

            tarif = current["tarif_unitaire"]
            tarif_jour = prix_j if prix_j is not None else tarif
            cumul += tarif_jour
            label = current["label"]

            if label not in tranche_stats:
                tranche_stats[label] = {
                    "label": label,
                    "jour_debut": current["jour_debut"], "jour_fin": current["jour_fin"],
                    "tarif_unitaire": tarif,
                    "taux_prise_en_charge": current["taux_prise_en_charge"],
                    "nb_jours_appliques": 0, "sous_total": 0, "sous_total_sejour": 0,
                }
            tranche_stats[label]["nb_jours_appliques"] += 1
            tranche_stats[label]["sous_total"] += tarif
            tranche_stats[label]["sous_total_sejour"] += tarif_jour

            detail_jours.append({
                "jour": day, "tranche": label,
                "tarif_unitaire": tarif, "tarif_jour_total": tarif_jour,
                "cumul": cumul, "taux_prise_en_charge": current["taux_prise_en_charge"],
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

        return {
            "type_prestataire": type_prestataire, "salle": salle,
            "duree_sejour": duree, "tranches": tranches_result,
            "detail_jours": detail_jours,
            "total_sejour": total_sejour, "total_pbr": total_pbr,
            "base_calcul_remboursement": base_calcul,
            "total_remboursable": total_remboursable,
            "part_patient": part_patient,
            "taux_moyen": round(taux_moyen, 2),
            "message": None,
        }

    # ===================================================================
    # TNS implementations
    # ===================================================================

    @staticmethod
    def _tns_list_actes(params):
        from tns.api import _acte_to_dict
        from tns.models import TnsActe, TnsActeTarifPrestataire, TnsCategory, TnsGroupe, TnsActeGroupe
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        category_id = params.get("category_id")
        type_prestataire = params.get("type_prestataire")
        code = (params.get("code") or "").strip()
        actif = (params.get("actif") or "true").lower()

        q = TnsActe.query.filter(TnsActe.publish_status == "published")
        if actif == "true":
            q = q.filter(TnsActe.actif == True)
        q = q.filter(TnsActe.is_section_header == False)

        if search:
            q = q.filter(or_(
                TnsActe.libelle.ilike(f"%{search}%"),
                TnsActe.code.ilike(f"%{search}%"),
            ))
        if code:
            q = q.filter(TnsActe.code.ilike(f"%{code}%"))
        if category_id:
            cat_ids = [int(category_id)]
            children = TnsCategory.query.filter_by(parent_id=int(category_id)).all()
            cat_ids.extend([c.id for c in children])
            q = q.filter(TnsActe.category_id.in_(cat_ids))
        if type_prestataire:
            q = q.filter(TnsActe.tarifs_prestataire.any(
                TnsActeTarifPrestataire.type_prestataire == type_prestataire
            ))

        q = q.order_by(TnsActe.ordre.nullslast(), TnsActe.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_acte_to_dict(a) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _tns_list_produits(params):
        from tns.api import _produit_to_dict
        from tns.models import TnsProduitSante
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        classe = (params.get("classe") or "").strip()
        forme = (params.get("forme") or "").strip()
        type_produit = (params.get("type_produit") or "").strip()
        actif = (params.get("actif") or "true").lower()

        q = TnsProduitSante.query.filter(TnsProduitSante.publish_status == "published")
        if actif == "true":
            q = q.filter(TnsProduitSante.actif == True)
        if search:
            q = q.filter(or_(
                TnsProduitSante.nom_medicament.ilike(f"%{search}%"),
                TnsProduitSante.dci.ilike(f"%{search}%"),
                TnsProduitSante.code_produit.ilike(f"%{search}%"),
            ))
        if classe:
            q = q.filter(TnsProduitSante.classe_pharmacotherapeutique.ilike(f"%{classe}%"))
        if forme:
            q = q.filter(TnsProduitSante.forme.ilike(f"%{forme}%"))
        if type_produit:
            q = q.filter(TnsProduitSante.type_produit == type_produit)

        q = q.order_by(TnsProduitSante.nom_medicament)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_produit_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _tns_search(params):
        from tns.api import _acte_to_dict, _produit_to_dict
        from tns.models import TnsActe, TnsProduitSante
        from sqlalchemy import or_

        q_term = (params.get("q") or "").strip()
        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))

        result = {"actes": [], "produits": [], "total_actes": 0, "total_produits": 0}
        if not q_term:
            return result

        aq = TnsActe.query.filter(
            TnsActe.publish_status == "published",
            TnsActe.actif == True, TnsActe.is_section_header == False,
            or_(TnsActe.libelle.ilike(f"%{q_term}%"), TnsActe.code.ilike(f"%{q_term}%")),
        )
        result["total_actes"] = aq.count()
        actes = aq.order_by(TnsActe.code).offset((page - 1) * page_size).limit(page_size).all()
        result["actes"] = [_acte_to_dict(a) for a in actes]

        pq = TnsProduitSante.query.filter(
            TnsProduitSante.publish_status == "published",
            TnsProduitSante.actif == True,
            or_(
                TnsProduitSante.nom_medicament.ilike(f"%{q_term}%"),
                TnsProduitSante.dci.ilike(f"%{q_term}%"),
                TnsProduitSante.code_produit.ilike(f"%{q_term}%"),
            ),
        )
        result["total_produits"] = pq.count()
        produits = pq.order_by(TnsProduitSante.nom_medicament).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        result["produits"] = [_produit_to_dict(p) for p in produits]

        return result

    # ---- TNS unified serializers (English keys, ref_type="TNS") ----

    @staticmethod
    def _tns_acte_to_unified(a):
        """Transform a TnsActe into the unified acte format (same shape as CNSS)."""
        prices = []
        for t in a.tarifs_prestataire:
            if not t.actif:
                continue
            prices.append({
                "id": t.id,
                "entity_type": "acte",
                "entity_code": a.code or "",
                "level_reference": t.type_prestataire or "",
                "base_price": float(t.base_remboursement) if t.base_remboursement else 0.0,
                "rate": float(t.taux_prise_en_charge) if t.taux_prise_en_charge else 0.0,
                "inam_share": 0.0,
                "insured_share": 0.0,
                "start_date": None,
                "end_date": None,
                "active": True,
                "ref_type": "TNS",
            })

        category_name = ""
        if a.category:
            category_name = a.category.nom or ""

        return {
            "id": a.id,
            "code": a.code or "",
            "label": a.libelle or "",
            "status": "actif" if a.actif else "inactif",
            "group_code": "",
            "category": category_name,
            "group": "",
            "description": a.description or "",
            "first_seen_at": a.created_at.isoformat() if a.created_at else None,
            "last_seen_at": a.updated_at.isoformat() if getattr(a, "updated_at", None) else None,
            "prices": prices,
            "tns_supported": True,
        }

    @staticmethod
    def _tns_produit_to_unified(p):
        """Transform a TnsProduitSante into the unified produit format (same shape as CNSS)."""
        prices = []
        if p.base_remboursement is not None:
            prices.append({
                "id": p.id,
                "entity_type": "medicament",
                "entity_code": p.code_produit or "",
                "level_reference": "",
                "base_price": float(p.base_remboursement) if p.base_remboursement else 0.0,
                "rate": float(p.taux_remboursement) if p.taux_remboursement else 0.0,
                "inam_share": 0.0,
                "insured_share": 0.0,
                "start_date": None,
                "end_date": None,
                "active": p.actif if p.actif is not None else True,
                "ref_type": "TNS",
            })

        return {
            "id": p.id,
            "code": p.code_produit or "",
            "label": p.nom_medicament or "",
            "dci": p.dci or "",
            "form": p.forme or "",
            "drug_type": p.type_produit or "",
            "dosage": p.dosage or "",
            "therapeutic_group": p.classe_pharmacotherapeutique or "",
            "packaging": p.emballage or "",
            "quantity": str(p.quantite or ""),
            "status": "actif" if p.actif else "inactif",
            "extra_info": None,
            "first_seen_at": p.created_at.isoformat() if p.created_at else None,
            "last_seen_at": None,
            "prices": prices,
            "tns_supported": True,
        }

    # ---- TNS bulk export implementations ----

    @staticmethod
    def _export_tns_actes(params):
        from tns.models import TnsActe

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))

        q = TnsActe.query.filter_by(
            publish_status="published", is_section_header=False, actif=True
        ).order_by(TnsActe.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [DataProvider._tns_acte_to_unified(a) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_tns_produits(params):
        from tns.models import TnsProduitSante

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))

        q = TnsProduitSante.query.filter_by(
            publish_status="published", actif=True
        ).order_by(TnsProduitSante.code_produit)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [DataProvider._tns_produit_to_unified(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _tns_hospi_to_sejour_rows(h, tp_name_to_level=None):
        """Transform a TnsActeHospitalisation into flat sejour rows (same shape as CNSS).

        Each hospitalisation row is crossed with the parent acte's
        tarifs_prestataire to produce one row per type_prestataire.
        Pricing comes from the hospitalisation's own historique_tarifs
        (latest entry).

        Args:
            tp_name_to_level: dict mapping type_prestataire name → niveau_soins from types_prestataire table
        """
        rows = []
        if tp_name_to_level is None:
            tp_name_to_level = {}

        # Get latest tarif from the hospitalisation row
        tarif = h.historique_tarifs[0] if h.historique_tarifs else None
        base_price = float(tarif.base_remboursement) if tarif and tarif.base_remboursement else 0.0
        rate = float(tarif.taux_prise_en_charge) if tarif and tarif.taux_prise_en_charge else 0.0

        acte = h.acte
        if not acte:
            return rows

        # Get distinct type_prestataire from parent acte
        types_prestataire = set()
        for t in acte.tarifs_prestataire:
            if t.actif and t.type_prestataire:
                types_prestataire.add(t.type_prestataire)

        if not types_prestataire:
            # Fallback: emit a single row without type_prestataire
            types_prestataire = {""}

        # Extract start_date from latest tarif
        start_date = tarif.date_debut.isoformat() if tarif and tarif.date_debut else None

        for tp in types_prestataire:
            # Resolve name → niveau_soins from types_prestataire table (case-insensitive)
            level_ref = tp_name_to_level.get(tp.upper().strip(), tp) if tp else ""
            rows.append({
                "id": h.id,
                "level": tp or "",
                "level_reference": level_ref,
                "room_type": h.salle_hospitalisation or "",
                "room_name": h.salle_hospitalisation or "",
                "room_min": h.bed_min if h.bed_min is not None else 0,
                "room_max": h.bed_max if h.bed_max is not None else 0,
                "duration_name": h.duree_sejour or "",
                "duration_min": h.jour_debut or 0,
                "duration_max": h.jour_fin if h.jour_fin is not None else -1,
                "base_price": base_price,
                "rate": rate,
                "start_date": start_date,
                "ref_type": "TNS",
                "tns_supported": True,
            })
        return rows

    @staticmethod
    def _export_tns_sejours(params):
        from tns.models import TnsActeHospitalisation, TnsActe
        from models import TypePrestataire

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))

        q = TnsActeHospitalisation.query.filter_by(
            publish_status="published"
        ).join(
            TnsActe, TnsActeHospitalisation.acte_id == TnsActe.id
        ).filter(TnsActe.actif == True).order_by(TnsActeHospitalisation.id)

        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()

        # Build case-insensitive name → niveau_soins mapping
        tp_name_to_level = {}
        for tp in TypePrestataire.query.all():
            tp_name_to_level[tp.nom.upper().strip()] = tp.niveau_soins

        # Flatten: each hospitalisation row may produce multiple sejour rows
        flat_items = []
        for h in items:
            flat_items.extend(DataProvider._tns_hospi_to_sejour_rows(h, tp_name_to_level))

        return {
            "items": flat_items,
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    # ===================================================================
    # Patients implementations
    # ===================================================================

    @staticmethod
    def _get_patient(params):
        from db_api import _patient_to_dict
        from models import Patient

        amu_number = (params.get("code") or params.get("amu_number") or "").strip()
        p = Patient.query.filter_by(
            amu_number=amu_number, publish_status="published"
        ).first()
        return _patient_to_dict(p) if p else None

    @staticmethod
    def _list_patients(params):
        from db_api import _patient_to_dict
        from models import Patient
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        regime = (params.get("regime") or "").strip()
        card_type = (params.get("card_type") or "").strip()
        active_filter = (params.get("active") or "").strip()

        q = Patient.query.filter(Patient.publish_status == "published")
        if search:
            q = q.filter(or_(
                Patient.amu_number.ilike(f"%{search}%"),
                Patient.first_name.ilike(f"%{search}%"),
                Patient.last_name.ilike(f"%{search}%"),
                Patient.insurance_number.ilike(f"%{search}%"),
            ))
        if regime:
            q = q.filter(Patient.regime == regime)
        if card_type:
            q = q.filter(Patient.card_type == card_type)
        if active_filter:
            q = q.filter(Patient.active == (active_filter.lower() == "true"))

        q = q.order_by(Patient.regime, Patient.last_name, Patient.first_name)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_patient_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_patients(params):
        from db_api import _patient_to_dict
        from models import Patient

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = Patient.query.filter_by(publish_status="published").order_by(
            Patient.regime, Patient.last_name, Patient.first_name
        )
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_patient_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _patient_regimes():
        from models import Patient
        from extensions import db
        rows = db.session.query(Patient.regime).filter(
            Patient.regime.isnot(None), Patient.regime != "",
            Patient.publish_status == "published",
        ).distinct().order_by(Patient.regime).all()
        return [r[0] for r in rows]

    @staticmethod
    def _patient_card_types():
        from models import Patient
        from extensions import db
        rows = db.session.query(Patient.card_type).filter(
            Patient.card_type.isnot(None), Patient.card_type != "",
            Patient.publish_status == "published",
        ).distinct().order_by(Patient.card_type).all()
        return [r[0] for r in rows]

    @staticmethod
    def _search_patients(params):
        from db_api import _patient_to_dict
        from models import Patient
        from sqlalchemy import or_

        q_term = (params.get("q") or params.get("search") or "").strip()
        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))

        if not q_term:
            return {"items": [], "total": 0}

        query = Patient.query.filter(
            Patient.publish_status == "published",
            or_(
                Patient.amu_number.ilike(f"%{q_term}%"),
                Patient.first_name.ilike(f"%{q_term}%"),
                Patient.last_name.ilike(f"%{q_term}%"),
                Patient.insurance_number.ilike(f"%{q_term}%"),
            ),
        )
        total = query.count()
        items = query.order_by(Patient.last_name, Patient.first_name).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        return {
            "items": [_patient_to_dict(p) for p in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    # ---- Diseases ----

    @staticmethod
    def _get_disease(params):
        from db_api import _disease_to_dict, _ald_to_dict
        from models import Disease, AldRef

        code = (params.get("code") or "").strip()
        d = Disease.query.filter_by(code=code, publish_status="published").first()
        if not d:
            return None
        data = _disease_to_dict(d)
        alds = AldRef.query.filter_by(disease_code=d.code).all()
        data["alds"] = [_ald_to_dict(a) for a in alds]
        return data

    @staticmethod
    def _list_diseases(params):
        from db_api import _disease_to_dict
        from models import Disease
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        is_longterm = (params.get("is_longterm") or "").strip()
        active_filter = (params.get("active") or "").strip()

        q = Disease.query.filter(Disease.publish_status == "published")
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

        q = q.order_by(Disease.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_disease_to_dict(d) for d in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_diseases(params):
        from db_api import _disease_to_dict
        from models import Disease

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = Disease.query.filter_by(publish_status="published").order_by(Disease.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_disease_to_dict(d) for d in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    # ---- ALD ----

    @staticmethod
    def _get_ald(params):
        from db_api import _ald_to_dict, _disease_to_dict
        from models import AldRef

        code = (params.get("code") or "").strip()
        ald = AldRef.query.filter_by(code=code, publish_status="published").first()
        if not ald:
            return None
        data = _ald_to_dict(ald)
        if ald.disease:
            data["disease"] = _disease_to_dict(ald.disease)
        return data

    @staticmethod
    def _list_ald(params):
        from db_api import _ald_to_dict
        from models import AldRef
        from sqlalchemy import or_

        page = max(1, int(params.get("page", 1)))
        page_size = min(100, max(1, int(params.get("page_size", 20))))
        search = (params.get("search") or "").strip()
        active_filter = (params.get("active") or "").strip()
        disease_code = (params.get("disease_code") or "").strip()

        q = AldRef.query.filter(AldRef.publish_status == "published")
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
        return {
            "items": [_ald_to_dict(a) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    @staticmethod
    def _export_ald(params):
        from db_api import _ald_to_dict
        from models import AldRef

        page = max(1, int(params.get("page", 1)))
        page_size = min(5000, max(1, int(params.get("page_size", 1000))))
        q = AldRef.query.filter_by(publish_status="published").order_by(AldRef.code)
        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return {
            "items": [_ald_to_dict(a) for a in items],
            "total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
        }

    # ---- Upsert (ingest from external sources) ----
    # Merge-only: only non-empty fields overwrite existing values

    @staticmethod
    def _upsert_acte(data):
        from models import ActeMedical
        from extensions import db
        from datetime import datetime

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

        acte = ActeMedical.query.filter_by(code=code).first()
        action = "updated"
        if not acte:
            acte = ActeMedical(code=code)
            db.session.add(acte)
            action = "created"

        acte.libelle = data.get("libelle") or acte.libelle
        acte.statut = data.get("statut") or acte.statut
        acte.article = data.get("article") or acte.article
        acte.chapitre = data.get("chapitre") or acte.chapitre
        acte.titre = data.get("titre") or acte.titre
        acte.publish_status = "published"
        acte.last_seen_at = datetime.utcnow()
        db.session.commit()
        return {"action": action, "code": code}

    @staticmethod
    def _upsert_produit(data):
        from models import ProduitPharmaceutique
        from extensions import db
        from datetime import datetime

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

        prod = ProduitPharmaceutique.query.filter_by(code=code).first()
        action = "updated"
        if not prod:
            prod = ProduitPharmaceutique(code=code)
            db.session.add(prod)
            action = "created"

        prod.nom_commercial = data.get("nom_commercial") or prod.nom_commercial
        prod.dci = data.get("dci") or prod.dci
        prod.forme = data.get("forme") or prod.forme
        prod.type_medicament = data.get("type_medicament") or prod.type_medicament
        prod.dosage = data.get("dosage") or prod.dosage
        prod.groupe_therapeutique = data.get("groupe_therapeutique") or prod.groupe_therapeutique
        prod.type_emballage = data.get("type_emballage") or prod.type_emballage
        prod.quantite = data.get("quantite") or prod.quantite
        prod.statut = data.get("statut") or prod.statut
        prod.publish_status = "published"
        prod.last_seen_at = datetime.utcnow()
        db.session.commit()
        return {"action": action, "code": code}

    @staticmethod
    def _upsert_prestataire(data):
        from models import Prestataire, TypePrestataire
        from extensions import db
        from datetime import datetime
        from sqlalchemy import func

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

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
        action = "updated"
        if not prest:
            prest = Prestataire(code=code, nom=data.get("nom") or code)
            db.session.add(prest)
            action = "created"

        prest.nom = data.get("nom") or prest.nom
        prest.reference = data.get("reference") or prest.reference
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
        prest.telephone = data.get("telephone") or prest.telephone
        prest.email = data.get("email") or prest.email
        prest.adresse = data.get("adresse") or prest.adresse
        prest.numero_employeur = data.get("numero_employeur") or prest.numero_employeur
        prest.banque = data.get("banque") or prest.banque
        prest.numero_compte = data.get("numero_compte") or prest.numero_compte
        prest.agence_code = data.get("agence_code") or prest.agence_code
        prest.agence_nom = data.get("agence_nom") or prest.agence_nom
        prest.publish_status = "published"
        prest.last_seen_at = datetime.utcnow()
        db.session.commit()
        return {"action": action, "code": code}

    @staticmethod
    def _upsert_prescripteur(data):
        from models import Prescripteur
        from extensions import db

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

        presc = Prescripteur.query.filter_by(code=code).first()
        action = "updated"
        if not presc:
            presc = Prescripteur(code=code, nom=data.get("nom") or code)
            db.session.add(presc)
            action = "created"

        presc.nom = data.get("nom") or presc.nom
        presc.prenom = data.get("prenom") or presc.prenom
        presc.specialite = data.get("specialite") or presc.specialite
        presc.corps = data.get("corps") or presc.corps
        presc.telephone = data.get("telephone") or presc.telephone
        presc.telephone2 = data.get("telephone2") or presc.telephone2
        presc.email = data.get("email") or presc.email
        presc.adresse = data.get("adresse") or presc.adresse
        presc.fax = data.get("fax") or presc.fax
        presc.num_carte_identite = data.get("num_carte_identite") or presc.num_carte_identite
        presc.publish_status = "published"
        db.session.commit()
        return {"action": action, "code": code}

    @staticmethod
    def _upsert_disease(data):
        from models import Disease
        from extensions import db
        from datetime import datetime

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

        disease = Disease.query.filter_by(code=code).first()
        action = "updated"
        if not disease:
            disease = Disease(code=code)
            db.session.add(disease)
            action = "created"

        disease.name = data.get("name") or disease.name
        disease.description = data.get("description") or disease.description
        disease.icd_version = data.get("icd_version") or disease.icd_version
        if data.get("icd_year"):
            disease.icd_year = data["icd_year"]
        disease.symptoms = data.get("symptoms") or disease.symptoms
        disease.treatment = data.get("treatment") or disease.treatment
        disease.prevention = data.get("prevention") or disease.prevention
        disease.complications = data.get("complications") or disease.complications
        if "active" in data and data["active"] is not None:
            disease.active = data["active"]
        if "is_longterm" in data and data["is_longterm"] is not None:
            disease.is_longterm = data["is_longterm"]
        disease.publish_status = "published"
        disease.last_seen_at = datetime.utcnow()
        db.session.commit()
        return {"action": action, "code": code}

    @staticmethod
    def _upsert_ald(data):
        from models import AldRef
        from extensions import db
        from datetime import datetime

        code = (data.get("code") or "").strip()
        if not code:
            return {"error": "Missing required field: code"}

        ald = AldRef.query.filter_by(code=code).first()
        action = "updated"
        if not ald:
            ald = AldRef(code=code, name=data.get("name") or code)
            db.session.add(ald)
            action = "created"

        ald.name = data.get("name") or ald.name
        if "active" in data and data["active"] is not None:
            ald.active = data["active"]
        if "is_longterm" in data and data["is_longterm"] is not None:
            ald.is_longterm = data["is_longterm"]
        ald.disease_code = data.get("disease_code") or ald.disease_code
        ald.publish_status = "published"
        ald.last_seen_at = datetime.utcnow()
        db.session.commit()
        return {"action": action, "code": code}
