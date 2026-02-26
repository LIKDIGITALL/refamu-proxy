// TNS Referential Types
// Based on the TNS API v2 response shapes

export interface TnsCategory {
  id: number;
  code: string | null;
  nom: string;
  description: string | null;
  parent_id: number | null;
  type: string | null;
  children?: TnsCategory[];
  actes_count?: number;
}

export interface TnsActeTarif {
  id: number;
  acte_id: number;
  type_prestataire: string;
  base_remboursement: number | null;
  taux_prise_en_charge: number | null;
  statut_remboursement: string | null;
  actif: boolean;
}

export interface TnsActe {
  id: number;
  code: string;
  libelle: string | null;
  description: string | null;
  category_id: number | null;
  unite: string | null;
  conditions: string | null;
  is_section_header: boolean;
  ordre: number | null;
  actif: boolean;
  source_file: string | null;
  created_at: string | null;
  tarifs_prestataire: TnsActeTarif[];
  category_nom?: string | null;
  category_type?: string | null;
  groupes?: { id: number; nom: string; source_type: string }[];
  hospitalisation?: {
    id: number;
    salle_hospitalisation: string | null;
    type_commodite: string | null;
    bed_min: number | null;
    bed_max: number | null;
    duree_sejour: string | null;
    jour_debut: number | null;
    jour_fin: number | null;
  };
}

export interface TnsProduit {
  id: number;
  code_produit: string | null;
  nom_medicament: string | null;
  dci: string | null;
  classe_pharmacotherapeutique: string | null;
  forme: string | null;
  dosage: string | null;
  quantite: string | null;
  unite: string | null;
  emballage: string | null;
  type_produit: string | null;
  prix_public: number | null;
  base_remboursement: number | null;
  taux_remboursement: number | null;
  statut_remboursement: string | null;
  actif: boolean;
  created_at: string | null;
}

export interface TnsGroupe {
  id: number;
  nom: string;
  description: string | null;
  parent_id: number | null;
  source_type: string | null;
  level: number;
  ordre: number;
  visible: boolean;
  children?: TnsGroupe[];
  actes_count?: number;
  breadcrumb?: { id: number; nom: string }[];
}

export interface TnsStats {
  categories: number;
  actes: number;
  actes_total: number;
  tarifs_prestataire: number;
  produits_sante: number;
  groupes: number;
  historique_prix_actes: number;
  historique_prix_produits: number;
  actes_par_type: Record<string, number>;
}

export interface TnsHospitalisationOptions {
  types_prestataire: string[];
  types_commodite: string[];
  nombre_lits_options: number[];
}

export interface TnsHospitalisationResult {
  details_jour_par_jour: {
    jour: number;
    base_remboursement_jour: number;
    taux_prise_en_charge: number;
    part_amu: number;
    part_assure: number;
  }[];
  total: {
    duree_sejour: number;
    total_base_remboursement: number;
    total_part_amu: number;
    total_part_assure: number;
    prix_journalier_prestataire: number | null;
    total_prestataire: number | null;
    depassement: number | null;
  };
}

export interface TnsSearchResult {
  actes: TnsActe[];
  produits: TnsProduit[];
  total_actes: number;
  total_produits: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
