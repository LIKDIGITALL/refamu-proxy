from sqlalchemy import or_, func, case
from typing import List, Dict, Any, Optional
from datetime import date
from decimal import Decimal

from extensions import db
from tns.models import (
    TnsActe, TnsActeTarifPrestataire, TnsProduitSante, TnsCategory,
    TnsHistoriquePrixActe, TnsHistoriquePrixProduit,
)


class SearchService:
    """Service de recherche avancee"""

    def __init__(self):
        self.db = db.session

    def search(self, query: dict) -> dict:
        """
        Recherche globale dans les actes et produits.

        query keys: q, type ('all'|'actes'|'produits'), category_id, type_prestataire,
                    prix_min, prix_max, date_prix, page, page_size,
                    classe_pharmacotherapeutique
        """
        result = {
            'actes': [],
            'total_actes': 0,
            'produits': [],
            'total_produits': 0,
        }

        search_term = (query.get('q') or '').strip()
        if not search_term:
            return result

        search_type = query.get('type', 'all')
        page = query.get('page', 1)
        page_size = query.get('page_size', 20)

        if search_type in ('all', 'actes'):
            actes_result = self.search_actes(
                search_term=search_term,
                category_id=query.get('category_id'),
                type_prestataire=query.get('type_prestataire'),
                prix_min=query.get('prix_min'),
                prix_max=query.get('prix_max'),
                date_prix=query.get('date_prix'),
                page=page,
                page_size=page_size
            )
            result['actes'] = actes_result['items']
            result['total_actes'] = actes_result['total']

        if search_type in ('all', 'produits'):
            produits_result = self.search_produits(
                search_term=search_term,
                classe=query.get('classe_pharmacotherapeutique'),
                prix_min=query.get('prix_min'),
                prix_max=query.get('prix_max'),
                date_prix=query.get('date_prix'),
                page=page,
                page_size=page_size
            )
            result['produits'] = produits_result['items']
            result['total_produits'] = produits_result['total']

        return result

    def search_actes(
        self,
        search_term: str,
        category_id: Optional[int] = None,
        type_prestataire: Optional[str] = None,
        exclude_hospitalisation: bool = False,
        prix_min: Optional[Decimal] = None,
        prix_max: Optional[Decimal] = None,
        date_prix: Optional[date] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """Recherche dans les actes avec filtres"""

        # Construction de la requete avec recherche full-text et trigramme
        query = self.db.query(
            TnsActe,
            TnsCategory.nom.label('category_nom'),
            func.similarity(TnsActe.libelle, search_term).label('score')
        ).outerjoin(TnsCategory, TnsActe.category_id == TnsCategory.id)

        # Toujours exclure les section headers de la recherche
        query = query.filter(TnsActe.is_section_header == False)

        # Exclure les actes d'hospitalisation si demande
        if exclude_hospitalisation:
            hospi_cat_ids = [c[0] for c in self.db.query(TnsCategory.id).filter(TnsCategory.type == 'HOSPITALISATION').all()]
            if hospi_cat_ids:
                query = query.filter(~TnsActe.category_id.in_(hospi_cat_ids))

        # Filtre de recherche texte (full-text + trigramme)
        query = query.filter(
            or_(
                TnsActe.libelle.ilike(f'%{search_term}%'),
                TnsActe.code.ilike(f'%{search_term}%'),
                func.similarity(TnsActe.libelle, search_term) > 0.1
            )
        )

        # Filtres additionnels
        if category_id:
            query = query.filter(TnsActe.category_id == category_id)

        if type_prestataire:
            query = query.filter(
                TnsActe.tarifs_prestataire.any(TnsActeTarifPrestataire.type_prestataire == type_prestataire)
            )

        # Filtres de prix via tarifs_prestataire
        if prix_min is not None or prix_max is not None:
            if date_prix:
                subquery = self.db.query(
                    TnsHistoriquePrixActe.tarif_prestataire_id,
                    TnsHistoriquePrixActe.base_remboursement,
                    TnsHistoriquePrixActe.taux_prise_en_charge
                ).filter(
                    TnsHistoriquePrixActe.date_debut <= date_prix,
                    or_(
                        TnsHistoriquePrixActe.date_fin.is_(None),
                        TnsHistoriquePrixActe.date_fin >= date_prix
                    )
                ).subquery()

                query = query.join(
                    TnsActeTarifPrestataire, TnsActe.id == TnsActeTarifPrestataire.acte_id
                ).outerjoin(
                    subquery, TnsActeTarifPrestataire.id == subquery.c.tarif_prestataire_id
                )

                if prix_min is not None:
                    query = query.filter(subquery.c.base_remboursement >= prix_min)
                if prix_max is not None:
                    query = query.filter(subquery.c.base_remboursement <= prix_max)
            else:
                query = query.join(
                    TnsActeTarifPrestataire, TnsActe.id == TnsActeTarifPrestataire.acte_id
                )
                if prix_min is not None:
                    query = query.filter(TnsActeTarifPrestataire.base_remboursement >= prix_min)
                if prix_max is not None:
                    query = query.filter(TnsActeTarifPrestataire.base_remboursement <= prix_max)

        # Actifs uniquement
        query = query.filter(TnsActe.actif == True)

        # Compter le total
        total = query.count()

        # Pagination et tri: exact code match first, then code partial, then similarity
        offset = (page - 1) * page_size
        code_exact = case(
            (func.upper(TnsActe.code) == search_term.upper(), 2),
            (TnsActe.code.ilike(f'%{search_term}%'), 1),
            else_=0
        )
        results = query.order_by(
            code_exact.desc(),
            func.similarity(TnsActe.libelle, search_term).desc()
        ).offset(offset).limit(page_size).all()

        # Formater les resultats - eager load tarifs
        acte_ids = [acte.id for acte, _, _ in results]
        tarifs_map = {}
        if acte_ids:
            tarifs = self.db.query(TnsActeTarifPrestataire).filter(
                TnsActeTarifPrestataire.acte_id.in_(acte_ids)
            ).all()
            for t in tarifs:
                tarifs_map.setdefault(t.acte_id, []).append({
                    'id': t.id,
                    'type_prestataire': t.type_prestataire,
                    'base_remboursement': float(t.base_remboursement) if t.base_remboursement else None,
                    'taux_prise_en_charge': float(t.taux_prise_en_charge) if t.taux_prise_en_charge else None,
                    'statut_remboursement': t.statut_remboursement,
                })

        items = []
        for acte, category_nom, score in results:
            items.append({
                'id': acte.id,
                'code': acte.code,
                'libelle': acte.libelle,
                'category_nom': category_nom,
                'tarifs_prestataire': tarifs_map.get(acte.id, []),
                'score': float(score) if score else 0.0,
            })

        return {
            'items': items,
            'total': total,
            'page': page,
            'page_size': page_size
        }

    def search_produits(
        self,
        search_term: str,
        classe: Optional[str] = None,
        prix_min: Optional[Decimal] = None,
        prix_max: Optional[Decimal] = None,
        date_prix: Optional[date] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """Recherche dans les produits de sante"""

        # Construction de la requete
        query = self.db.query(
            TnsProduitSante,
            func.greatest(
                func.similarity(TnsProduitSante.nom_medicament, search_term),
                func.coalesce(func.similarity(TnsProduitSante.dci, search_term), 0)
            ).label('score')
        )

        # Filtre de recherche texte
        query = query.filter(
            or_(
                TnsProduitSante.nom_medicament.ilike(f'%{search_term}%'),
                TnsProduitSante.dci.ilike(f'%{search_term}%'),
                TnsProduitSante.code_produit.ilike(f'%{search_term}%'),
                func.similarity(TnsProduitSante.nom_medicament, search_term) > 0.1,
                func.similarity(TnsProduitSante.dci, search_term) > 0.1
            )
        )

        # Filtres additionnels
        if classe:
            query = query.filter(TnsProduitSante.classe_pharmacotherapeutique.ilike(f'%{classe}%'))

        # Filtres de prix
        if date_prix:
            subquery = self.db.query(
                TnsHistoriquePrixProduit.produit_id,
                TnsHistoriquePrixProduit.prix_public,
                TnsHistoriquePrixProduit.base_remboursement
            ).filter(
                TnsHistoriquePrixProduit.date_debut <= date_prix,
                or_(
                    TnsHistoriquePrixProduit.date_fin.is_(None),
                    TnsHistoriquePrixProduit.date_fin >= date_prix
                )
            ).subquery()

            query = query.outerjoin(subquery, TnsProduitSante.id == subquery.c.produit_id)

            if prix_min is not None:
                query = query.filter(subquery.c.base_remboursement >= prix_min)
            if prix_max is not None:
                query = query.filter(subquery.c.base_remboursement <= prix_max)
        else:
            if prix_min is not None:
                query = query.filter(TnsProduitSante.base_remboursement >= prix_min)
            if prix_max is not None:
                query = query.filter(TnsProduitSante.base_remboursement <= prix_max)

        # Actifs uniquement
        query = query.filter(TnsProduitSante.actif == True)

        # Compter le total
        total = query.count()

        # Pagination et tri: exact code match first, then similarity
        offset = (page - 1) * page_size
        code_exact = case(
            (func.upper(TnsProduitSante.code_produit) == search_term.upper(), 2),
            (TnsProduitSante.code_produit.ilike(f'%{search_term}%'), 1),
            else_=0
        )
        results = query.order_by(
            code_exact.desc(),
            func.greatest(
                func.similarity(TnsProduitSante.nom_medicament, search_term),
                func.coalesce(func.similarity(TnsProduitSante.dci, search_term), 0)
            ).desc()
        ).offset(offset).limit(page_size).all()

        # Formater les resultats
        items = []
        for produit, score in results:
            items.append({
                'id': produit.id,
                'code_produit': produit.code_produit,
                'nom_medicament': produit.nom_medicament,
                'dci': produit.dci,
                'classe_pharmacotherapeutique': produit.classe_pharmacotherapeutique,
                'forme': produit.forme,
                'prix_public': float(produit.prix_public) if produit.prix_public else None,
                'base_remboursement': float(produit.base_remboursement) if produit.base_remboursement else None,
                'score': float(score) if score else 0.0,
            })

        return {
            'items': items,
            'total': total,
            'page': page,
            'page_size': page_size
        }

    def get_suggestions(self, term: str, limit: int = 10) -> List[str]:
        """Retourne des suggestions de recherche basees sur le terme"""
        suggestions = set()

        # Suggestions depuis les codes d'actes
        acte_codes = self.db.query(TnsActe.code).filter(
            TnsActe.code.ilike(f'%{term}%'),
            TnsActe.code.isnot(None),
            TnsActe.actif == True
        ).limit(limit).all()
        suggestions.update(c[0] for c in acte_codes if c[0])

        # Suggestions depuis les libelles d'actes
        actes = self.db.query(TnsActe.libelle).filter(
            TnsActe.libelle.ilike(f'%{term}%'),
            TnsActe.actif == True
        ).limit(limit).all()
        suggestions.update(a[0] for a in actes)

        # Suggestions depuis les codes produits
        produit_codes = self.db.query(TnsProduitSante.code_produit).filter(
            TnsProduitSante.code_produit.ilike(f'%{term}%'),
            TnsProduitSante.code_produit.isnot(None),
            TnsProduitSante.actif == True
        ).limit(limit).all()
        suggestions.update(c[0] for c in produit_codes if c[0])

        # Suggestions depuis les noms de produits
        produits = self.db.query(TnsProduitSante.nom_medicament).filter(
            TnsProduitSante.nom_medicament.ilike(f'%{term}%'),
            TnsProduitSante.actif == True
        ).limit(limit).all()
        suggestions.update(p[0] for p in produits)

        # DCI des produits
        dcis = self.db.query(TnsProduitSante.dci).filter(
            TnsProduitSante.dci.ilike(f'%{term}%'),
            TnsProduitSante.dci.isnot(None),
            TnsProduitSante.actif == True
        ).limit(limit).all()
        suggestions.update(d[0] for d in dcis if d[0])

        return sorted(list(suggestions))[:limit]
