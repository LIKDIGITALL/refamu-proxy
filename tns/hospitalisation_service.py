from sqlalchemy import or_, func
from typing import Optional, List
from datetime import date
from decimal import Decimal
import logging

from extensions import db
from tns.models import (
    TnsActe, TnsActeTarifPrestataire, TnsActeHospitalisation,
    TnsHistoriqueTarifHospitalisation, TnsCategory, TnsHistoriquePrixActe,
)

logger = logging.getLogger(__name__)


class HospitalisationService:
    """Service de gestion et calcul des tarifs d'hospitalisation"""

    def __init__(self):
        self.db = db.session

    COMMODITE_LABELS = {
        'ac': 'Cabine climatisee',
        'fan': 'Chambre ventilee',
        'common': 'Salle commune',
        'observation': "Salle d'observation",
        'reanimation': 'Reanimation',
        'rea': 'Reanimation polyvalente',
    }
    COMMODITE_ORDER = ('ac', 'fan', 'common', 'observation', 'reanimation', 'rea')

    def get_options(self) -> dict:
        """Retourne les options disponibles pour la simulation"""
        # Types de prestataires distincts (via acte_tarifs_prestataire)
        types_prestataires = self.db.query(TnsActeTarifPrestataire.type_prestataire).join(
            TnsActe, TnsActe.id == TnsActeTarifPrestataire.acte_id
        ).join(
            TnsActeHospitalisation, TnsActe.id == TnsActeHospitalisation.acte_id
        ).filter(
            TnsActeTarifPrestataire.type_prestataire.isnot(None),
            TnsActe.actif == True
        ).distinct().all()

        # Commodites distinctes avec leurs options de lits
        commodite_rows = self.db.query(
            TnsActeHospitalisation.type_commodite,
            TnsActeHospitalisation.bed_min,
            TnsActeHospitalisation.bed_max
        ).join(
            TnsActe, TnsActe.id == TnsActeHospitalisation.acte_id
        ).filter(
            TnsActeHospitalisation.type_commodite.isnot(None),
            TnsActe.actif == True
        ).distinct().all()

        # Group bed options by commodite
        commodite_map = {}
        for row in commodite_rows:
            code = row[0]
            if code not in commodite_map:
                commodite_map[code] = set()
            if row[1] is not None and row[2] is not None:
                commodite_map[code].add((row[1], row[2]))

        ordered_codes = list(self.COMMODITE_ORDER)
        ordered_codes.extend(
            sorted(code for code in commodite_map if code not in self.COMMODITE_LABELS)
        )

        commodites = []
        for code in ordered_codes:
            bed_options_set = commodite_map.get(code, set())
            label = self.COMMODITE_LABELS.get(code, code)
            bed_options = []
            for bed_min, bed_max in sorted(bed_options_set):
                if bed_min == bed_max:
                    bed_label = f"{bed_min} lit{'s' if bed_min > 1 else ''}"
                else:
                    bed_label = f"{bed_min} a {bed_max} lits"
                bed_options.append({
                    'bed_min': bed_min,
                    'bed_max': bed_max,
                    'label': bed_label
                })
            commodites.append({
                'code': code,
                'label': label,
                'bed_options': bed_options,
            })

        return {
            'types_prestataires': [t[0] for t in types_prestataires if t[0]],
            'commodites': commodites,
        }

    def get_tarif_at_date(
        self,
        acte_hospitalisation_id: int,
        target_date: date
    ) -> Optional[dict]:
        """Recupere le tarif d'un acte d'hospitalisation a une date donnee"""
        historique = self.db.query(TnsHistoriqueTarifHospitalisation).filter(
            TnsHistoriqueTarifHospitalisation.acte_hospitalisation_id == acte_hospitalisation_id,
            TnsHistoriqueTarifHospitalisation.date_debut <= target_date,
            or_(
                TnsHistoriqueTarifHospitalisation.date_fin.is_(None),
                TnsHistoriqueTarifHospitalisation.date_fin >= target_date
            )
        ).order_by(TnsHistoriqueTarifHospitalisation.date_debut.desc()).first()

        if historique:
            return {
                'base_remboursement': historique.base_remboursement,
                'taux_prise_en_charge': historique.taux_prise_en_charge
            }

        # Fallback: utiliser le tarif du prestataire lie a l'acte parent
        acte_hosp = self.db.query(TnsActeHospitalisation).filter(
            TnsActeHospitalisation.id == acte_hospitalisation_id
        ).first()

        if acte_hosp and acte_hosp.acte:
            # Get the first tarif_prestataire for this acte
            tarif_prest = self.db.query(TnsActeTarifPrestataire).filter(
                TnsActeTarifPrestataire.acte_id == acte_hosp.acte_id
            ).first()
            if tarif_prest:
                return {
                    'base_remboursement': tarif_prest.base_remboursement,
                    'taux_prise_en_charge': tarif_prest.taux_prise_en_charge
                }

        return None

    def trouver_tranche(
        self,
        actes_hosp: List[TnsActeHospitalisation],
        jour: int
    ) -> Optional[TnsActeHospitalisation]:
        """
        Trouve la tranche applicable pour un jour donne.
        Les actes sont tries par jour_debut ASC.
        """
        tranche_applicable = None

        for acte in actes_hosp:
            jour_debut = acte.jour_debut or 1
            jour_fin = acte.jour_fin  # None = illimite

            if jour_debut <= jour:
                if jour_fin is None or jour <= jour_fin:
                    tranche_applicable = acte
                    break
                elif jour > jour_fin:
                    tranche_applicable = acte

        return tranche_applicable

    def calculer_cout(
        self,
        type_prestataire: str,
        type_commodite: str,
        nombre_lits: int = 1,
        duree_sejour: int = 1,
        date_cible: Optional[date] = None,
        prix_journalier_prestataire: Optional[Decimal] = None
    ) -> dict:
        """
        Calcule le cout total d'une hospitalisation.
        Filtre par type_prestataire, type_commodite et nombre_lits.
        """
        if date_cible is None:
            date_cible = date.today()

        # Recuperer les actes d'hospitalisation correspondants
        # Filter by type_prestataire via join on acte_tarifs_prestataire
        # Filter by type_commodite and nombre_lits within bed_min..bed_max range
        actes_hosp = self.db.query(TnsActeHospitalisation).join(
            TnsActe, TnsActe.id == TnsActeHospitalisation.acte_id
        ).join(
            TnsActeTarifPrestataire, TnsActeTarifPrestataire.acte_id == TnsActe.id
        ).filter(
            TnsActeTarifPrestataire.type_prestataire == type_prestataire,
            TnsActeHospitalisation.type_commodite == type_commodite,
            TnsActe.actif == True
        )

        # Filter by nombre_lits within bed range
        actes_hosp = actes_hosp.filter(
            or_(
                # bed_min/bed_max are both set: nombre_lits must be in range
                (TnsActeHospitalisation.bed_min <= nombre_lits) & (TnsActeHospitalisation.bed_max >= nombre_lits),
                # bed_min/bed_max are null (observation, reanimation): any nombre_lits
                TnsActeHospitalisation.bed_min.is_(None)
            )
        ).order_by(TnsActeHospitalisation.jour_debut.asc()).all()

        if not actes_hosp:
            commodite_label = self.COMMODITE_LABELS.get(type_commodite, type_commodite)
            return {
                'type_prestataire': type_prestataire,
                'type_commodite': type_commodite,
                'nombre_lits': nombre_lits,
                'duree_sejour': duree_sejour,
                'date_calcul': date_cible.isoformat(),
                'tranches': [],
                'detail_jours': [],
                'total_sejour': 0,
                'total_pbr': 0,
                'base_calcul_remboursement': 0,
                'total_remboursable': 0,
                'part_patient': 0,
                'reste_a_charge': 0,
                'taux_moyen': None,
                'actes_utilises': [],
                'message': f"Aucun tarif trouve pour {type_prestataire} - {commodite_label} ({nombre_lits} lit(s))"
            }

        # Calculer jour par jour
        detail_jours = []
        tranches_map = {}
        cumul = Decimal(0)
        cumul_sejour = Decimal(0)  # Cumul du cout reel (prix prestataire si fourni)
        total_taux_pondere = Decimal(0)
        actes_utilises_ids = set()

        for jour in range(1, duree_sejour + 1):
            tranche = self.trouver_tranche(actes_hosp, jour)

            if tranche:
                actes_utilises_ids.add(tranche.id)

                tarif = self.get_tarif_at_date(tranche.id, date_cible)

                tarif_unitaire = Decimal(tarif['base_remboursement'] or 0) if tarif else Decimal(0)
                taux = Decimal(tarif['taux_prise_en_charge'] or 0) if tarif else Decimal(0)

                tarif_jour_pbr = tarif_unitaire
                cumul += tarif_jour_pbr

                # Cout reel du jour: prix prestataire si fourni, sinon PBR
                if prix_journalier_prestataire is not None:
                    tarif_jour_sejour = prix_journalier_prestataire
                else:
                    tarif_jour_sejour = tarif_jour_pbr
                cumul_sejour += tarif_jour_sejour

                total_taux_pondere += taux

                jour_fin_label = tranche.jour_fin if tranche.jour_fin else "+"
                tranche_label = f"J{tranche.jour_debut or 1}-J{jour_fin_label}"

                detail_jours.append({
                    'jour': jour,
                    'tranche': tranche_label,
                    'tarif_unitaire': float(tarif_unitaire),
                    'tarif_jour_total': float(tarif_jour_pbr),
                    'cumul': float(cumul),
                    'taux_prise_en_charge': float(taux),
                })

                if tranche.id not in tranches_map:
                    tranches_map[tranche.id] = {
                        'label': tranche_label,
                        'jour_debut': tranche.jour_debut or 1,
                        'jour_fin': tranche.jour_fin,
                        'tarif_unitaire': tarif_unitaire,
                        'taux_prise_en_charge': taux,
                        'nb_jours': 0,
                        'sous_total': Decimal(0),
                        'sous_total_sejour': Decimal(0)
                    }
                tranches_map[tranche.id]['nb_jours'] += 1
                tranches_map[tranche.id]['sous_total'] += tarif_jour_pbr
                tranches_map[tranche.id]['sous_total_sejour'] += tarif_jour_sejour

        tranches = []
        for t in tranches_map.values():
            sous_total_sejour_val = float(t['sous_total_sejour']) if t['sous_total_sejour'] != t['sous_total'] else None
            tranches.append({
                'label': t['label'],
                'jour_debut': t['jour_debut'],
                'jour_fin': t['jour_fin'],
                'tarif_unitaire': float(t['tarif_unitaire']),
                'taux_prise_en_charge': float(t['taux_prise_en_charge']),
                'nb_jours_appliques': t['nb_jours'],
                'sous_total': float(t['sous_total']),
                'sous_total_sejour': sous_total_sejour_val,
            })

        total_pbr = cumul
        total_sejour = cumul_sejour
        taux_moyen = total_taux_pondere / duree_sejour if duree_sejour > 0 else Decimal(0)

        # Calcul du remboursement par tranche:
        # Pour chaque tranche, base_calcul = min(prix_prestataire_jour, PBR_jour) x nb_jours
        # total_remboursable = somme des (base_calcul_tranche x taux_tranche / 100)
        total_remboursable = Decimal(0)
        base_calcul_remboursement = Decimal(0)
        for t in tranches_map.values():
            pbr_jour = t['tarif_unitaire']
            if prix_journalier_prestataire is not None:
                prix_jour = prix_journalier_prestataire
            else:
                prix_jour = pbr_jour
            base_jour = min(prix_jour, pbr_jour)
            base_tranche = base_jour * t['nb_jours']
            base_calcul_remboursement += base_tranche
            taux_tranche = t['taux_prise_en_charge'] or Decimal(0)
            total_remboursable += base_tranche * taux_tranche / 100

        part_patient = total_sejour - total_remboursable
        reste_a_charge = part_patient

        actes_utilises = []
        for acte_hosp in actes_hosp:
            if acte_hosp.id in actes_utilises_ids:
                tarif = self.get_tarif_at_date(acte_hosp.id, date_cible)
                actes_utilises.append({
                    'id': acte_hosp.id,
                    'acte_id': acte_hosp.acte_id,
                    'salle_hospitalisation': acte_hosp.salle_hospitalisation,
                    'type_commodite': acte_hosp.type_commodite,
                    'bed_min': acte_hosp.bed_min,
                    'bed_max': acte_hosp.bed_max,
                    'jour_debut': acte_hosp.jour_debut,
                    'jour_fin': acte_hosp.jour_fin,
                    'base_remboursement': float(Decimal(tarif['base_remboursement'] or 0)) if tarif else None,
                    'taux_prise_en_charge': float(Decimal(tarif['taux_prise_en_charge'] or 0)) if tarif else None,
                })

        return {
            'type_prestataire': type_prestataire,
            'type_commodite': type_commodite,
            'nombre_lits': nombre_lits,
            'duree_sejour': duree_sejour,
            'date_calcul': date_cible.isoformat(),
            'tranches': tranches,
            'detail_jours': detail_jours,
            'total_sejour': float(total_sejour),
            'total_pbr': float(total_pbr),
            'base_calcul_remboursement': float(base_calcul_remboursement),
            'total_remboursable': float(total_remboursable),
            'part_patient': float(part_patient),
            'reste_a_charge': float(reste_a_charge),
            'taux_moyen': float(taux_moyen) if taux_moyen is not None else None,
            'actes_utilises': actes_utilises,
            'message': None
        }

    def get_liste_tarifs(
        self,
        type_prestataire: Optional[str] = None,
        type_commodite: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> dict:
        """Retourne la liste paginee des tarifs d'hospitalisation"""
        query = self.db.query(TnsActeHospitalisation).join(
            TnsActe, TnsActe.id == TnsActeHospitalisation.acte_id
        ).filter(TnsActe.actif == True)

        if type_prestataire:
            query = query.join(
                TnsActeTarifPrestataire, TnsActeTarifPrestataire.acte_id == TnsActe.id
            ).filter(TnsActeTarifPrestataire.type_prestataire == type_prestataire)

        if type_commodite:
            query = query.filter(TnsActeHospitalisation.type_commodite == type_commodite)

        total = query.count()

        offset = (page - 1) * page_size
        actes_hosp = query.order_by(
            TnsActeHospitalisation.type_commodite,
            TnsActeHospitalisation.bed_min,
            TnsActeHospitalisation.jour_debut
        ).offset(offset).limit(page_size).all()

        items = []
        for ah in actes_hosp:
            # Get tarif prestataire for this acte
            tarif_prest = self.db.query(TnsActeTarifPrestataire).filter(
                TnsActeTarifPrestataire.acte_id == ah.acte_id
            )
            if type_prestataire:
                tarif_prest = tarif_prest.filter(TnsActeTarifPrestataire.type_prestataire == type_prestataire)
            tarif_prest = tarif_prest.first()

            items.append({
                'id': ah.id,
                'acte_id': ah.acte_id,
                'type_prestataire': tarif_prest.type_prestataire if tarif_prest else None,
                'salle_hospitalisation': ah.salle_hospitalisation,
                'type_commodite': ah.type_commodite,
                'bed_min': ah.bed_min,
                'bed_max': ah.bed_max,
                'duree_sejour': ah.duree_sejour,
                'jour_debut': ah.jour_debut,
                'jour_fin': ah.jour_fin,
                'base_remboursement': float(tarif_prest.base_remboursement) if tarif_prest and tarif_prest.base_remboursement else None,
                'taux_prise_en_charge': float(tarif_prest.taux_prise_en_charge) if tarif_prest and tarif_prest.taux_prise_en_charge else None,
                'libelle': ah.acte.libelle if ah.acte else None,
            })

        pages = (total + page_size - 1) // page_size

        return {
            'items': items,
            'total': total,
            'page': page,
            'page_size': page_size,
            'pages': pages,
        }

    # ==================== SIMULATION ACTES MEDICAUX ====================

    def get_actes_options(self) -> dict:
        """Retourne les options disponibles pour la simulation d'actes"""
        # Types de prestataires distincts (via acte_tarifs_prestataire)
        types_prestataires = self.db.query(TnsActeTarifPrestataire.type_prestataire).filter(
            TnsActeTarifPrestataire.type_prestataire.isnot(None)
        ).distinct().all()

        # Categories avec leurs types
        categories = self.db.query(TnsCategory).filter(
            TnsCategory.parent_id.is_(None)
        ).all()

        return {
            'types_prestataires': [t[0] for t in types_prestataires if t[0]],
            'categories': [
                {'id': c.id, 'nom': c.nom, 'type': c.type}
                for c in categories
            ],
        }

    def get_prix_acte_at_date(
        self,
        acte_id: int,
        target_date: date,
        type_prestataire: Optional[str] = None
    ) -> Optional[dict]:
        """Recupere le prix d'un acte a une date donnee via tarif_prestataire"""
        # Find tarif_prestataire for this acte
        tp_query = self.db.query(TnsActeTarifPrestataire).filter(
            TnsActeTarifPrestataire.acte_id == acte_id
        )
        if type_prestataire:
            tp_query = tp_query.filter(TnsActeTarifPrestataire.type_prestataire == type_prestataire)
        tarif_prest = tp_query.first()

        if tarif_prest:
            # Check historique first
            historique = self.db.query(TnsHistoriquePrixActe).filter(
                TnsHistoriquePrixActe.tarif_prestataire_id == tarif_prest.id,
                TnsHistoriquePrixActe.date_debut <= target_date,
                or_(
                    TnsHistoriquePrixActe.date_fin.is_(None),
                    TnsHistoriquePrixActe.date_fin >= target_date
                )
            ).order_by(TnsHistoriquePrixActe.date_debut.desc()).first()

            if historique:
                return {
                    'base_remboursement': historique.base_remboursement,
                    'taux_prise_en_charge': historique.taux_prise_en_charge
                }

            # Fallback: use current values on tarif_prestataire
            return {
                'base_remboursement': tarif_prest.base_remboursement,
                'taux_prise_en_charge': tarif_prest.taux_prise_en_charge
            }

        return None

    def simuler_acte(self, request: dict) -> dict:
        """
        Simule le cout et le remboursement d'un acte medical.

        Regle de remboursement:
        - Si Prix Prestataire >= PBR -> Remboursement = taux% du PBR
        - Si Prix Prestataire < PBR -> Remboursement = taux% du Prix Prestataire

        request keys: acte_id, quantite, prix_prestataire, type_prestataire, date_calcul
        """
        date_cible = request.get('date_calcul') or date.today()

        acte = self.db.query(TnsActe).filter(
            TnsActe.id == request['acte_id'],
            TnsActe.actif == True
        ).first()

        if not acte:
            return {
                'acte_id': request['acte_id'],
                'code': None,
                'libelle': "Acte non trouve",
                'type_prestataire': None,
                'quantite': request.get('quantite', 1),
                'prix_unitaire_prestataire': 0,
                'prix_total_prestataire': 0,
                'pbr_unitaire': 0,
                'pbr_total': 0,
                'base_calcul_unitaire': 0,
                'base_calcul_total': 0,
                'taux_prise_en_charge': 0,
                'montant_rembourse': 0,
                'part_patient': 0,
                'date_calcul': date_cible.isoformat(),
                'message': "Acte non trouve ou inactif"
            }

        quantite = request.get('quantite', 1)

        # Get type_prestataire from request or use first available
        type_prest = request.get('type_prestataire')
        tarif = self.get_prix_acte_at_date(acte.id, date_cible, type_prestataire=type_prest)

        pbr_unitaire = Decimal(tarif['base_remboursement'] or 0) if tarif else Decimal(0)
        taux = Decimal(tarif['taux_prise_en_charge'] or 0) if tarif else Decimal(0)

        prix_prestataire = request.get('prix_prestataire')
        prix_unitaire_prestataire = Decimal(str(prix_prestataire)) if prix_prestataire is not None else pbr_unitaire

        prix_total_prestataire = prix_unitaire_prestataire * quantite
        pbr_total = pbr_unitaire * quantite

        base_calcul_unitaire = min(prix_unitaire_prestataire, pbr_unitaire)
        base_calcul_total = base_calcul_unitaire * quantite

        montant_rembourse = base_calcul_total * taux / 100

        part_patient = prix_total_prestataire - montant_rembourse

        # Get type_prestataire label for the response
        tp_label_query = self.db.query(TnsActeTarifPrestataire).filter(
            TnsActeTarifPrestataire.acte_id == acte.id
        )
        if type_prest:
            tp_label_query = tp_label_query.filter(TnsActeTarifPrestataire.type_prestataire == type_prest)
        tarif_prest = tp_label_query.first()

        return {
            'acte_id': acte.id,
            'code': acte.code,
            'libelle': acte.libelle,
            'type_prestataire': tarif_prest.type_prestataire if tarif_prest else None,
            'quantite': quantite,
            'prix_unitaire_prestataire': float(prix_unitaire_prestataire),
            'prix_total_prestataire': float(prix_total_prestataire),
            'pbr_unitaire': float(pbr_unitaire),
            'pbr_total': float(pbr_total),
            'base_calcul_unitaire': float(base_calcul_unitaire),
            'base_calcul_total': float(base_calcul_total),
            'taux_prise_en_charge': float(taux),
            'montant_rembourse': float(montant_rembourse),
            'part_patient': float(part_patient),
            'date_calcul': date_cible.isoformat(),
            'message': None
        }

    def simuler_multi_actes(self, request: dict) -> dict:
        """
        Simule le cout et remboursement de plusieurs actes.

        request keys: actes (list of acte request dicts), date_calcul
        """
        date_cible = request.get('date_calcul') or date.today()

        actes_results = []
        total_prestataire = Decimal(0)
        total_pbr = Decimal(0)
        total_rembourse = Decimal(0)
        total_part_patient = Decimal(0)
        total_taux_pondere = Decimal(0)

        for acte_req in request['actes']:
            if acte_req.get('date_calcul') is None:
                acte_req['date_calcul'] = date_cible

            result = self.simuler_acte(acte_req)
            actes_results.append(result)

            total_prestataire += Decimal(str(result['prix_total_prestataire']))
            total_pbr += Decimal(str(result['pbr_total']))
            total_rembourse += Decimal(str(result['montant_rembourse']))
            total_part_patient += Decimal(str(result['part_patient']))
            total_taux_pondere += Decimal(str(result['taux_prise_en_charge'])) * result['quantite']

        nb_total = sum(r['quantite'] for r in actes_results)
        taux_moyen = total_taux_pondere / nb_total if nb_total > 0 else Decimal(0)

        return {
            'actes': actes_results,
            'date_calcul': date_cible.isoformat(),
            'total_prestataire': float(total_prestataire),
            'total_pbr': float(total_pbr),
            'total_rembourse': float(total_rembourse),
            'total_part_patient': float(total_part_patient),
            'taux_moyen': float(taux_moyen),
        }
