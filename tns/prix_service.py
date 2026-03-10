from sqlalchemy import or_
from typing import Optional, List
from datetime import date, timedelta
from decimal import Decimal
import logging

from extensions import db
from tns.models import (
    TnsActe, TnsProduitSante, TnsActeTarifPrestataire, TnsActeHospitalisation,
    TnsHistoriquePrixActe, TnsHistoriquePrixProduit, TnsHistoriqueTarifHospitalisation,
)

logger = logging.getLogger(__name__)


class PrixService:
    """Service de gestion des prix avec historisation"""

    def __init__(self):
        self.db = db.session

    # ==================== ACTES ====================

    def get_prix_acte_at_date(self, tarif_prestataire_id: int, target_date: date) -> Optional[dict]:
        """Recupere le prix d'un acte (via tarif_prestataire) a une date donnee"""
        historique = self.db.query(TnsHistoriquePrixActe).filter(
            TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prestataire_id,
            TnsHistoriquePrixActe.date_debut <= target_date,
            or_(
                TnsHistoriquePrixActe.date_fin.is_(None),
                TnsHistoriquePrixActe.date_fin >= target_date
            )
        ).order_by(TnsHistoriquePrixActe.date_debut.desc()).first()

        response = {
            'entity_id': tarif_prestataire_id,
            'entity_type': 'acte',
            'date_recherche': target_date.isoformat() if target_date else None,
            'prix_trouve': historique is not None,
            'base_remboursement': None,
            'taux': None,
            'prix_public': None,
            'date_debut': None,
            'date_fin': None,
        }

        if historique:
            response['base_remboursement'] = float(historique.base_remboursement) if historique.base_remboursement else None
            response['taux'] = float(historique.taux_prise_en_charge) if historique.taux_prise_en_charge else None
            response['date_debut'] = historique.date_debut.isoformat() if historique.date_debut else None
            response['date_fin'] = historique.date_fin.isoformat() if historique.date_fin else None

        return response

    def get_historique_prix_acte(self, tarif_prestataire_id: int) -> List[dict]:
        """Recupere l'historique complet des prix d'un tarif prestataire"""
        historiques = self.db.query(TnsHistoriquePrixActe).filter(
            TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prestataire_id
        ).order_by(TnsHistoriquePrixActe.date_debut.desc()).all()

        return [
            {
                'id': h.id,
                'tarif_prestataire_id': h.tarif_prestataire_id,
                'base_remboursement': float(h.base_remboursement) if h.base_remboursement else None,
                'taux_prise_en_charge': float(h.taux_prise_en_charge) if h.taux_prise_en_charge else None,
                'date_debut': h.date_debut.isoformat() if h.date_debut else None,
                'date_fin': h.date_fin.isoformat() if h.date_fin else None,
                'motif_changement': h.motif_changement,
                'created_at': h.created_at.isoformat() if h.created_at else None,
                'created_by': h.created_by,
            }
            for h in historiques
        ]

    def add_prix_acte(
        self,
        tarif_prestataire_id: int,
        data: dict,
        created_by: str = "user"
    ) -> dict:
        """
        Ajoute un nouveau prix pour un tarif prestataire.
        Cloture automatiquement le prix precedent.
        Met a jour le prix courant sur le tarif prestataire.

        data keys: base_remboursement, taux_prise_en_charge, date_debut, motif_changement
        """
        tarif_prest = self.db.query(TnsActeTarifPrestataire).filter(
            TnsActeTarifPrestataire.id == tarif_prestataire_id
        ).first()
        if not tarif_prest:
            raise ValueError(f"Tarif prestataire {tarif_prestataire_id} non trouve")

        # Cloturer le prix actuel (celui sans date_fin)
        # Use FOR UPDATE to prevent race condition with concurrent price updates
        prix_actuel = self.db.query(TnsHistoriquePrixActe).filter(
            TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prestataire_id,
            TnsHistoriquePrixActe.date_fin.is_(None)
        ).with_for_update().first()

        if prix_actuel:
            prix_actuel.date_fin = data['date_debut'] - timedelta(days=1)
            logger.info(f"Prix tarif_prestataire {tarif_prestataire_id} cloture au {prix_actuel.date_fin}")

        # Creer le nouveau prix
        nouveau_prix = TnsHistoriquePrixActe(
            tarif_prestataire_id=tarif_prestataire_id,
            base_remboursement=data['base_remboursement'],
            taux_prise_en_charge=data['taux_prise_en_charge'],
            date_debut=data['date_debut'],
            date_fin=None,
            motif_changement=data.get('motif_changement'),
            created_by=created_by
        )
        self.db.add(nouveau_prix)

        # Mettre a jour le prix courant sur le tarif prestataire
        tarif_prest.base_remboursement = data['base_remboursement']
        tarif_prest.taux_prise_en_charge = data['taux_prise_en_charge']

        self.db.commit()
        self.db.refresh(nouveau_prix)

        logger.info(
            f"Nouveau prix tarif_prestataire {tarif_prestataire_id}: "
            f"{data['base_remboursement']} a partir du {data['date_debut']}"
        )

        return {
            'id': nouveau_prix.id,
            'tarif_prestataire_id': nouveau_prix.tarif_prestataire_id,
            'base_remboursement': float(nouveau_prix.base_remboursement) if nouveau_prix.base_remboursement else None,
            'taux_prise_en_charge': float(nouveau_prix.taux_prise_en_charge) if nouveau_prix.taux_prise_en_charge else None,
            'date_debut': nouveau_prix.date_debut.isoformat() if nouveau_prix.date_debut else None,
            'date_fin': nouveau_prix.date_fin.isoformat() if nouveau_prix.date_fin else None,
            'motif_changement': nouveau_prix.motif_changement,
            'created_at': nouveau_prix.created_at.isoformat() if nouveau_prix.created_at else None,
            'created_by': nouveau_prix.created_by,
        }

    # ==================== PRODUITS ====================

    def get_prix_produit_at_date(self, produit_id: int, target_date: date) -> Optional[dict]:
        """Recupere le prix d'un produit a une date donnee"""
        historique = self.db.query(TnsHistoriquePrixProduit).filter(
            TnsHistoriquePrixProduit.produit_id == produit_id,
            TnsHistoriquePrixProduit.date_debut <= target_date,
            or_(
                TnsHistoriquePrixProduit.date_fin.is_(None),
                TnsHistoriquePrixProduit.date_fin >= target_date
            )
        ).order_by(TnsHistoriquePrixProduit.date_debut.desc()).first()

        response = {
            'entity_id': produit_id,
            'entity_type': 'produit',
            'date_recherche': target_date.isoformat() if target_date else None,
            'prix_trouve': historique is not None,
            'base_remboursement': None,
            'taux': None,
            'prix_public': None,
            'date_debut': None,
            'date_fin': None,
        }

        if historique:
            response['prix_public'] = float(historique.prix_public) if historique.prix_public else None
            response['base_remboursement'] = float(historique.base_remboursement) if historique.base_remboursement else None
            response['taux'] = float(historique.taux_remboursement) if historique.taux_remboursement else None
            response['date_debut'] = historique.date_debut.isoformat() if historique.date_debut else None
            response['date_fin'] = historique.date_fin.isoformat() if historique.date_fin else None

        return response

    def get_historique_prix_produit(self, produit_id: int) -> List[dict]:
        """Recupere l'historique complet des prix d'un produit"""
        historiques = self.db.query(TnsHistoriquePrixProduit).filter(
            TnsHistoriquePrixProduit.produit_id == produit_id
        ).order_by(TnsHistoriquePrixProduit.date_debut.desc()).all()

        return [
            {
                'id': h.id,
                'produit_id': h.produit_id,
                'prix_public': float(h.prix_public) if h.prix_public else None,
                'base_remboursement': float(h.base_remboursement) if h.base_remboursement else None,
                'taux_remboursement': float(h.taux_remboursement) if h.taux_remboursement else None,
                'date_debut': h.date_debut.isoformat() if h.date_debut else None,
                'date_fin': h.date_fin.isoformat() if h.date_fin else None,
                'motif_changement': h.motif_changement,
                'created_at': h.created_at.isoformat() if h.created_at else None,
                'created_by': h.created_by,
            }
            for h in historiques
        ]

    def add_prix_produit(
        self,
        produit_id: int,
        data: dict,
        created_by: str = "user"
    ) -> dict:
        """
        Ajoute un nouveau prix pour un produit.
        Cloture automatiquement le prix precedent.
        Met a jour le prix courant sur le produit.

        data keys: prix_public, base_remboursement, taux_remboursement, date_debut, motif_changement
        """
        produit = self.db.query(TnsProduitSante).filter(TnsProduitSante.id == produit_id).first()
        if not produit:
            raise ValueError(f"Produit {produit_id} non trouve")

        # Cloturer le prix actuel
        prix_actuel = self.db.query(TnsHistoriquePrixProduit).filter(
            TnsHistoriquePrixProduit.produit_id == produit_id,
            TnsHistoriquePrixProduit.date_fin.is_(None)
        ).first()

        if prix_actuel:
            prix_actuel.date_fin = data['date_debut'] - timedelta(days=1)
            logger.info(f"Prix produit {produit_id} cloture au {prix_actuel.date_fin}")

        # Creer le nouveau prix
        nouveau_prix = TnsHistoriquePrixProduit(
            produit_id=produit_id,
            prix_public=data['prix_public'],
            base_remboursement=data['base_remboursement'],
            taux_remboursement=data['taux_remboursement'],
            date_debut=data['date_debut'],
            date_fin=None,
            motif_changement=data.get('motif_changement'),
            created_by=created_by
        )
        self.db.add(nouveau_prix)

        # Mettre a jour le prix courant sur le produit
        produit.prix_public = data['prix_public']
        produit.base_remboursement = data['base_remboursement']
        produit.taux_remboursement = data['taux_remboursement']

        self.db.commit()
        self.db.refresh(nouveau_prix)

        logger.info(f"Nouveau prix produit {produit_id}: {data['base_remboursement']} a partir du {data['date_debut']}")

        return {
            'id': nouveau_prix.id,
            'produit_id': nouveau_prix.produit_id,
            'prix_public': float(nouveau_prix.prix_public) if nouveau_prix.prix_public else None,
            'base_remboursement': float(nouveau_prix.base_remboursement) if nouveau_prix.base_remboursement else None,
            'taux_remboursement': float(nouveau_prix.taux_remboursement) if nouveau_prix.taux_remboursement else None,
            'date_debut': nouveau_prix.date_debut.isoformat() if nouveau_prix.date_debut else None,
            'date_fin': nouveau_prix.date_fin.isoformat() if nouveau_prix.date_fin else None,
            'motif_changement': nouveau_prix.motif_changement,
            'created_at': nouveau_prix.created_at.isoformat() if nouveau_prix.created_at else None,
            'created_by': nouveau_prix.created_by,
        }

    # ==================== TARIFS HOSPITALISATION ====================

    def get_tarif_hospitalisation_at_date(
        self,
        acte_hospitalisation_id: int,
        target_date: date
    ) -> Optional[dict]:
        """Recupere le tarif d'hospitalisation a une date donnee"""
        historique = self.db.query(TnsHistoriqueTarifHospitalisation).filter(
            TnsHistoriqueTarifHospitalisation.acte_hospitalisation_id == acte_hospitalisation_id,
            TnsHistoriqueTarifHospitalisation.date_debut <= target_date,
            or_(
                TnsHistoriqueTarifHospitalisation.date_fin.is_(None),
                TnsHistoriqueTarifHospitalisation.date_fin >= target_date
            )
        ).order_by(TnsHistoriqueTarifHospitalisation.date_debut.desc()).first()

        response = {
            'entity_id': acte_hospitalisation_id,
            'entity_type': 'hospitalisation',
            'date_recherche': target_date.isoformat() if target_date else None,
            'prix_trouve': historique is not None,
            'base_remboursement': None,
            'taux': None,
            'prix_public': None,
            'date_debut': None,
            'date_fin': None,
        }

        if historique:
            response['base_remboursement'] = float(historique.base_remboursement) if historique.base_remboursement else None
            response['taux'] = float(historique.taux_prise_en_charge) if historique.taux_prise_en_charge else None
            response['date_debut'] = historique.date_debut.isoformat() if historique.date_debut else None
            response['date_fin'] = historique.date_fin.isoformat() if historique.date_fin else None

        return response

    # ==================== UTILITAIRES ====================

    def get_evolution_prix_acte(self, tarif_prestataire_id: int) -> List[dict]:
        """Retourne l'evolution des prix d'un tarif prestataire pour affichage graphique"""
        historiques = self.db.query(TnsHistoriquePrixActe).filter(
            TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prestataire_id
        ).order_by(TnsHistoriquePrixActe.date_debut.asc()).all()

        return [
            {
                'date': h.date_debut.isoformat(),
                'base_remboursement': float(h.base_remboursement) if h.base_remboursement else 0,
                'taux': float(h.taux_prise_en_charge) if h.taux_prise_en_charge else 0
            }
            for h in historiques
        ]

    def get_evolution_prix_produit(self, produit_id: int) -> List[dict]:
        """Retourne l'evolution des prix d'un produit pour affichage graphique"""
        historiques = self.db.query(TnsHistoriquePrixProduit).filter(
            TnsHistoriquePrixProduit.produit_id == produit_id
        ).order_by(TnsHistoriquePrixProduit.date_debut.asc()).all()

        return [
            {
                'date': h.date_debut.isoformat(),
                'prix_public': float(h.prix_public) if h.prix_public else 0,
                'base_remboursement': float(h.base_remboursement) if h.base_remboursement else 0,
                'taux': float(h.taux_remboursement) if h.taux_remboursement else 0
            }
            for h in historiques
        ]
