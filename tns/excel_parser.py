import pandas as pd
from openpyxl import load_workbook
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class ExcelParser:
    """Service de parsing des fichiers Excel de référentiels de soins"""

    # Mapping lettre de code → TITRE correspondant dans la nomenclature
    # Chaque lettre correspond à un grand titre du référentiel des actes
    CODE_LETTER_TITRES = {
        'A': "TITRE I - ACTES DE TRAITEMENT DES LESIONS TRAUMATIQUES",
        'B': "TITRE II - ACTES PORTANT SUR LES TISSUS EN GENERAL",
        'C': "TITRE III - ACTES PORTANT SUR LA TETE",
        'D': "TITRE IV - ACTES PORTANT SUR LE COU",
        'E': "TITRE VII - ACTES PORTANT SUR LE THORAX",
        'F': "TITRE V - ACTES PORTANT SUR LE RACHIS OU LA MOELLE EPINIERE",
        'G': "TITRE VI - ACTES PORTANT SUR LE MEMBRE SUPERIEUR",
        'H': "TITRE VIII - ACTES PORTANT SUR L'ABDOMEN",
        'I': "TITRE IX - APPAREIL URINAIRE",
        'J': "TITRE X - ACTES PORTANT SUR L'APPAREIL GENITAL MASCULIN",
        'K': "TITRE XI - ACTES PORTANT SUR L'APPAREIL GENITAL FEMININ",
        'L': "TITRE XII - ACTES PORTANT SUR LE MEMBRE INFERIEUR",
        'M': "TITRE XIII - DIAGNOSTIC ET TRAITEMENT DE TROUBLES MENTAUX",
    }

    @staticmethod
    def parse_sheet_name(sheet_name: str) -> Dict[str, Any]:
        """
        Extrait la catégorie et le(s) niveau(x) de prestataire depuis le nom de la feuille.

        Exemples réels du fichier:
        - "CONSULTATION USPI" → category: CONSULTATION, niveaux: [USP I]
        - "CONSULTATION USP II" → category: CONSULTATION, niveaux: [USP II]
        - "CONSULT POLY CHP" → category: CONSULTATION, niveaux: [POLYCLINIQUE, CHP]
        - "CONSULT CHR" → category: CONSULTATION, niveaux: [CHR]
        - "CONSULT CHU" → category: CONSULTATION, niveaux: [CHU]
        - "SOINS INFIR POLYCLINIQUE" → category: SOINS_INFIRMIERS, niveaux: [POLYCLINIQUE]
        - "SOINS INFIR CHP" → category: SOINS_INFIRMIERS, niveaux: [CHP]
        - "SOINS INFIR CHR" → category: SOINS_INFIRMIERS, niveaux: [CHR]
        - "SOINS INFIR CHU" → category: SOINS_INFIRMIERS, niveaux: [CHU]
        - "LABO USPI & II" → category: LABORATOIRE, niveaux: [USP I, USP II]
        - "LABO CHP_HD" → category: LABORATOIRE, niveaux: [CHP]
        - "LABO CHR" → category: LABORATOIRE, niveaux: [CHR]
        - "LABO CHU et INH" → category: LABORATOIRE, niveaux: [CHU, INH]
        - "IMAGERIE CHR" → category: IMAGERIE, niveaux: [CHR]
        - "IMAGERIE CHP" → category: IMAGERIE, niveaux: [CHP]
        - "IMAGERIE CHU" → category: IMAGERIE, niveaux: [CHU]
        - "IRM" → category: IMAGERIE, niveaux: None (IRM est un sous-type d'imagerie)
        """
        import re

        sheet_upper = sheet_name.upper().strip()

        # Dictionnaire des catégories avec leurs variantes
        category_patterns = {
            'CONSULTATION': ['CONSULTATION', 'CONSULT'],
            'LABORATOIRE': ['LABO', 'LABORATOIRE'],
            'IMAGERIE': ['IMAGERIE', 'IMAG', 'RADIO', 'RADIOLOGIE', 'IRM', 'SCANNER', 'ECHOGRAPHIE'],
            'SOINS_INFIRMIERS': ['SOINS INFIR', 'SOINS_INFIRMIERS', 'SOINS INFIRMIERS']
        }

        # Dictionnaire des niveaux de prestataire avec normalisation
        # Note: L'ordre est important pour la détection (USP II avant USPI)
        niveau_patterns = {
            'USP II': ['USP II', 'USP_II', 'USP2', 'USP 2'],
            'USP I': ['USPI', 'USP I', 'USP_I', 'USP1', 'USP 1'],
            'POLYCLINIQUE': ['POLYCLINIQUE', 'POLY'],
            'CHP': ['CHP'],
            'CHR': ['CHR'],
            'CHU': ['CHU'],
            'INH': ['INH'],
            'CABINET': ['CABINET', 'CAB']
        }

        # Trouver la catégorie
        category = 'AUTRE'
        for cat, patterns in category_patterns.items():
            for pattern in patterns:
                if pattern in sheet_upper:
                    category = cat
                    break
            if category != 'AUTRE':
                break

        # Trouver les niveaux de prestataire
        niveaux = []

        # Gérer les cas spéciaux avec séparateurs
        # "LABO USPI & II" → USP I et USP II
        # "LABO CHU et INH" → CHU et INH
        # "CONSULT POLY CHP" → POLYCLINIQUE et CHP

        # Normaliser les séparateurs: remplacer & par "et", _ par espace
        normalized = sheet_upper.replace('&', ' et ').replace('_', ' ')
        # Supprimer les doublons d'espaces
        normalized = re.sub(r'\s+', ' ', normalized)

        # Cas spécial: "USPI & II" ou "USP I & II" signifie USP I et USP II
        if re.search(r'USP\s*I?\s*[&]\s*II', sheet_upper) or 'USPI' in sheet_upper and 'II' in sheet_upper:
            niveaux.append('USP I')
            niveaux.append('USP II')
        else:
            # Ordre de priorité: patterns longs d'abord pour éviter les faux positifs
            ordered_niveaux = ['USP II', 'USP I', 'POLYCLINIQUE', 'CHP', 'CHR', 'CHU', 'INH', 'CABINET']

            for niveau in ordered_niveaux:
                patterns = niveau_patterns[niveau]
                for pattern in patterns:
                    # Chercher le pattern dans le nom de la feuille
                    # Utiliser des frontières de mot pour éviter les faux positifs
                    if pattern in normalized:
                        # Vérifier que ce n'est pas un faux positif
                        # Par exemple, éviter de matcher "USP I" dans "USP II"
                        if niveau == 'USP I' and 'USP II' in niveaux:
                            continue
                        if niveau not in niveaux:
                            niveaux.append(niveau)
                        break

        # Gérer les séparateurs "et" pour les niveaux multiples
        if ' ET ' in normalized:
            parts = re.split(r'\s+ET\s+', normalized)
            for part in parts:
                part = part.strip()
                for niveau, patterns in niveau_patterns.items():
                    for pattern in patterns:
                        if pattern == part or part == niveau:
                            if niveau not in niveaux:
                                niveaux.append(niveau)

        return {
            'category': category,
            'niveaux': niveaux if niveaux else None,
            'original_sheet': sheet_name
        }

    @staticmethod
    def read_excel_with_merged_cells(file_path: str, sheet_name: str = None, header_row: int = 0) -> pd.DataFrame:
        """
        Lit un fichier Excel en propageant les valeurs des cellules fusionnées.
        Les cellules fusionnées verticalement auront la même valeur sur toutes les lignes.

        Args:
            file_path: Chemin du fichier Excel
            sheet_name: Nom de la feuille (optionnel)
            header_row: Index de la ligne d'en-tête (0 par défaut, 1 pour labo/imagerie)
        """
        # Charger le workbook pour obtenir les infos de fusion
        wb = load_workbook(file_path, data_only=True)

        # Si pas de sheet_name spécifié, utiliser la première feuille
        if sheet_name:
            ws = wb[sheet_name]
            target_sheet = sheet_name
        else:
            ws = wb.active
            target_sheet = ws.title

        # Récupérer les plages de cellules fusionnées
        merged_ranges = list(ws.merged_cells.ranges)

        # Créer un dictionnaire des valeurs à propager
        merged_values = {}
        for merged_range in merged_ranges:
            # La valeur est dans la première cellule de la plage fusionnée
            min_col, min_row, max_col, max_row = merged_range.bounds
            value = ws.cell(row=min_row, column=min_col).value

            # Propager la valeur à toutes les cellules de la plage
            for row in range(min_row, max_row + 1):
                for col in range(min_col, max_col + 1):
                    merged_values[(row, col)] = value

        wb.close()

        # Lire le DataFrame avec la bonne ligne d'en-tête
        df = pd.read_excel(file_path, sheet_name=target_sheet, header=header_row)

        # Calculer le décalage pour les cellules fusionnées
        # Excel commence à 1, pandas à 0, plus les lignes d'en-tête à sauter
        header_offset = header_row + 2  # +1 pour Excel 1-based, +1 pour l'en-tête

        # Appliquer les valeurs fusionnées
        for (row, col), value in merged_values.items():
            df_row = row - header_offset
            df_col = col - 1  # -1 pour l'index 0-based

            if 0 <= df_row < len(df) and 0 <= df_col < len(df.columns):
                df.iloc[df_row, df_col] = value

        return df

    @staticmethod
    def clean_value(value: Any) -> Any:
        """Nettoie une valeur (gère les NaN, espaces, etc.)"""
        if pd.isna(value):
            return None
        if isinstance(value, str):
            value = value.strip()
            return value if value else None
        return value

    @staticmethod
    def normalize_taux(taux_value: Optional[float]) -> Optional[float]:
        """Normalise le taux en pourcentage (80.00, pas 0.80)"""
        if taux_value is None:
            return None
        if 0 < taux_value <= 1:
            return round(taux_value * 100, 2)
        return taux_value

    @staticmethod
    def parse_decimal(value: Any) -> Optional[float]:
        """Parse une valeur décimale"""
        if pd.isna(value):
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                # Gère les formats avec virgule, point et pourcentage
                value = value.replace(',', '.').replace(' ', '').replace('%', '').strip()
                return float(value) if value else None
            except ValueError:
                return None
        return None

    @staticmethod
    def parse_int(value: Any) -> Optional[int]:
        """Parse une valeur entière"""
        if pd.isna(value):
            return None
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def parse_room_info(salle: Optional[str]) -> Dict[str, Any]:
        """
        Parse une description de salle d'hospitalisation en données structurées.

        Exemples:
        - "Cabine climatisée avec 1 lit" → type_commodite='ac', bed_min=1, bed_max=1
        - "chambre ventilée avec 2 lits" → type_commodite='fan', bed_min=2, bed_max=2
        - "Salle commune 3 à 6 lits" → type_commodite='common', bed_min=3, bed_max=6
        - "Salle commune 7 à 9 lits" → type_commodite='common', bed_min=7, bed_max=9
        - "Salle d'observation" → type_commodite='observation', bed_min=None, bed_max=None
        - "Réanimation" → type_commodite='reanimation', bed_min=None, bed_max=None
        """
        import re

        if not salle or not isinstance(salle, str):
            return {'type_commodite': None, 'bed_min': None, 'bed_max': None}

        salle_lower = salle.lower().strip()

        # Skip erroneous entries
        if salle_lower in ('p160', "code de l'acte", ''):
            return {'type_commodite': None, 'bed_min': None, 'bed_max': None}

        # Detect type_commodite
        type_commodite = None
        if 'climatis' in salle_lower:
            type_commodite = 'ac'
        elif 'ventil' in salle_lower:
            type_commodite = 'fan'
        elif 'commune' in salle_lower:
            type_commodite = 'common'
        elif 'observation' in salle_lower:
            type_commodite = 'observation'
        elif 'réanimation' in salle_lower or 'reanimation' in salle_lower or 'rea' in salle_lower:
            type_commodite = 'reanimation'

        # Extract bed counts
        bed_min = None
        bed_max = None

        # Pattern: "N à M lits" (e.g., "3 à 6 lits")
        match_range = re.search(r'(\d+)\s*[àa]\s*(\d+)\s*lit', salle_lower)
        if match_range:
            bed_min = int(match_range.group(1))
            bed_max = int(match_range.group(2))
        else:
            # Pattern: "avec N lit(s)" or just "N lit(s)"
            match_single = re.search(r'(\d+)\s*lit', salle_lower)
            if match_single:
                n = int(match_single.group(1))
                bed_min = n
                bed_max = n

        return {
            'type_commodite': type_commodite,
            'bed_min': bed_min,
            'bed_max': bed_max
        }

    def parse_hospitalisation(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse le fichier des actes d'hospitalisation.

        Le fichier contient deux sections distinctes:
        1. SEJOUR HOSPITALIER: tarifs par salle/durée/prestataire (colonnes: TypePrestataire,
           SalleHospitalisation, LibelleDureeSejour, Debut, Fin, BaseRemboursement, TauxPriseEnCharge)
        2. HOSPI EN REANIMATION POLYVALENTE: actes médicaux avec code (colonnes: CODE DE L'ACTE,
           LIBELLE DE L'ACTE, PRIX DE L'ACTE, PRIX BASE DE REMBOURSEMENT, TAUX DE REMBOURSEMENT, STATUT)

        La section réanimation polyvalente est détectée par un titre contenant
        "HOSPI EN REANIMATION POLYVALENTE" dans les cellules.
        """
        import re as _re

        logger.info(f"Parsing fichier hospitalisation: {file_path}")
        results = []

        try:
            # Use openpyxl to read raw data and detect sections
            from openpyxl import load_workbook
            wb = load_workbook(file_path, data_only=True)
            ws = wb.active

            # First pass: find the "HOSPI EN REANIMATION POLYVALENTE" section
            rea_section_start = None
            rea_section_title = None

            for row_idx, row in enumerate(ws.iter_rows(min_row=1, values_only=False), start=1):
                for cell in row:
                    if cell.value and isinstance(cell.value, str):
                        val_upper = str(cell.value).strip().upper()
                        if 'HOSPI EN REANIMATION POLYVALENTE' in val_upper:
                            rea_section_start = row_idx
                            rea_section_title = str(cell.value).strip()
                            break
                if rea_section_start:
                    break

            wb.close()

            logger.info(f"Reanimation polyvalente section found at row {rea_section_start}: '{rea_section_title}'" if rea_section_start else "No reanimation polyvalente section found")

            # Parse the main hospitalisation section (séjour hospitalier)
            df = self.read_excel_with_merged_cells(file_path)
            logger.info(f"Colonnes trouvées: {df.columns.tolist()}")

            # Normaliser les noms de colonnes
            df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

            current_type_prestataire = None
            # Calculate where to stop parsing séjour hospitalier
            # rea_section_start is 1-based Excel row; df starts after header row (row 1), so df index = Excel_row - 2
            rea_df_start_idx = (rea_section_start - 2) if rea_section_start else None

            for idx, row in df.iterrows():
                # Stop before the reanimation polyvalente section
                if rea_df_start_idx is not None and idx >= rea_df_start_idx:
                    break

                # Détecte le type de prestataire depuis la première colonne
                # With merged cells, every row in a provider block has the provider name
                first_col = list(df.columns)[0]
                type_val = self.clean_value(row.get(first_col))

                if type_val and isinstance(type_val, str):
                    type_upper = type_val.upper().strip()
                    known_types = ['CHU', 'CHR', 'CHP', 'USPI', 'USP II', 'USP_II',
                                   'CLINIQUE PRIVE', 'CLINIQUE PRIVEE', 'CLINIQUE PRIVÉE',
                                   'HOPITAL DE DISTRICT', 'HÔPITAL DE DISTRICT',
                                   'CABINET PRIVE', 'CABINET PRIVÉ', 'CABINET']
                    if type_upper in known_types:
                        current_type_prestataire = type_upper
                        # Don't continue — merged cells mean every data row also has this value

                # Cherche les colonnes de données
                salle = None
                duree = None
                debut = None
                fin = None
                base_remb = None
                taux = None

                for col in df.columns:
                    val = row.get(col)
                    col_lower = col.lower()

                    if 'salle' in col_lower or 'hospitalisation' in col_lower:
                        salle = self.clean_value(val)
                    elif 'duree' in col_lower or 'sejour' in col_lower or 'libelle' in col_lower:
                        duree = self.clean_value(val)
                    elif 'debut' in col_lower:
                        debut = self.parse_int(val)
                    elif 'fin' in col_lower:
                        fin = self.parse_int(val)
                    elif 'base' in col_lower or 'remboursement' in col_lower:
                        base_remb = self.parse_decimal(val)
                    elif 'taux' in col_lower or 'prise' in col_lower:
                        taux = self.parse_decimal(val)

                # Normaliser le taux
                taux = self.normalize_taux(taux)

                # Ne garde que les lignes avec des données significatives
                if salle or (base_remb is not None):
                    # Parse structured room info
                    room_info = self.parse_room_info(salle)

                    # Skip erroneous entries (P160, CODE DE L'ACTE, etc.)
                    if salle and room_info['type_commodite'] is None and room_info['bed_min'] is None:
                        if base_remb is None:
                            continue

                    libelle = f"{salle or ''} - {duree or ''}".strip(' -')
                    if not libelle:
                        libelle = f"Hospitalisation J{debut or 1}-J{fin or 1}"

                    results.append({
                        'type': 'SEJOUR_HOSPITALIER',
                        'groupe_name': 'SEJOUR HOSPITALIER',
                        'code': None,  # Séjour hospitalier n'a pas de code acte
                        'type_prestataire': current_type_prestataire,
                        'salle_hospitalisation': salle,
                        'type_commodite': room_info['type_commodite'],
                        'bed_min': room_info['bed_min'],
                        'bed_max': room_info['bed_max'],
                        'duree_sejour': duree,
                        'jour_debut': debut,
                        'jour_fin': fin,
                        'libelle': libelle,
                        'base_remboursement': base_remb,
                        'taux_prise_en_charge': taux
                    })

            logger.info(f"Parsed {len(results)} actes séjour hospitalier")

            # Parse the reanimation polyvalente section
            if rea_section_start:
                rea_results = self._parse_rea_polyvalente_section(file_path, rea_section_start, rea_section_title)
                results.extend(rea_results)
                logger.info(f"Parsed {len(rea_results)} actes réanimation polyvalente")

            logger.info(f"Total parsed: {len(results)} actes d'hospitalisation")

        except Exception as e:
            logger.error(f"Erreur parsing hospitalisation: {e}")
            raise

        return results

    def _parse_rea_polyvalente_section(
        self, file_path: str, start_row: int, section_title: str
    ) -> List[Dict[str, Any]]:
        """
        Parse la section HOSPI EN REANIMATION POLYVALENTE du fichier hospitalisation.

        Cette section a une structure différente du séjour hospitalier:
        Colonnes: CODE DE L'ACTE, LIBELLE DE L'ACTE, PRIX DE L'ACTE,
                  PRIX BASE DE REMBOURSEMENT, TAUX DE REMBOURSEMENT, STATUT (R/EP)
        """
        from openpyxl import load_workbook

        results = []
        wb = load_workbook(file_path, data_only=True)
        ws = wb.active

        # Find the header row within the rea section (contains "CODE DE L'ACTE")
        header_row = None
        col_mapping = {}

        for row_idx in range(start_row, ws.max_row + 1):
            for col_idx in range(1, ws.max_column + 1):
                cell_val = ws.cell(row=row_idx, column=col_idx).value
                if cell_val and isinstance(cell_val, str) and "CODE" in cell_val.upper() and "ACTE" in cell_val.upper():
                    header_row = row_idx
                    break
            if header_row:
                break

        if not header_row:
            logger.warning(f"No header row found in reanimation polyvalente section starting at row {start_row}")
            wb.close()
            return results

        # Map column headers
        for col_idx in range(1, ws.max_column + 1):
            cell_val = ws.cell(row=header_row, column=col_idx).value
            if cell_val and isinstance(cell_val, str):
                val_upper = cell_val.strip().upper()
                if 'CODE' in val_upper:
                    col_mapping['code'] = col_idx
                elif 'LIBELLE' in val_upper:
                    col_mapping['libelle'] = col_idx
                elif 'BASE' in val_upper or ('PRIX' in val_upper and 'REMBOURSEMENT' in val_upper):
                    col_mapping['base_remboursement'] = col_idx
                elif 'PRIX' in val_upper and 'BASE' not in val_upper:
                    col_mapping['prix_acte'] = col_idx
                elif 'TAUX' in val_upper:
                    col_mapping['taux'] = col_idx
                elif 'STATUT' in val_upper:
                    col_mapping['statut'] = col_idx

        logger.info(f"Rea polyvalente header at row {header_row}, columns: {col_mapping}")

        # Parse data rows after header
        for row_idx in range(header_row + 1, ws.max_row + 1):
            code = None
            libelle = None
            prix_acte = None
            base_remb = None
            taux = None
            statut = None

            if 'code' in col_mapping:
                code = self.clean_value(ws.cell(row=row_idx, column=col_mapping['code']).value)
            if 'libelle' in col_mapping:
                libelle = self.clean_value(ws.cell(row=row_idx, column=col_mapping['libelle']).value)
            if 'prix_acte' in col_mapping:
                prix_acte = self.parse_decimal(ws.cell(row=row_idx, column=col_mapping['prix_acte']).value)
            if 'base_remboursement' in col_mapping:
                base_remb = self.parse_decimal(ws.cell(row=row_idx, column=col_mapping['base_remboursement']).value)
            if 'taux' in col_mapping:
                taux = self.parse_decimal(ws.cell(row=row_idx, column=col_mapping['taux']).value)
                taux = self.normalize_taux(taux)
            if 'statut' in col_mapping:
                statut_raw = self.clean_value(ws.cell(row=row_idx, column=col_mapping['statut']).value)
                if statut_raw and str(statut_raw).upper() in ['R', 'E', 'EP', 'R*']:
                    statut = str(statut_raw).upper()

            # Use PBR if available, otherwise prix_acte
            if base_remb is None and prix_acte is not None:
                base_remb = prix_acte

            # Skip empty rows or header repeats
            if not code and not libelle:
                continue
            if code and str(code).upper() == "CODE DE L'ACTE":
                continue

            results.append({
                'type': 'REA_POLYVALENTE',
                'groupe_name': section_title or 'HOSPI EN REANIMATION POLYVALENTE',
                'code': str(code) if code else None,
                'libelle': libelle or f"Acte réanimation polyvalente {code}",
                'base_remboursement': base_remb,
                'taux_prise_en_charge': taux,
                'statut_remboursement': statut,
                'type_prestataire': None,  # Will be derived from section_title if needed
            })

        wb.close()
        return results

    def _detect_sheet_structure(self, file_path: str, sheet_name: str) -> Dict[str, Any]:
        """
        Détecte la structure d'une feuille Excel:
        - header_row: ligne contenant les en-têtes (0 ou 1)
        - has_named_columns: True si les colonnes ont des noms explicites (CODE DE L'ACTE, etc.)
        - column_mapping: mappage des colonnes vers leurs rôles

        Structures possibles:
        1. En-têtes en ligne 1: "CODE DE L'ACTE", "LIBELLE DE L'ACTE", "PRIX...", "PBR", "TAUX"
        2. Données directement: Col0=code, Col1=libelle, Col2=prix, Col3=PBR, Col4=taux
        3. Structure hiérarchique avec catégories (ex: IMAGERIE, LABO CHU)
        """
        # Lire les 3 premières lignes pour analyser la structure
        df_preview = pd.read_excel(file_path, sheet_name=sheet_name, header=None, nrows=5)

        # Vérifier si la ligne 0 ou 1 contient des en-têtes explicites
        for header_row in [0, 1]:
            if header_row >= len(df_preview):
                continue

            row = df_preview.iloc[header_row]
            row_str = ' '.join([str(v).upper() for v in row.values if pd.notna(v)])

            # Détecter les en-têtes explicites
            if 'CODE' in row_str and ('ACTE' in row_str or 'LIBELLE' in row_str):
                return {
                    'header_row': header_row,
                    'has_named_columns': True,
                    'structure': 'standard'
                }

        # Vérifier si les données commencent directement (code alphanumérique en col 0)
        first_data_row = df_preview.iloc[0]
        first_val = str(first_data_row.iloc[0]) if pd.notna(first_data_row.iloc[0]) else ''

        # Si le premier élément ressemble à un code (ex: S114, R100, P152)
        import re
        if re.match(r'^[A-Z]\d{2,3}', first_val):
            return {
                'header_row': None,  # Pas d'en-tête
                'has_named_columns': False,
                'structure': 'direct_data',
                'column_positions': {
                    'code': 0,
                    'libelle': 1,
                    'prix': 2,
                    'pbr': 3,
                    'taux': 4,
                    'statut': 5  # Statut: R, E, R*
                }
            }

        # Structure hiérarchique (catégories en première colonne)
        return {
            'header_row': 0,
            'has_named_columns': False,
            'structure': 'hierarchical'
        }

    def _detect_multi_provider_columns(
        self, file_path: str, sheet_name: str, df: pd.DataFrame,
        niveaux_prestataire: Optional[List[str]], header_row: int
    ) -> Optional[Dict[str, Dict[str, str]]]:
        """
        Détecte les colonnes de prix spécifiques à chaque niveau de prestataire
        pour les feuilles multi-prestataires.

        Retourne un dict {niveau: {'prix_col': col_name, 'pbr_col': col_name}} ou None.

        Cas gérés:
        1. Colonnes nommées avec niveau dans le nom: "PRIX DE L'ACTE USP I", "PRIX DE L'ACTE USP II"
        2. En-têtes fusionnés avec sous-headers: Row 1 = "PRIX DE L'ACTE" (merged), Row 2 = "POLYCLINIQUE" / "CHP"
        """
        if not niveaux_prestataire or len(niveaux_prestataire) < 2:
            return None

        import re as _re
        col_names = [str(c).strip() for c in df.columns]

        def _niveau_matches_col(niveau: str, col_text: str) -> bool:
            """Vérifie si un niveau correspond à un texte de colonne avec frontières de mot."""
            # Ex: "USP I" doit matcher "PRIX DE L'ACTE USP I" mais PAS "PRIX DE L'ACTE USP II"
            pattern = r'\b' + _re.escape(niveau.upper()) + r'\b'
            return bool(_re.search(pattern, col_text.upper()))

        # Cas B: Colonnes nommées avec le niveau dans le header
        # Ex: "PRIX DE L'ACTE USP I", "PRIX DE L'ACTE USP II"
        niveau_col_map = {}
        for niveau in niveaux_prestataire:
            for col in col_names:
                col_upper = col.upper()
                if 'PRIX' in col_upper and 'TAUX' not in col_upper and 'BASE' not in col_upper and 'REMBOURSEMENT' not in col_upper:
                    if _niveau_matches_col(niveau, col):
                        niveau_col_map.setdefault(niveau, {})['prix_col'] = col

        if len(niveau_col_map) == len(niveaux_prestataire):
            # Toutes les colonnes trouvées par nom — chercher aussi les PBR par niveau
            for niveau in niveaux_prestataire:
                for col in col_names:
                    col_upper = col.upper()
                    if ('BASE' in col_upper or 'REMBOURSEMENT' in col_upper) and 'TAUX' not in col_upper:
                        if _niveau_matches_col(niveau, col):
                            niveau_col_map[niveau]['pbr_col'] = col
            return niveau_col_map

        # Cas A: En-têtes fusionnés — lire les sous-headers depuis openpyxl
        # Détecter si on a des colonnes "Unnamed:" après une colonne PRIX
        has_unnamed_after_prix = False
        for i, col in enumerate(col_names):
            if 'PRIX' in col.upper() and 'TAUX' not in col.upper():
                if i + 1 < len(col_names) and col_names[i + 1].startswith('Unnamed'):
                    has_unnamed_after_prix = True
                    break

        if not has_unnamed_after_prix:
            return None

        # Lire les sous-headers (Row 2 dans Excel = header_row + 2 en 1-based)
        wb = load_workbook(file_path, data_only=True)
        ws = wb[sheet_name]
        sub_header_row = header_row + 2  # Excel 1-based: header_row=0 → Excel row 1 is header, row 2 is sub-header

        # Lire les sous-headers et les mapper aux colonnes du DataFrame
        sub_headers = {}
        for col_idx in range(1, ws.max_column + 1):
            val = ws.cell(row=sub_header_row, column=col_idx).value
            if val and isinstance(val, str):
                val_upper = val.strip().upper()
                # Mapper le sous-header au nom de colonne dans le DataFrame (col_idx - 1 = df col index)
                df_col_idx = col_idx - 1
                if df_col_idx < len(col_names):
                    sub_headers[col_names[df_col_idx]] = val_upper

        wb.close()

        # Maintenant mapper les niveaux aux colonnes
        # Identifier les colonnes PRIX et PBR par groupe
        prix_cols = []  # (df_col_name, sub_header_niveau)
        pbr_cols = []

        for i, col in enumerate(col_names):
            col_upper = col.upper()
            sub = sub_headers.get(col)

            if sub and any(_niveau_matches_col(nv, sub) for nv in niveaux_prestataire):
                # Cette colonne a un sous-header correspondant à un niveau
                if 'BASE' in col_upper or 'REMBOURSEMENT' in col_upper or (i > 0 and ('BASE' in col_names[i-1].upper() or 'REMBOURSEMENT' in col_names[i-1].upper())):
                    pbr_cols.append((col, sub))
                elif 'PRIX' in col_upper or (i > 0 and 'PRIX' in col_names[i-1].upper() and col.startswith('Unnamed')):
                    prix_cols.append((col, sub))
                else:
                    # Colonne Unnamed qui suit une colonne PRIX ou PBR
                    # Chercher la colonne parente (la dernière colonne nommée avant)
                    parent_col = None
                    for j in range(i - 1, -1, -1):
                        if not col_names[j].startswith('Unnamed'):
                            parent_col = col_names[j]
                            break
                    if parent_col:
                        parent_upper = parent_col.upper()
                        if 'BASE' in parent_upper or 'REMBOURSEMENT' in parent_upper:
                            pbr_cols.append((col, sub))
                        elif 'PRIX' in parent_upper and 'TAUX' not in parent_upper:
                            prix_cols.append((col, sub))

        # Construire le mapping final
        niveau_col_map = {}
        for niveau in niveaux_prestataire:
            for col, sub in prix_cols:
                if _niveau_matches_col(niveau, sub):
                    niveau_col_map.setdefault(niveau, {})['prix_col'] = col
            for col, sub in pbr_cols:
                if _niveau_matches_col(niveau, sub):
                    niveau_col_map.setdefault(niveau, {})['pbr_col'] = col

        if len(niveau_col_map) >= 2:
            return niveau_col_map

        return None

    def parse_labo_imagerie(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse le fichier des actes labo/imagerie/consultations
        Fichier multi-feuilles avec différentes structures:
        1. En-têtes explicites: "CODE DE L'ACTE", "LIBELLE DE L'ACTE", "PRIX...", etc.
        2. Données directes: code, libellé, prix, PBR, taux en colonnes 0-4
        3. Structure hiérarchique avec catégories (IMAGERIE, LABO CHU)

        Le nom de chaque feuille encode la catégorie et le(s) niveau(x) de prestataire:
        - "CONSULTATION USP II" → CATEGORIE: CONSULTATION, NIVEAU: USP II
        - "LABO CHU et INH" → CATEGORIE: LABORATOIRE, NIVEAUX: CHU, INH
        """
        logger.info(f"Parsing fichier labo/imagerie: {file_path}")
        results = []

        try:
            xlsx = pd.ExcelFile(file_path)
            sheet_names = xlsx.sheet_names
            logger.info(f"Feuilles trouvées: {sheet_names}")

            for sheet_name in sheet_names:
                # Détecter la structure de la feuille
                structure = self._detect_sheet_structure(file_path, sheet_name)
                logger.info(f"Feuille '{sheet_name}' → Structure: {structure['structure']}")

                # Extraire catégorie et niveaux depuis le nom de la feuille
                sheet_info = self.parse_sheet_name(sheet_name)
                acte_type = sheet_info['category']
                niveaux_prestataire = sheet_info['niveaux']

                logger.info(f"Feuille '{sheet_name}' → Catégorie: {acte_type}, Niveaux: {niveaux_prestataire}")

                # Lire le DataFrame selon la structure détectée
                if structure['structure'] == 'direct_data':
                    # Pas d'en-tête, colonnes par position
                    df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
                    col_positions = structure.get('column_positions', {})
                else:
                    # En-têtes explicites ou hiérarchique
                    header_row = structure.get('header_row', 1)
                    try:
                        df = self.read_excel_with_merged_cells(file_path, sheet_name=sheet_name, header_row=header_row)
                    except Exception as e:
                        logger.warning(f"Erreur lecture feuille {sheet_name}: {e}, utilisation de pandas standard")
                        df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row)
                    col_positions = None

                if df.empty:
                    continue

                # Normaliser les colonnes en string (peut être NaN/float)
                if col_positions is None:
                    df.columns = [str(c).strip() if not pd.isna(c) else f'col_{i}' for i, c in enumerate(df.columns)]

                # Détecter les colonnes multi-prestataires
                multi_provider_cols = None
                if col_positions is None and niveaux_prestataire and len(niveaux_prestataire) >= 2:
                    multi_provider_cols = self._detect_multi_provider_columns(
                        file_path, sheet_name, df, niveaux_prestataire,
                        structure.get('header_row', 0)
                    )
                    if multi_provider_cols:
                        logger.info(f"Multi-provider columns detected for '{sheet_name}': {multi_provider_cols}")

                # Default section = sheet category name (ex: "LABORATOIRE", "IMAGERIE")
                # Used when actes appear before any section header in a sheet
                default_section = acte_type.upper() if acte_type else sheet_name
                current_section = None      # Major section (ex: "PARASITOLOGIE", "Membre supérieur")
                current_subsection = None   # Sub-section (ex: "Selles KOP", "Sérologie parasitaire")
                current_note = None         # Note/condition text attached to following actes

                for idx, row in df.iterrows():
                    # Cherche les colonnes de données
                    code = None
                    libelle = None
                    base_remb = None
                    taux = None
                    unite = None
                    conditions = None
                    statut = None  # R=Remboursable, E=Entente Préalable, R*=Remboursable avec conditions

                    if col_positions:
                        # Structure directe: colonnes par position
                        code = self.clean_value(row.iloc[col_positions.get('code', 0)])
                        libelle = self.clean_value(row.iloc[col_positions.get('libelle', 1)])
                        # Prix et PBR peuvent être inversés selon les feuilles
                        prix_val = self.parse_decimal(row.iloc[col_positions.get('prix', 2)] if len(row) > 2 else None)
                        pbr_val = self.parse_decimal(row.iloc[col_positions.get('pbr', 3)] if len(row) > 3 else None)
                        taux = self.parse_decimal(row.iloc[col_positions.get('taux', 4)] if len(row) > 4 else None)
                        # Statut de remboursement (colonne 5)
                        if len(row) > 5:
                            statut_raw = self.clean_value(row.iloc[col_positions.get('statut', 5)])
                            if statut_raw and str(statut_raw).upper() in ['R', 'E', 'R*']:
                                statut = str(statut_raw).upper()
                        # Utiliser PBR si disponible, sinon prix
                        base_remb = pbr_val if pbr_val is not None else prix_val
                        # Traiter base_remb = 0 comme None
                        if base_remb is not None and base_remb == 0:
                            base_remb = None
                        # Validation: si base_remb < 2, c'est probablement un taux mal identifié
                        if base_remb is not None and 0 < base_remb < 2:
                            if taux is None:
                                taux = base_remb
                            base_remb = None
                        # Normaliser le taux
                        taux = self.normalize_taux(taux)
                    else:
                        # Colonnes gérées par multi-provider (à exclure du matching générique)
                        multi_provider_col_names = set()
                        if multi_provider_cols:
                            for niv_cols in multi_provider_cols.values():
                                multi_provider_col_names.update(niv_cols.values())

                        # En-têtes nommés
                        for col in df.columns:
                            # Skip colonnes gérées par multi-provider
                            if col in multi_provider_col_names:
                                continue

                            val = row.get(col)
                            col_str = str(col) if not pd.isna(col) else ''
                            col_lower = col_str.lower()

                            # Détecter le code
                            if 'code' in col_lower and ('acte' in col_lower or col_lower.startswith('code')):
                                code = self.clean_value(val)
                            elif 'code' in col_lower:
                                code = self.clean_value(val)
                            # Détecter le libellé
                            elif 'libelle' in col_lower and 'acte' in col_lower:
                                libelle = self.clean_value(val)
                            elif 'libelle' in col_lower or 'designation' in col_lower:
                                libelle = self.clean_value(val)
                            elif 'acte' in col_lower and code is None and libelle is None:
                                libelle = self.clean_value(val)
                            # Détecter prix/base remboursement (exclure les colonnes taux)
                            elif ('base' in col_lower or 'remboursement' in col_lower or 'tarif' in col_lower or 'prix' in col_lower) and 'taux' not in col_lower:
                                base_remb = self.parse_decimal(val)
                            elif 'taux' in col_lower:
                                taux = self.parse_decimal(val)
                            elif 'unite' in col_lower:
                                unite = self.clean_value(val)
                            elif 'condition' in col_lower or 'observation' in col_lower:
                                conditions = self.clean_value(val)
                            # Détecter le statut
                            elif 'statut' in col_lower:
                                statut_raw = self.clean_value(val)
                                if statut_raw and str(statut_raw).upper() in ['R', 'E', 'R*']:
                                    statut = str(statut_raw).upper()

                    # Traiter base_remb = 0 comme None (pas de prix réel)
                    if base_remb is not None and base_remb == 0:
                        base_remb = None

                    # Détecter les section headers placés en col CODE au lieu de col LIBELLE
                    # Ex: "SOINS INFIRMIERS ET ACTES MEDICAUX" en col A, col B vide
                    import re as _re2
                    if code and not libelle and base_remb is None:
                        code_str = str(code).strip()
                        # Un vrai code médical matche [A-Z]\d{2,3} (ex: S100, P152, Q300)
                        is_real_code = bool(_re2.match(r'^[A-Z]\d{2,3}$', code_str))
                        if not is_real_code and code_str.upper() != "CODE DE L'ACTE":
                            # C'est un section header en col A
                            libelle = code
                            code = None

                    # Détecte les lignes de catégorie/sous-section (pas de code)
                    if libelle and code is None:
                        libelle_stripped = libelle.strip()
                        libelle_upper = libelle_stripped.upper()

                        # Ignorer les en-têtes répétés
                        if libelle_upper == "LIBELLE DE L'ACTE":
                            continue

                        # Détecter si c'est un texte de section ou une note/condition
                        is_note = (
                            len(libelle_stripped) > 100
                            or libelle_stripped.startswith('Les cotations')
                            or libelle_stripped.startswith('En cas ')
                            or libelle_stripped.startswith('Cette cotation')
                            or libelle_stripped.startswith('Si ')
                            or libelle_stripped.startswith('La cotation')
                            or libelle_stripped.startswith('Les coefficients')
                        )

                        if is_note:
                            # C'est une note/condition — s'applique aux actes adjacents
                            current_note = libelle_stripped
                        elif base_remb is None or base_remb == 0:
                            # C'est un header de section
                            # Déterminer si c'est une section majeure ou une sous-section
                            # Section majeure: souvent en MAJUSCULES, ou premier header sous une feuille
                            is_major = (
                                libelle_upper == libelle_stripped  # Tout en majuscules
                                or (current_section is None and current_subsection is None)  # Premier header
                                or libelle_stripped.startswith('TITRE ')
                            )

                            if is_major:
                                current_section = libelle_stripped
                                current_subsection = None
                                current_note = None
                            else:
                                current_subsection = libelle_stripped
                                current_note = None

                            # Émettre le header comme un acte sans code pour l'affichage
                            # (section divider dans le frontend)
                            category_name = current_section or current_subsection
                            desc_parts = []
                            if current_section:
                                desc_parts.append(current_section)
                            if current_subsection:
                                desc_parts.append(current_subsection)
                            description = ' > '.join(desc_parts) if desc_parts else None

                            header_entry = {
                                'type': acte_type,
                                'category_name': category_name,
                                'code': None,
                                'libelle': libelle_stripped,
                                'description': description,
                                'base_remboursement': None,
                                'taux_prise_en_charge': None,
                                'unite': None,
                                'conditions': None,
                                'statut_remboursement': None,
                                'source_sheet': sheet_name,
                                'is_section_header': True,
                            }
                            if niveaux_prestataire and len(niveaux_prestataire) > 0:
                                # Only emit once (for first niveau)
                                results.append({
                                    **header_entry,
                                    'type_prestataire': niveaux_prestataire[0],
                                    'niveaux_prestataire': niveaux_prestataire,
                                })
                            else:
                                results.append({
                                    **header_entry,
                                    'type_prestataire': None,
                                    'niveaux_prestataire': None,
                                })
                        continue

                    if libelle and (base_remb is not None or code):
                        # Ignorer les lignes qui sont des en-têtes répétés
                        if code and str(code).upper() == "CODE DE L'ACTE":
                            continue
                        if libelle and str(libelle).upper() == "LIBELLE DE L'ACTE":
                            continue

                        # Validation prix: si base_remb < 2, c'est probablement un taux mal identifié
                        if base_remb is not None and 0 < base_remb < 2:
                            if taux is None:
                                taux = base_remb
                            base_remb = None

                        # Normaliser le taux en pourcentage
                        taux = self.normalize_taux(taux)

                        # Construire la description depuis la hiérarchie de sections
                        desc_parts = []
                        if current_section:
                            desc_parts.append(current_section)
                        if current_subsection:
                            desc_parts.append(current_subsection)
                        description = ' > '.join(desc_parts) if desc_parts else None

                        # Ajouter la note comme condition si présente
                        if current_note and not conditions:
                            conditions = current_note

                        # Le nom de catégorie = sous-section si elle existe, sinon section, sinon défaut (sheet)
                        category_name = current_subsection or current_section or default_section

                        # Construire l'entrée de résultat
                        entry = {
                            'type': acte_type,
                            'category_name': category_name,
                            'code': code,
                            'libelle': libelle,
                            'description': description,
                            'base_remboursement': base_remb,
                            'taux_prise_en_charge': taux,
                            'unite': unite,
                            'conditions': conditions,
                            'statut_remboursement': statut,
                            'source_sheet': sheet_name
                        }

                        # Si plusieurs niveaux (ex: CHU et INH), créer une entrée par niveau
                        if niveaux_prestataire and len(niveaux_prestataire) > 0:
                            for niveau in niveaux_prestataire:
                                niveau_entry = {
                                    **entry,
                                    'type_prestataire': niveau,
                                    'niveaux_prestataire': niveaux_prestataire,
                                }
                                # Override base_remboursement avec le prix spécifique au niveau
                                if multi_provider_cols and niveau in multi_provider_cols:
                                    niv_cols = multi_provider_cols[niveau]
                                    # Priorité: PBR spécifique > prix spécifique > base_remb générique
                                    niv_pbr = self.parse_decimal(row.get(niv_cols.get('pbr_col'))) if 'pbr_col' in niv_cols else None
                                    niv_prix = self.parse_decimal(row.get(niv_cols.get('prix_col'))) if 'prix_col' in niv_cols else None
                                    niv_base = niv_pbr if niv_pbr is not None else niv_prix
                                    # Traiter 0 comme None (acte non disponible pour ce niveau)
                                    if niv_base is not None and niv_base == 0:
                                        niv_base = None
                                    niveau_entry['base_remboursement'] = niv_base
                                results.append(niveau_entry)
                        else:
                            # Pas de niveau identifié, ajouter sans niveau
                            results.append({
                                **entry,
                                'type_prestataire': None,
                                'niveaux_prestataire': None,
                            })

            logger.info(f"Parsed {len(results)} actes labo/imagerie")

        except Exception as e:
            logger.error(f"Erreur parsing labo/imagerie: {e}")
            raise

        return results

    def parse_non_ionisants(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse le fichier des actes non ionisants.
        Structuré hiérarchiquement: Titre > Chapitre > Sous-section > Actes

        Structure des lignes:
        - Code vide + "TITRE I/II/III..." = Titre (niveau 1)
        - Code vide + "CHAPITRE" = Chapitre (niveau 2)
        - Code vide + texte descriptif = Sous-section ou préfixe
          - Texte court terminé par ":" (ex: "1° Membre supérieur :") → préfixe de libellé
          - Texte long (ex: "Traitement orthopédique complet...") → contexte descriptif + préfixe
        - Code présent = Acte médical

        Enrichissement:
        - libelle = "{prefix} - {libelle_original}" si un préfixe est actif
        - description = "{chapitre} - {titre}" + contexte descriptif si présent
        - type_prestataire extrait du nom de la feuille (CHP, CHR, CHU)
        - statut_remboursement (R, E, R*) depuis la colonne STATUT
        """
        import re

        logger.info(f"Parsing fichier non ionisants: {file_path}")
        results = []

        try:
            xlsx = pd.ExcelFile(file_path)
            sheet_names = xlsx.sheet_names
            logger.info(f"Feuilles trouvées: {sheet_names}")

            for sheet_name in sheet_names:
                # Extraire le niveau de prestataire depuis le nom de la feuille
                sheet_info = self.parse_sheet_name(sheet_name)
                sheet_niveaux = sheet_info.get('niveaux')
                sheet_type_prestataire = sheet_niveaux[0] if sheet_niveaux else None

                # Détecter la structure (header_row peut être 0 ou 1 selon la feuille)
                structure = self._detect_sheet_structure(file_path, sheet_name)
                header_row = structure.get('header_row', 0)

                try:
                    df = self.read_excel_with_merged_cells(file_path, sheet_name=sheet_name, header_row=header_row)
                except Exception as e:
                    logger.warning(f"Erreur lecture feuille {sheet_name}: {e}, utilisation de pandas standard")
                    df = pd.read_excel(file_path, sheet_name=sheet_name, header=header_row)

                if df.empty:
                    continue

                # Normaliser les colonnes en string
                df.columns = [str(c).strip() if not pd.isna(c) else f'col_{i}' for i, c in enumerate(df.columns)]

                # Contexte hiérarchique
                current_titre = None
                current_chapitre = None
                # Préfixe de libellé: texte descriptif qui s'applique aux actes suivants
                # Ex: "Traitement orthopédique complet..." puis "1° Membre supérieur :"
                current_context = None  # Texte descriptif long (note, méthode)
                current_prefix = None   # Sous-section courte (ex: "1° Membre supérieur")
                current_code_letter = None  # Lettre courante des codes (A, B, C...)
                titre_pending = False  # True si un TITRE a été défini mais pas encore associé à un code

                for idx, row in df.iterrows():
                    code = None
                    libelle = None
                    base_remb = None
                    taux = None
                    statut = None

                    for col in df.columns:
                        val = row.get(col)
                        col_lower = col.lower()

                        if 'code' in col_lower and ('acte' in col_lower or col_lower.startswith('code')):
                            code = self.clean_value(val)
                        elif 'code' in col_lower:
                            code = self.clean_value(val)
                        elif 'libelle' in col_lower and 'acte' in col_lower:
                            libelle = self.clean_value(val)
                        elif 'libelle' in col_lower or 'designation' in col_lower:
                            libelle = self.clean_value(val)
                        elif 'acte' in col_lower and code is None and libelle is None:
                            libelle = self.clean_value(val)
                        elif ('prix' in col_lower or 'base' in col_lower or 'remboursement' in col_lower or 'tarif' in col_lower) and 'taux' not in col_lower:
                            base_remb = self.parse_decimal(val)
                        elif 'taux' in col_lower:
                            taux = self.parse_decimal(val)
                        elif 'statut' in col_lower:
                            statut_raw = self.clean_value(val)
                            if statut_raw and str(statut_raw).upper() in ['R', 'E', 'R*', 'EP']:
                                statut = str(statut_raw).upper()

                    # Ignorer les lignes qui sont des en-têtes répétés
                    if code and str(code).upper() == "CODE DE L'ACTE":
                        continue
                    if libelle and str(libelle).upper() == "LIBELLE DE L'ACTE":
                        continue

                    # Traitement hiérarchique quand le code est vide
                    if not code and libelle:
                        libelle_stripped = libelle.strip()
                        libelle_upper = libelle_stripped.upper()

                        # Détection d'un TITRE (TITRE I, TITRE II, etc.)
                        if re.match(r'^TITRE\s+[IVX]+\s*[-–—]?\s*', libelle_upper):
                            current_titre = libelle_stripped
                            current_chapitre = None
                            current_context = None
                            current_prefix = None
                            titre_pending = True  # TITRE défini, en attente d'association avec un code
                            continue

                        # Détection d'un CHAPITRE
                        if libelle_upper.startswith('CHAPITRE'):
                            current_chapitre = libelle_stripped
                            current_context = None
                            current_prefix = None
                            continue

                        # Lignes descriptives (pas de prix) : soit un préfixe, soit un contexte
                        if base_remb is None:
                            # Vérifier si c'est un préfixe court (ex: "1° Membre supérieur :", "Humérus :", "Fémur :")
                            # ou un texte numéroté (ex: "1° Membre supérieur")
                            is_short_prefix = (
                                len(libelle_stripped) < 80
                                and (
                                    libelle_stripped.endswith(':')
                                    or re.match(r'^\d+°\s', libelle_stripped)
                                    or re.match(r'^[A-ZÀ-Ÿ][a-zà-ÿ]+\s*:', libelle_stripped)
                                )
                            )

                            if is_short_prefix:
                                # C'est un préfixe de libellé pour les actes suivants
                                current_prefix = libelle_stripped.rstrip(' :')
                            else:
                                # C'est un contexte descriptif (note, méthode, condition)
                                # Il devient aussi le contexte pour les actes suivants
                                current_context = libelle_stripped
                                current_prefix = None  # Reset le prefix quand un nouveau contexte arrive
                            continue

                    # Construire le libellé enrichi et la description
                    if libelle and (base_remb is not None or code):
                        # Détecter un changement de lettre de code → nouvelle section majeure
                        # Chaque lettre (A, B, C, ..., K, L, M) correspond à un TITRE différent
                        # Si le fichier Excel ne contient pas de TITRE explicite entre deux lettres,
                        # on reset le titre pour éviter d'attribuer le mauvais TITRE
                        code_str = str(code) if code is not None else ''
                        if code_str and code_str[0].isalpha():
                            new_letter = code_str[0].upper()
                            if current_code_letter is not None and new_letter != current_code_letter:
                                # La lettre a changé (ex: K→L)
                                if not titre_pending:
                                    # Aucun nouveau TITRE n'a été détecté entre l'ancienne
                                    # et la nouvelle lettre → utiliser le mapping lettre→TITRE
                                    current_titre = self.CODE_LETTER_TITRES.get(new_letter)
                                # Reset le contexte pour la nouvelle section
                                current_context = None
                                current_prefix = None
                            elif current_code_letter is None and not titre_pending:
                                # Premier code sans TITRE explicite → utiliser le mapping
                                current_titre = self.CODE_LETTER_TITRES.get(new_letter, current_titre)
                            current_code_letter = new_letter
                            titre_pending = False  # Le TITRE (s'il existait) est maintenant associé

                        # Validation prix: si base_remb < 2, c'est probablement un taux mal identifié
                        if base_remb is not None and 0 < base_remb < 2:
                            if taux is None:
                                taux = base_remb
                            base_remb = None

                        # Normaliser le taux en pourcentage
                        taux = self.normalize_taux(taux)

                        # Construire le libellé: "{prefix} - {libelle}"
                        enriched_libelle = libelle.strip()
                        if current_prefix:
                            enriched_libelle = f"{current_prefix} - {enriched_libelle}"

                        # Construire la description: "{chapitre} - {titre}" + contexte
                        desc_parts = []
                        if current_chapitre:
                            desc_parts.append(current_chapitre)
                        if current_titre:
                            desc_parts.append(current_titre)
                        description = ' - '.join(desc_parts) if desc_parts else None

                        # Ajouter le contexte descriptif s'il existe
                        if current_context:
                            if description:
                                description = f"{description}\n{current_context}"
                            else:
                                description = current_context

                        # Catégorie hiérarchique pour le système de catégories
                        category_parts = []
                        if current_titre:
                            category_parts.append(current_titre)
                        if current_chapitre:
                            category_parts.append(current_chapitre)
                        full_category = ' > '.join(category_parts) if category_parts else 'Non ionisant'

                        results.append({
                            'type': 'NON_IONISANT',
                            'category_name': full_category,
                            'titre': current_titre,
                            'chapitre': current_chapitre,
                            'sous_section': current_prefix or current_context,
                            'type_prestataire': sheet_type_prestataire,
                            'code': code,
                            'libelle': enriched_libelle,
                            'description': description,
                            'base_remboursement': base_remb,
                            'taux_prise_en_charge': taux,
                            'statut_remboursement': statut,
                            'source_sheet': sheet_name
                        })

            logger.info(f"Parsed {len(results)} actes non ionisants")

        except Exception as e:
            logger.error(f"Erreur parsing non ionisants: {e}")
            raise

        return results

    # Mapping colonnes Excel produits → champs internes
    PRODUIT_COL_MAPPING = {
        'code produit': ('code_produit', 'str'),
        'nom du médicament': ('nom_medicament', 'str'),
        'nom du medicament': ('nom_medicament', 'str'),
        'classe pharmacothérapeutique': ('classe_pharmacotherapeutique', 'str'),
        'classe pharmacotherapeutique': ('classe_pharmacotherapeutique', 'str'),
        'dci': ('dci', 'str'),
        'forme pharmaceutique': ('forme', 'str'),
        'forme': ('forme', 'str'),
        'dosage': ('dosage', 'str'),
        'quantité de présentation': ('quantite', 'int'),
        'quantite de presentation': ('quantite', 'int'),
        'quantité': ('quantite', 'int'),
        'quantite': ('quantite', 'int'),
        'qte': ('quantite', 'int'),
        'unité de présentation': ('unite', 'str'),
        'unite de presentation': ('unite', 'str'),
        'unité': ('unite', 'str'),
        'unite': ('unite', 'str'),
        "type d'emballage": ('emballage', 'str'),
        'emballage': ('emballage', 'str'),
        'conditionnement': ('emballage', 'str'),
        'type de médicament': ('type_produit', 'type'),
        'type de medicament': ('type_produit', 'type'),
        'type': ('type_produit', 'type'),
        'prix public': ('prix_public', 'decimal'),
        'pbr': ('base_remboursement', 'decimal'),
        'base de remboursement': ('base_remboursement', 'decimal'),
        'taux': ('taux_remboursement', 'taux'),
        'statut': ('statut_remboursement', 'statut'),
    }

    def _resolve_produit_col(self, col_name: str) -> Optional[tuple]:
        """Résout le mapping d'une colonne produit par nom exact"""
        col_lower = col_name.lower().strip()
        if col_lower in self.PRODUIT_COL_MAPPING:
            return self.PRODUIT_COL_MAPPING[col_lower]
        return None

    def _parse_produit_value(self, value: Any, parse_type: str) -> Any:
        """Parse une valeur selon le type attendu"""
        if parse_type == 'str':
            return self.clean_value(value)
        elif parse_type == 'int':
            return self.parse_int(value)
        elif parse_type == 'decimal':
            return self.parse_decimal(value)
        elif parse_type == 'taux':
            return self.normalize_taux(self.parse_decimal(value))
        elif parse_type == 'type':
            tp = self.clean_value(value)
            if tp and isinstance(tp, str) and tp.upper() in ['GENERIQUE', 'PRINCEPS', 'G', 'P']:
                return 'GENERIQUE' if tp.upper() in ['GENERIQUE', 'G'] else 'PRINCEPS'
            return None
        elif parse_type == 'statut':
            raw = self.clean_value(value)
            if raw and isinstance(raw, str):
                s = raw.strip().upper()
                if s in ('R', 'REMBOURSABLE'):
                    return 'R'
                elif s in ('E', 'EP', 'ENTENTE PREALABLE', 'ENTENTE PRÉALABLE'):
                    return 'EP'
                elif s == 'TPC':
                    return 'TPC'
                return raw.strip()
            return None
        return value

    def parse_produits_sante(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse le fichier des produits de santé remboursables.

        Colonnes attendues:
        Code produit, Nom du médicament, Classe pharmacothérapeutique, DCI,
        Forme pharmaceutique, Dosage, Quantité de présentation, Unité de présentation,
        Type d'emballage, Type de médicament, Prix public, PBR, Taux, Statut
        """
        logger.info(f"Parsing fichier produits santé: {file_path}")
        results = []

        try:
            try:
                df = self.read_excel_with_merged_cells(file_path)
            except Exception as e:
                logger.warning(f"Erreur lecture avec cellules fusionnées: {e}, utilisation de pandas standard")
                df = pd.read_excel(file_path)

            # Normaliser les colonnes
            df.columns = df.columns.str.strip()
            logger.info(f"Colonnes trouvées: {df.columns.tolist()}")

            # Résoudre le mapping colonne → (champ, type) une seule fois
            col_mappings = {}
            unmapped = []
            for col in df.columns:
                mapping = self._resolve_produit_col(col)
                if mapping:
                    col_mappings[col] = mapping
                else:
                    unmapped.append(col)

            if unmapped:
                logger.warning(f"Colonnes non mappées: {unmapped}")

            mapped_fields = {m[0] for m in col_mappings.values()}
            logger.info(f"Champs mappés: {sorted(mapped_fields)}")

            for idx, row in df.iterrows():
                item = {}
                for col, (field, parse_type) in col_mappings.items():
                    val = row.get(col)
                    item[field] = self._parse_produit_value(val, parse_type)

                if item.get('nom_medicament'):
                    results.append({
                        'code_produit': item.get('code_produit'),
                        'nom_medicament': item['nom_medicament'],
                        'dci': item.get('dci'),
                        'classe_pharmacotherapeutique': item.get('classe_pharmacotherapeutique'),
                        'forme': item.get('forme'),
                        'dosage': item.get('dosage'),
                        'quantite': item.get('quantite'),
                        'unite': item.get('unite'),
                        'emballage': item.get('emballage'),
                        'type_produit': item.get('type_produit'),
                        'prix_public': item.get('prix_public'),
                        'base_remboursement': item.get('base_remboursement'),
                        'taux_remboursement': item.get('taux_remboursement'),
                        'statut_remboursement': item.get('statut_remboursement'),
                    })

            logger.info(f"Parsed {len(results)} produits de santé")

        except Exception as e:
            logger.error(f"Erreur parsing produits santé: {e}")
            raise

        return results

    def parse_actes_specifiques(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Parse le fichier DOCX des actes spécifiques (oxygénothérapie et réanimation).

        Structure du fichier:
        - Tableaux avec colonnes: CODE, LIBELLE, PRIX DE L'ACTE, PBR, TAUX, STATUT
        - Deux types d'actes: OXYGENE et REA (réanimation)
        """
        from docx import Document

        results = []

        try:
            doc = Document(file_path)
            logger.info(f"Parsing fichier DOCX: {file_path}")

            # Déterminer le type d'acte en fonction des paragraphes précédant chaque tableau
            current_type = None
            element_index = 0

            # Parcourir tous les éléments du document dans l'ordre
            for element in doc.element.body:
                if element.tag.endswith('p'):  # Paragraphe
                    # Trouver le paragraphe correspondant
                    for para in doc.paragraphs:
                        if para._element == element:
                            text = para.text.strip().upper()
                            if 'OXYGENO' in text or 'OXYGENE' in text:
                                current_type = 'OXYGENE'
                            elif 'REANIMATION' in text or 'REA' in text:
                                current_type = 'REA'
                            break

                elif element.tag.endswith('tbl'):  # Tableau
                    # Trouver le tableau correspondant
                    for table in doc.tables:
                        if table._element == element:
                            # Parser le tableau
                            for row_idx, row in enumerate(table.rows):
                                # Ignorer l'en-tête
                                if row_idx == 0:
                                    continue

                                cells = [cell.text.strip() for cell in row.cells]

                                # Format: CODE, LIBELLE, PRIX ACTE, PBR, TAUX, STATUT
                                if len(cells) >= 5:
                                    code = self.clean_value(cells[0]) if len(cells) > 0 else None
                                    libelle = self.clean_value(cells[1]) if len(cells) > 1 else None
                                    # Prix de l'acte (colonne 2) - souvent vide
                                    prix_acte = self.parse_decimal(cells[2]) if len(cells) > 2 else None
                                    # PBR (colonne 3)
                                    base_remb = self.parse_decimal(cells[3]) if len(cells) > 3 else None
                                    # Taux (colonne 4) - enlever le %
                                    taux_str = cells[4] if len(cells) > 4 else None
                                    taux = None
                                    if taux_str:
                                        taux_str = taux_str.replace('%', '').strip()
                                        taux = self.parse_decimal(taux_str)
                                    # Statut (colonne 5)
                                    statut = self.clean_value(cells[5]) if len(cells) > 5 else None

                                    if code and libelle:
                                        results.append({
                                            'type_acte': current_type,
                                            'code': code,
                                            'libelle': libelle,
                                            'prix_acte': prix_acte,
                                            'base_remboursement': base_remb,
                                            'taux_prise_en_charge': taux,
                                            'statut': statut
                                        })
                            break

            logger.info(f"Parsed {len(results)} actes spécifiques (OXYGENE/REA)")

        except Exception as e:
            logger.error(f"Erreur parsing actes spécifiques: {e}")
            raise

        return results
