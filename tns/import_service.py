from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from typing import Dict, Any, List, Optional
from datetime import date
from decimal import Decimal
import logging

from extensions import db
from tns.models import (
    TnsCategory,
    TnsActe,
    TnsActeTarifPrestataire,
    TnsActeHospitalisation,
    TnsProduitSante,
    TnsHistoriquePrixActe,
    TnsHistoriquePrixProduit,
    TnsHistoriqueTarifHospitalisation,
    TnsGroupe,
    TnsActeGroupe,
)
from tns.excel_parser import ExcelParser

logger = logging.getLogger(__name__)


class ImportService:
    """Service d'import des données dans la base PostgreSQL"""

    def __init__(self):
        self.db = db.session
        self.parser = ExcelParser()
        self.categories_cache: Dict[str, TnsCategory] = {}
        self.actes_cache: Dict[str, TnsActe] = {}  # Cache par code pour déduplication
        self.groupes_cache: Dict[str, TnsGroupe] = {}
        self.groupe_ordre_counter: Dict[int, int] = {}  # groupe_id -> next acte order

    def get_or_create_category(
        self,
        code: str,
        nom: str,
        type_category: str,
        description: Optional[str] = None,
        parent_code: Optional[str] = None
    ) -> TnsCategory:
        """Récupère ou crée une catégorie"""
        cache_key = f"{type_category}:{code}"

        if cache_key in self.categories_cache:
            return self.categories_cache[cache_key]

        category = self.db.query(TnsCategory).filter(
            TnsCategory.code == code,
            TnsCategory.type == type_category
        ).first()

        if not category:
            parent_id = None
            if parent_code:
                parent_key = f"{type_category}:{parent_code}"
                if parent_key in self.categories_cache:
                    parent_id = self.categories_cache[parent_key].id

            category = TnsCategory(
                code=code,
                nom=nom,
                type=type_category,
                description=description,
                parent_id=parent_id
            )
            self.db.add(category)
            self.db.flush()

        self.categories_cache[cache_key] = category
        return category

    def get_or_create_groupe(
        self,
        nom: str,
        source_type: str,
        level: int = 0,
        parent_groupe: Optional[TnsGroupe] = None,
        description: Optional[str] = None,
        ordre: Optional[int] = None
    ) -> TnsGroupe:
        """Récupère ou crée un groupe"""
        parent_id = parent_groupe.id if parent_groupe else None
        cache_key = f"{source_type}:{parent_id}:{nom}"

        if cache_key in self.groupes_cache:
            return self.groupes_cache[cache_key]

        groupe = self.db.query(TnsGroupe).filter(
            TnsGroupe.nom == nom,
            TnsGroupe.source_type == source_type,
            TnsGroupe.parent_id == parent_id
        ).first()

        if not groupe:
            groupe = TnsGroupe(
                nom=nom,
                source_type=source_type,
                level=level,
                parent_id=parent_id,
                description=description,
                ordre=ordre
            )
            self.db.add(groupe)
            self.db.flush()

        self.groupes_cache[cache_key] = groupe
        return groupe

    def assign_acte_to_groupe(self, acte_id: int, groupe_id: int):
        """Assigne un acte à un groupe avec ordre auto-incrémenté"""
        existing = self.db.query(TnsActeGroupe).filter(
            TnsActeGroupe.acte_id == acte_id,
            TnsActeGroupe.groupe_id == groupe_id
        ).first()
        if existing:
            return

        if groupe_id not in self.groupe_ordre_counter:
            self.groupe_ordre_counter[groupe_id] = 0
        self.groupe_ordre_counter[groupe_id] += 1

        ag = TnsActeGroupe(
            acte_id=acte_id,
            groupe_id=groupe_id,
            ordre=self.groupe_ordre_counter[groupe_id]
        )
        self.db.add(ag)

    def get_or_create_acte(
        self,
        code: Optional[str],
        libelle: str,
        category_id: Optional[int] = None,
        is_hospitalisation: bool = False,
        source_file: Optional[str] = None,
        **extra
    ) -> TnsActe:
        """
        Trouve un acte existant par code et le met à jour, ou en crée un nouveau.
        Pour hospitalisation ou actes sans code: toujours créer (pas de dédup).
        Pour les autres: upsert par code.
        """
        # S'assurer que le code est une chaîne
        if code is not None:
            code = str(code)

        if not is_hospitalisation and code:
            # Vérifier le cache mémoire
            existing = self.actes_cache.get(code)

            # Vérifier en DB si pas en cache
            if not existing:
                existing = self.db.query(TnsActe).filter(TnsActe.code == code).first()

            if existing:
                # Mettre à jour les champs de l'acte existant
                existing.libelle = libelle
                if category_id is not None:
                    existing.category_id = category_id
                if extra.get('description') is not None:
                    existing.description = extra['description']
                if extra.get('unite') is not None:
                    existing.unite = extra['unite']
                if extra.get('conditions') is not None:
                    existing.conditions = extra['conditions']
                if extra.get('ordre') is not None:
                    existing.ordre = extra['ordre']
                if source_file is not None:
                    existing.source_file = source_file
                self.db.flush()
                self.actes_cache[code] = existing
                return existing

        # Créer un nouvel acte
        acte = TnsActe(
            code=code,
            libelle=libelle,
            description=extra.get('description'),
            category_id=category_id,
            unite=extra.get('unite'),
            conditions=extra.get('conditions'),
            is_section_header=extra.get('is_section_header', False),
            ordre=extra.get('ordre'),
            source_file=source_file
        )
        self.db.add(acte)
        self.db.flush()

        if code:
            self.actes_cache[code] = acte

        return acte

    def add_tarif_prestataire(
        self,
        acte_id: int,
        type_prestataire: str,
        base_remboursement: Optional[float] = None,
        taux_prise_en_charge: Optional[float] = None,
        statut_remboursement: Optional[str] = None,
        source_file: Optional[str] = None
    ) -> TnsActeTarifPrestataire:
        """
        Ajoute ou met à jour un tarif prestataire pour un acte.
        UPSERT par (acte_id, type_prestataire).
        Crée aussi l'historique de prix initial si base_remboursement n'est pas None.
        """
        existing = self.db.query(TnsActeTarifPrestataire).filter(
            TnsActeTarifPrestataire.acte_id == acte_id,
            TnsActeTarifPrestataire.type_prestataire == type_prestataire
        ).first()

        if existing:
            existing.base_remboursement = base_remboursement
            existing.taux_prise_en_charge = taux_prise_en_charge
            existing.statut_remboursement = statut_remboursement
            self.db.flush()
            tarif = existing
        else:
            tarif = TnsActeTarifPrestataire(
                acte_id=acte_id,
                type_prestataire=type_prestataire,
                base_remboursement=base_remboursement,
                taux_prise_en_charge=taux_prise_en_charge,
                statut_remboursement=statut_remboursement,
                source_file=source_file
            )
            self.db.add(tarif)
            self.db.flush()

        # Créer l'historique de prix initial si on a un prix réel
        # Ne pas créer de doublon si un historique existe déjà pour ce tarif
        if base_remboursement is not None:
            existing_hist = self.db.query(TnsHistoriquePrixActe).filter(
                TnsHistoriquePrixActe.tarif_prestataire_id == tarif.id
            ).first()
            if not existing_hist:
                historique = TnsHistoriquePrixActe(
                    tarif_prestataire_id=tarif.id,
                    base_remboursement=base_remboursement,
                    taux_prise_en_charge=taux_prise_en_charge,
                    date_debut=date.today(),
                    motif_changement="Import initial",
                    created_by="system"
                )
                self.db.add(historique)

        return tarif

    def import_hospitalisation(self, file_path: str) -> Dict[str, Any]:
        """
        Import les actes d'hospitalisation (upsert: met à jour si existant).

        Gère deux types distincts:
        1. SEJOUR_HOSPITALIER: tarifs par salle/durée/prestataire -> groupe "SEJOUR HOSPITALIER"
           Ces actes ont des détails hospitalisation (salle, type_commodite, bed_min/max, durée)
        2. REA_POLYVALENTE: actes médicaux avec code -> groupe "HOSPI EN REANIMATION POLYVALENTE ..."
           Ces actes sont importés comme des actes médicaux classiques avec code et tarif prestataire
        """
        logger.info(f"Début import hospitalisation: {file_path}")

        try:
            data = self.parser.parse_hospitalisation(file_path)
            created = 0
            updated = 0
            errors = []

            # Cache pour éviter de traiter la même clé deux fois dans le même import
            hosp_cache: Dict[str, TnsActe] = {}

            # Créer la catégorie principale
            main_category = self.get_or_create_category(
                code="HOSPITALISATION",
                nom="Actes d'hospitalisation",
                type_category="HOSPITALISATION",
                description="Tarifs des séjours hospitaliers et réanimation"
            )

            # Track groupes created for each groupe_name
            # Séjour hospitalier gets source_type="HOSPITALISATION" (hidden from groupes view)
            # Réa polyvalente gets source_type="REA_POLYVALENTE" (visible in groupes view)
            groupe_by_name: Dict[str, TnsGroupe] = {}

            for item in data:
                sp = self.db.begin_nested()
                try:
                    item_type = item.get('type', 'SEJOUR_HOSPITALIER')
                    groupe_name = item.get('groupe_name', 'SEJOUR HOSPITALIER')

                    # Create/get the groupe for this item type
                    if groupe_name not in groupe_by_name:
                        if item_type == 'REA_POLYVALENTE':
                            # Réa polyvalente: standalone top-level groupe, visible in groupes sidebar
                            groupe_by_name[groupe_name] = self.get_or_create_groupe(
                                nom=groupe_name,
                                source_type="REA_POLYVALENTE",
                                level=0,
                            )
                        else:
                            # Séjour hospitalier: grouped under HOSPITALISATION (not shown in groupes view)
                            hosp_root_groupe = groupe_by_name.get('__HOSP_ROOT__')
                            if not hosp_root_groupe:
                                hosp_root_groupe = self.get_or_create_groupe(
                                    nom="HOSPITALISATION", source_type="HOSPITALISATION", level=0
                                )
                                groupe_by_name['__HOSP_ROOT__'] = hosp_root_groupe
                            groupe_by_name[groupe_name] = self.get_or_create_groupe(
                                nom=groupe_name,
                                source_type="HOSPITALISATION",
                                level=1,
                                parent_groupe=hosp_root_groupe,
                            )

                    if item_type == 'REA_POLYVALENTE':
                        # ---- Réanimation Polyvalente: acte médical avec code ----
                        is_update, acte = self._import_rea_polyvalente_item(
                            item, main_category, file_path
                        )
                    else:
                        # ---- Séjour Hospitalier: tarif par salle/durée/prestataire ----
                        is_update, acte = self._import_sejour_hospitalier_item(
                            item, main_category, hosp_cache, file_path
                        )

                    if acte is None:
                        sp.commit()
                        continue

                    # Assign acte to its groupe
                    self.assign_acte_to_groupe(acte.id, groupe_by_name[groupe_name].id)

                    # Also create sub-groupe per type_prestataire for séjour hospitalier
                    if item_type == 'SEJOUR_HOSPITALIER' and item.get('type_prestataire'):
                        sub_groupe_name = f"SEJOUR HOSPITALIER {item['type_prestataire']}"
                        if sub_groupe_name not in groupe_by_name:
                            groupe_by_name[sub_groupe_name] = self.get_or_create_groupe(
                                nom=sub_groupe_name,
                                source_type="HOSPITALISATION",
                                level=2,
                                parent_groupe=groupe_by_name[groupe_name]
                            )
                        self.assign_acte_to_groupe(acte.id, groupe_by_name[sub_groupe_name].id)

                    sp.commit()
                    if is_update:
                        updated += 1
                    else:
                        created += 1
                        logger.info(
                            f"Nouvel acte hospi créé: id={acte.id}, type={item_type}, "
                            f"libelle='{item['libelle']}', code='{item.get('code', '')}', "
                            f"type_prestataire='{item.get('type_prestataire', '')}'"
                        )

                except Exception as e:
                    sp.rollback()
                    errors.append(f"Ligne {created + updated + 1}: {str(e)}")
                    logger.error(f"Erreur import ligne hospi: {e}")

            self.db.commit()
            logger.info(f"Import hospitalisation terminé: {created} créés, {updated} mis à jour")

            return {
                "success": True,
                "imported": created,
                "updated": updated,
                "total": len(data),
                "errors": errors
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur import hospitalisation: {e}")
            return {
                "success": False,
                "error": str(e),
                "imported": 0
            }

    def _import_sejour_hospitalier_item(
        self,
        item: Dict[str, Any],
        main_category: TnsCategory,
        hosp_cache: Dict[str, TnsActe],
        file_path: str
    ) -> tuple:
        """Import un item de type séjour hospitalier. Returns (is_update, acte)."""
        # Clé de déduplication intra-fichier
        dedup_key = f"{item['libelle']}|{item.get('salle_hospitalisation', '')}|{item.get('type_prestataire', '')}"

        if dedup_key in hosp_cache:
            return (True, None)

        # Créer sous-catégorie par type de prestataire
        category_id = main_category.id
        if item.get('type_prestataire'):
            sub_cat = self.get_or_create_category(
                code=f"HOSP_{item['type_prestataire'].replace(' ', '_').upper()}",
                nom=f"Hospitalisation {item['type_prestataire']}",
                type_category="HOSPITALISATION",
                parent_code="HOSPITALISATION"
            )
            category_id = sub_cat.id

        # Vérifier en DB si déjà importé
        existing_acte = None
        if item.get('type_prestataire'):
            existing_acte = self.db.query(TnsActe).join(
                TnsActeTarifPrestataire, TnsActeTarifPrestataire.acte_id == TnsActe.id
            ).filter(
                TnsActe.libelle == item['libelle'],
                TnsActe.source_file == file_path,
                TnsActeTarifPrestataire.type_prestataire == item['type_prestataire']
            ).first()
        else:
            existing_acte = self.db.query(TnsActe).filter(
                TnsActe.libelle == item['libelle'],
                TnsActe.source_file == file_path
            ).first()
        is_update = existing_acte is not None

        if existing_acte:
            acte = existing_acte
            acte.category_id = category_id
            self.db.flush()
        else:
            acte = self.get_or_create_acte(
                code=item.get('code'),
                libelle=item['libelle'],
                category_id=category_id,
                is_hospitalisation=True,
                source_file=file_path
            )

        # Ajouter/mettre à jour le tarif prestataire
        if item.get('type_prestataire'):
            self.add_tarif_prestataire(
                acte_id=acte.id,
                type_prestataire=item['type_prestataire'],
                base_remboursement=item.get('base_remboursement'),
                taux_prise_en_charge=item.get('taux_prise_en_charge'),
                source_file=file_path
            )

        # Créer ou mettre à jour les détails hospitalisation
        if item.get('salle_hospitalisation') or item.get('jour_debut'):
            existing_detail = self.db.query(TnsActeHospitalisation).filter(
                TnsActeHospitalisation.acte_id == acte.id
            ).first()
            if existing_detail:
                existing_detail.salle_hospitalisation = item.get('salle_hospitalisation')
                existing_detail.type_commodite = item.get('type_commodite')
                existing_detail.bed_min = item.get('bed_min')
                existing_detail.bed_max = item.get('bed_max')
                existing_detail.duree_sejour = item.get('duree_sejour')
                existing_detail.jour_debut = item.get('jour_debut')
                existing_detail.jour_fin = item.get('jour_fin')
                self.db.flush()
            else:
                hosp_detail = TnsActeHospitalisation(
                    acte_id=acte.id,
                    salle_hospitalisation=item.get('salle_hospitalisation'),
                    type_commodite=item.get('type_commodite'),
                    bed_min=item.get('bed_min'),
                    bed_max=item.get('bed_max'),
                    duree_sejour=item.get('duree_sejour'),
                    jour_debut=item.get('jour_debut'),
                    jour_fin=item.get('jour_fin')
                )
                self.db.add(hosp_detail)
                self.db.flush()

                # Créer l'historique de tarif hospitalisation initial
                if item.get('base_remboursement') is not None:
                    hist = TnsHistoriqueTarifHospitalisation(
                        acte_hospitalisation_id=hosp_detail.id,
                        base_remboursement=item['base_remboursement'],
                        taux_prise_en_charge=item.get('taux_prise_en_charge'),
                        date_debut=date.today(),
                        motif_changement="Import initial",
                        created_by="system"
                    )
                    self.db.add(hist)

        hosp_cache[dedup_key] = acte
        return (is_update, acte)

    def _import_rea_polyvalente_item(
        self,
        item: Dict[str, Any],
        main_category: TnsCategory,
        file_path: str
    ) -> tuple:
        """Import un item de type réanimation polyvalente (acte médical avec code). Returns (is_update, acte)."""
        # Catégorie spécifique pour la réa polyvalente
        rea_cat = self.get_or_create_category(
            code="HOSP_REA_POLYVALENTE",
            nom="Hospitalisation Réanimation Polyvalente",
            type_category="HOSPITALISATION",
            parent_code="HOSPITALISATION"
        )
        category_id = rea_cat.id

        code = item.get('code')

        # Chercher un acte existant par code (dédup standard par code)
        existing_acte = None
        if code:
            existing_acte = self.db.query(TnsActe).filter(
                TnsActe.code == str(code),
                TnsActe.source_file == file_path
            ).first()
        is_update = existing_acte is not None

        if existing_acte:
            acte = existing_acte
            acte.libelle = item['libelle']
            acte.category_id = category_id
            self.db.flush()
        else:
            # Créer comme acte médical (is_hospitalisation=True pour forcer création même si code P160 existe ailleurs)
            acte = self.get_or_create_acte(
                code=code,
                libelle=item['libelle'],
                category_id=category_id,
                is_hospitalisation=True,
                source_file=file_path
            )

        # Ajouter le tarif prestataire — utiliser "TOUS" car pas de distinction par prestataire
        self.add_tarif_prestataire(
            acte_id=acte.id,
            type_prestataire='TOUS',
            base_remboursement=item.get('base_remboursement'),
            taux_prise_en_charge=item.get('taux_prise_en_charge'),
            statut_remboursement=item.get('statut_remboursement'),
            source_file=file_path
        )

        return (is_update, acte)

    def import_labo_imagerie(self, file_path: str) -> Dict[str, Any]:
        """Import les actes labo/imagerie/consultations"""
        logger.info(f"Début import labo/imagerie: {file_path}")

        try:
            data = self.parser.parse_labo_imagerie(file_path)
            imported = 0
            errors = []

            # Cache pour dédupliquer les section headers (clé = type:libelle)
            section_headers_seen = set()

            # Cache des catégories créées
            labo_cat = self.get_or_create_category(
                code="LABO",
                nom="Analyses de laboratoire",
                type_category="LABO"
            )
            imagerie_cat = self.get_or_create_category(
                code="IMAGERIE",
                nom="Imagerie médicale",
                type_category="IMAGERIE"
            )
            type_categories = {
                'LABO': labo_cat,
                'LABORATOIRE': labo_cat,  # Alias — parse_sheet_name retourne "LABORATOIRE"
                'IMAGERIE': imagerie_cat,
                'CONSULTATION': self.get_or_create_category(
                    code="CONSULTATION",
                    nom="Consultations",
                    type_category="CONSULTATION"
                ),
                'SOINS_INFIRMIERS': self.get_or_create_category(
                    code="SOINS_INFIRMIERS",
                    nom="Soins infirmiers",
                    type_category="SOINS_INFIRMIERS"
                ),
                'AUTRE': self.get_or_create_category(
                    code="AUTRE",
                    nom="Autres actes",
                    type_category="AUTRE"
                )
            }

            # Register root categories in cache under acte_type keys for parent resolution
            # This allows sub-categories with type_category=LABORATOIRE to find parent LABO
            self.categories_cache["LABORATOIRE:LABO"] = labo_cat
            self.categories_cache["IMAGERIE:IMAGERIE"] = imagerie_cat

            # Compteur d'ordre global pour préserver l'ordre du fichier Excel
            ordre_counter = 0
            # Track codes already seen to only assign ordre on first encounter
            codes_with_ordre = set()

            # Groupes: track current section/subsection per acte_type
            groupe_ctx: Dict[str, Dict] = {}  # acte_type -> {root, section, subsection}
            groupe_section_ordre: Dict[str, int] = {}  # acte_type -> section order counter

            for item in data:
                sp = self.db.begin_nested()
                try:
                    acte_type = item.get('type', 'AUTRE')
                    main_cat = type_categories.get(acte_type, type_categories['AUTRE'])

                    # Sous-catégorie si spécifiée
                    category_id = main_cat.id
                    root_code = main_cat.code  # Code de la catégorie racine pour le parent
                    if item.get('category_name'):
                        cat_code = f"{acte_type}_{item['category_name'][:20]}".replace(' ', '_').upper()[:50]
                        cat_nom = item['category_name'][:250] if len(item['category_name']) > 250 else item['category_name']
                        sub_cat = self.get_or_create_category(
                            code=cat_code,
                            nom=cat_nom,
                            type_category=acte_type,
                            parent_code=root_code
                        )
                        category_id = sub_cat.id

                    source = f"{file_path}:{item.get('source_sheet', '')}"

                    is_header = item.get('is_section_header', False)

                    # Dédupliquer les section headers (même libellé + même type = même header)
                    if is_header:
                        header_key = f"{acte_type}:{item['libelle']}"
                        if header_key in section_headers_seen:
                            sp.commit()
                            continue  # Déjà créé depuis une autre feuille
                        section_headers_seen.add(header_key)

                    # Calculer l'ordre: on incrémente seulement pour les nouvelles entrées
                    item_code = item.get('code')
                    item_ordre = None
                    if is_header:
                        # Les headers sont toujours nouveaux (dédupliqués ci-dessus)
                        ordre_counter += 1
                        item_ordre = ordre_counter
                    elif item_code:
                        if item_code not in codes_with_ordre:
                            # Premier encounter de ce code -> assigner un ordre
                            ordre_counter += 1
                            item_ordre = ordre_counter
                            codes_with_ordre.add(item_code)
                        # Sinon: acte déjà vu, on ne change pas son ordre
                    else:
                        # Acte sans code et pas header -> incrémenter
                        ordre_counter += 1
                        item_ordre = ordre_counter

                    # Créer l'acte — les section headers n'ont pas de code
                    # et ne sont pas dédupliqués par code (is_hospitalisation=True force la création)
                    acte = self.get_or_create_acte(
                        code=item_code,
                        libelle=item['libelle'],
                        category_id=category_id,
                        is_hospitalisation=is_header,  # Pas de dédup par code pour les headers
                        source_file=source,
                        description=item.get('description'),
                        unite=item.get('unite'),
                        conditions=item.get('conditions'),
                        is_section_header=is_header,
                        ordre=item_ordre
                    )

                    # --- Groupes: créer/mettre à jour la hiérarchie ---
                    norm_type = acte_type if acte_type != 'LABORATOIRE' else 'LABO'
                    if norm_type not in groupe_ctx:
                        root_g = self.get_or_create_groupe(
                            nom=norm_type, source_type=norm_type, level=0
                        )
                        groupe_ctx[norm_type] = {'root': root_g, 'section': None, 'subsection': None}
                        groupe_section_ordre[norm_type] = 0

                    g_ctx = groupe_ctx[norm_type]

                    if is_header:
                        # Parse description "SECTION > SUBSECTION" to determine level
                        desc = item.get('description', '') or ''
                        parts = [p.strip() for p in desc.split(' > ')] if ' > ' in desc else [item['libelle']]

                        if len(parts) == 1:
                            # Major section
                            groupe_section_ordre[norm_type] += 1
                            g_ctx['section'] = self.get_or_create_groupe(
                                nom=parts[0], source_type=norm_type, level=1,
                                parent_groupe=g_ctx['root'],
                                ordre=groupe_section_ordre[norm_type]
                            )
                            g_ctx['subsection'] = None
                        elif len(parts) >= 2:
                            # Ensure section exists
                            if g_ctx['section'] is None or g_ctx['section'].nom != parts[0]:
                                groupe_section_ordre[norm_type] += 1
                                g_ctx['section'] = self.get_or_create_groupe(
                                    nom=parts[0], source_type=norm_type, level=1,
                                    parent_groupe=g_ctx['root'],
                                    ordre=groupe_section_ordre[norm_type]
                                )
                            g_ctx['subsection'] = self.get_or_create_groupe(
                                nom=parts[-1], source_type=norm_type, level=2,
                                parent_groupe=g_ctx['section']
                            )

                    # Assign acte to the most specific (leaf) group (non-headers only)
                    if not is_header:
                        leaf = g_ctx.get('subsection') or g_ctx.get('section') or g_ctx['root']
                        self.assign_acte_to_groupe(acte.id, leaf.id)

                    # Ajouter le tarif prestataire (sauf pour les section headers)
                    if item.get('type_prestataire') and not is_header:
                        self.add_tarif_prestataire(
                            acte_id=acte.id,
                            type_prestataire=item['type_prestataire'],
                            base_remboursement=item.get('base_remboursement'),
                            taux_prise_en_charge=item.get('taux_prise_en_charge'),
                            statut_remboursement=item.get('statut_remboursement'),
                            source_file=source
                        )

                    sp.commit()
                    imported += 1

                except Exception as e:
                    sp.rollback()
                    errors.append(f"Ligne {imported + 1}: {str(e)}")
                    logger.error(f"Erreur import ligne labo: {e}")

            self.db.commit()
            logger.info(f"Import labo/imagerie terminé: {imported} actes importés")

            return {
                "success": True,
                "imported": imported,
                "total": len(data),
                "errors": errors
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur import labo/imagerie: {e}")
            return {
                "success": False,
                "error": str(e),
                "imported": 0
            }

    def import_non_ionisants(self, file_path: str) -> Dict[str, Any]:
        """Import les actes non ionisants avec hiérarchie Titre > Chapitre > Sous-section"""
        logger.info(f"Début import non ionisants: {file_path}")

        try:
            data = self.parser.parse_non_ionisants(file_path)
            imported = 0
            errors = []

            # Catégorie racine
            main_category = self.get_or_create_category(
                code="NON_IONISANT",
                nom="Actes non ionisants",
                type_category="NON_IONISANT",
                description="Actes médicaux sans radiation ionisante"
            )

            # Cache pour les catégories hiérarchiques
            titres_cache = {}
            chapitres_cache = {}

            ordre_counter = 0
            codes_with_ordre = set()

            # Groupes: root + tracking
            ni_root_groupe = self.get_or_create_groupe(
                nom="NON_IONISANT", source_type="NON_IONISANT", level=0
            )
            ni_titre_groupe = None
            ni_chapitre_groupe = None
            ni_titre_ordre = 0

            for item in data:
                sp = self.db.begin_nested()
                try:
                    category_id = main_category.id
                    parent_code = "NON_IONISANT"

                    # Créer la hiérarchie: Titre > Chapitre > Sous-section
                    titre = item.get('titre')
                    chapitre = item.get('chapitre')

                    # Niveau 1: Titre
                    if titre:
                        titre_code = self._sanitize_code(f"NI_{titre[:30]}")
                        if titre_code not in titres_cache:
                            titre_cat = self.get_or_create_category(
                                code=titre_code,
                                nom=titre[:250],
                                type_category="NON_IONISANT",
                                parent_code=parent_code
                            )
                            titres_cache[titre_code] = titre_cat
                        category_id = titres_cache[titre_code].id
                        parent_code = titre_code

                    # Niveau 2: Chapitre
                    if chapitre:
                        chapitre_code = self._sanitize_code(f"{parent_code}_{chapitre[:20]}")
                        if chapitre_code not in chapitres_cache:
                            chapitre_cat = self.get_or_create_category(
                                code=chapitre_code,
                                nom=chapitre[:250],
                                type_category="NON_IONISANT",
                                parent_code=parent_code
                            )
                            chapitres_cache[chapitre_code] = chapitre_cat
                        category_id = chapitres_cache[chapitre_code].id

                    source = f"{file_path}:{item.get('source_sheet', '')}"

                    # Calculer l'ordre
                    item_code = item.get('code')
                    is_header = item.get('is_section_header', False)
                    item_ordre = None
                    if item_code and item_code not in codes_with_ordre:
                        ordre_counter += 1
                        item_ordre = ordre_counter
                        codes_with_ordre.add(item_code)
                    elif not item_code:
                        ordre_counter += 1
                        item_ordre = ordre_counter

                    # Trouver ou créer l'acte (dédup par code)
                    acte = self.get_or_create_acte(
                        code=item_code,
                        libelle=item['libelle'],
                        category_id=category_id,
                        source_file=source,
                        description=item.get('description'),
                        is_section_header=is_header,
                        ordre=item_ordre
                    )

                    # --- Groupes: créer hiérarchie Titre > Chapitre ---
                    if titre:
                        if ni_titre_groupe is None or ni_titre_groupe.nom != titre[:250]:
                            ni_titre_ordre += 1
                            ni_titre_groupe = self.get_or_create_groupe(
                                nom=titre[:250], source_type="NON_IONISANT", level=1,
                                parent_groupe=ni_root_groupe, ordre=ni_titre_ordre
                            )
                            ni_chapitre_groupe = None

                    if chapitre:
                        parent_g = ni_titre_groupe or ni_root_groupe
                        if ni_chapitre_groupe is None or ni_chapitre_groupe.nom != chapitre[:250]:
                            ni_chapitre_groupe = self.get_or_create_groupe(
                                nom=chapitre[:250], source_type="NON_IONISANT", level=2,
                                parent_groupe=parent_g
                            )

                    # Assign acte to leaf group (non-headers only)
                    if item_code and not is_header:
                        leaf_g = ni_chapitre_groupe or ni_titre_groupe or ni_root_groupe
                        self.assign_acte_to_groupe(acte.id, leaf_g.id)

                    # Ajouter le tarif prestataire
                    if item.get('type_prestataire'):
                        self.add_tarif_prestataire(
                            acte_id=acte.id,
                            type_prestataire=item['type_prestataire'],
                            base_remboursement=item.get('base_remboursement'),
                            taux_prise_en_charge=item.get('taux_prise_en_charge'),
                            statut_remboursement=item.get('statut_remboursement'),
                            source_file=source
                        )

                    sp.commit()
                    imported += 1

                except Exception as e:
                    sp.rollback()
                    errors.append(f"Ligne {imported + 1}: {str(e)}")
                    logger.error(f"Erreur import ligne non-ionisant: {e}")

            self.db.commit()
            logger.info(f"Import non ionisants terminé: {imported} actes importés")

            return {
                "success": True,
                "imported": imported,
                "total": len(data),
                "errors": errors
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur import non ionisants: {e}")
            return {
                "success": False,
                "error": str(e),
                "imported": 0
            }

    def _sanitize_code(self, code: str) -> str:
        """Nettoie un code pour qu'il soit valide (max 50 chars, pas de caractères spéciaux)"""
        import re
        clean = re.sub(r'[^A-Za-z0-9_]', '_', code.upper())
        clean = re.sub(r'_+', '_', clean)
        return clean[:50].strip('_')

    @staticmethod
    def _to_decimal(val) -> Optional[Decimal]:
        """Convert a value to Decimal for consistent DB comparison"""
        if val is None:
            return None
        if isinstance(val, Decimal):
            return val
        return Decimal(str(val))

    @staticmethod
    def _decimal_eq(a, b) -> bool:
        """Compare two values as Decimal (handles None, float, Decimal)"""
        if a is None and b is None:
            return True
        if a is None or b is None:
            return False
        return Decimal(str(a)) == Decimal(str(b))

    def create_or_update_produit_with_price_history(
        self, produit_data: Dict[str, Any], existing: Optional[TnsProduitSante] = None
    ) -> TnsProduitSante:
        """Crée ou met à jour un produit de santé avec son historique de prix"""
        base_remb = self._to_decimal(produit_data.get('base_remboursement'))
        prix_public = self._to_decimal(produit_data.get('prix_public'))
        taux = self._to_decimal(produit_data.get('taux_remboursement'))

        if existing:
            existing.nom_medicament = produit_data['nom_medicament']
            existing.dci = produit_data.get('dci')
            existing.classe_pharmacotherapeutique = produit_data.get('classe_pharmacotherapeutique')
            existing.forme = produit_data.get('forme')
            existing.dosage = produit_data.get('dosage')
            existing.quantite = produit_data.get('quantite')
            existing.unite = produit_data.get('unite')
            existing.emballage = produit_data.get('emballage')
            existing.type_produit = produit_data.get('type_produit')
            existing.prix_public = prix_public
            existing.base_remboursement = base_remb
            existing.taux_remboursement = taux
            existing.statut_remboursement = produit_data.get('statut_remboursement')
            self.db.flush()
            produit = existing
            logger.debug(f"Produit {existing.code_produit} mis à jour: prix_public={prix_public}, base_remb={base_remb}, taux={taux}")
        else:
            produit = TnsProduitSante(
                code_produit=produit_data.get('code_produit'),
                nom_medicament=produit_data['nom_medicament'],
                dci=produit_data.get('dci'),
                classe_pharmacotherapeutique=produit_data.get('classe_pharmacotherapeutique'),
                forme=produit_data.get('forme'),
                dosage=produit_data.get('dosage'),
                quantite=produit_data.get('quantite'),
                unite=produit_data.get('unite'),
                emballage=produit_data.get('emballage'),
                type_produit=produit_data.get('type_produit'),
                prix_public=prix_public,
                base_remboursement=base_remb,
                taux_remboursement=taux,
                statut_remboursement=produit_data.get('statut_remboursement')
            )
            self.db.add(produit)
            self.db.flush()
            logger.debug(f"Produit {produit.code_produit} créé: prix_public={prix_public}, base_remb={base_remb}, taux={taux}")

        # Gérer l'historique de prix
        if base_remb is not None or prix_public is not None:
            current_hist = self.db.query(TnsHistoriquePrixProduit).filter(
                TnsHistoriquePrixProduit.produit_id == produit.id,
                TnsHistoriquePrixProduit.date_fin.is_(None)
            ).first()

            if current_hist:
                prix_changed = (
                    not self._decimal_eq(current_hist.prix_public, prix_public)
                    or not self._decimal_eq(current_hist.base_remboursement, base_remb)
                    or not self._decimal_eq(current_hist.taux_remboursement, taux)
                )
                if prix_changed:
                    logger.info(
                        f"Prix changé pour produit {produit.code_produit}: "
                        f"prix_public {current_hist.prix_public}->{prix_public}, "
                        f"base_remb {current_hist.base_remboursement}->{base_remb}, "
                        f"taux {current_hist.taux_remboursement}->{taux}"
                    )
                    current_hist.date_fin = date.today()
                    historique = TnsHistoriquePrixProduit(
                        produit_id=produit.id,
                        prix_public=prix_public,
                        base_remboursement=base_remb,
                        taux_remboursement=taux,
                        date_debut=date.today(),
                        motif_changement="Mise à jour import",
                        created_by="system"
                    )
                    self.db.add(historique)
            else:
                historique = TnsHistoriquePrixProduit(
                    produit_id=produit.id,
                    prix_public=prix_public,
                    base_remboursement=base_remb,
                    taux_remboursement=taux,
                    date_debut=date.today(),
                    motif_changement="Import initial",
                    created_by="system"
                )
                self.db.add(historique)

        return produit

    def import_actes_specifiques(self, file_path: str) -> Dict[str, Any]:
        """Import les actes spécifiques depuis le fichier DOCX."""
        logger.info(f"Début import actes spécifiques: {file_path}")

        try:
            data = self.parser.parse_actes_specifiques(file_path)
            imported = 0
            errors = []

            categories = {}

            for item in data:
                sp = self.db.begin_nested()
                try:
                    type_acte = item.get('type_acte', 'AUTRE')

                    if type_acte not in categories:
                        if type_acte == 'OXYGENE':
                            cat = self.get_or_create_category(
                                code='OXYGENO',
                                nom='Oxygénothérapie',
                                type_category='ACTE_SPECIFIQUE',
                                description='Actes d\'oxygénothérapie'
                            )
                        elif type_acte == 'REA':
                            cat = self.get_or_create_category(
                                code='REA',
                                nom='Réanimation Polyvalente',
                                type_category='ACTE_SPECIFIQUE',
                                description='Forfaits hospitalisation en réanimation polyvalente'
                            )
                        else:
                            cat = self.get_or_create_category(
                                code='AUTRE_SPEC',
                                nom='Autres actes spécifiques',
                                type_category='ACTE_SPECIFIQUE'
                            )
                        categories[type_acte] = cat

                    category = categories[type_acte]

                    # Trouver ou créer l'acte (dédup par code)
                    acte = self.get_or_create_acte(
                        code=item.get('code'),
                        libelle=item.get('libelle', ''),
                        category_id=category.id,
                        source_file=file_path,
                        conditions=f"Type: {type_acte}, Statut: {item.get('statut', '')}"
                    )

                    # Ajouter le tarif prestataire (TOUS = universel)
                    self.add_tarif_prestataire(
                        acte_id=acte.id,
                        type_prestataire='TOUS',
                        base_remboursement=item.get('base_remboursement'),
                        taux_prise_en_charge=item.get('taux_prise_en_charge'),
                        source_file=file_path
                    )

                    sp.commit()
                    imported += 1

                except Exception as e:
                    sp.rollback()
                    errors.append(f"Acte {item.get('code', 'inconnu')}: {str(e)}")
                    logger.error(f"Erreur import acte spécifique: {e}")

            self.db.commit()
            logger.info(f"Import actes spécifiques terminé: {imported} actes importés")

            return {
                "success": True,
                "imported": imported,
                "total": len(data),
                "errors": errors
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur import actes spécifiques: {e}")
            return {
                "success": False,
                "error": str(e),
                "imported": 0
            }

    def import_produits_sante(self, file_path: str) -> Dict[str, Any]:
        """Import les produits de santé (upsert par code_produit)"""
        logger.info(f"Début import produits santé: {file_path}")

        try:
            data = self.parser.parse_produits_sante(file_path)
            created = 0
            updated = 0
            errors = []

            for item in data:
                sp = self.db.begin_nested()
                try:
                    code = item.get('code_produit')
                    existing = None
                    if code:
                        existing = self.db.query(TnsProduitSante).filter(
                            TnsProduitSante.code_produit == str(code)
                        ).first()

                    self.create_or_update_produit_with_price_history(item, existing=existing)
                    sp.commit()
                    if existing:
                        updated += 1
                    else:
                        created += 1

                except Exception as e:
                    sp.rollback()
                    errors.append(f"Produit {item.get('nom_medicament', 'inconnu')}: {str(e)}")
                    logger.error(f"Erreur import produit: {e}")

            self.db.commit()
            logger.info(f"Import produits santé terminé: {created} créés, {updated} mis à jour")

            return {
                "success": True,
                "imported": created,
                "updated": updated,
                "total": len(data),
                "errors": errors
            }

        except Exception as e:
            self.db.rollback()
            logger.error(f"Erreur import produits santé: {e}")
            return {
                "success": False,
                "error": str(e),
                "imported": 0
            }

    def get_import_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques d'import"""
        stats = {
            "categories": self.db.query(TnsCategory).count(),
            "actes": self.db.query(TnsActe).count(),
            "tarifs_prestataire": self.db.query(TnsActeTarifPrestataire).count(),
            "actes_hospitalisation": self.db.query(TnsActeHospitalisation).count(),
            "groupes": self.db.query(TnsGroupe).count(),
            "acte_groupes": self.db.query(TnsActeGroupe).count(),
            "produits_sante": self.db.query(TnsProduitSante).count(),
            "historique_prix_actes": self.db.query(TnsHistoriquePrixActe).count(),
            "historique_prix_produits": self.db.query(TnsHistoriquePrixProduit).count()
        }

        # Statistiques par type
        actes_by_type = self.db.execute(text("""
            SELECT c.type, COUNT(a.id) as count
            FROM tns_actes a
            JOIN tns_categories c ON a.category_id = c.id
            GROUP BY c.type
        """)).fetchall()

        stats["actes_par_type"] = {row[0]: row[1] for row in actes_by_type}

        return stats
