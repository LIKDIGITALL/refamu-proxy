export interface Tarif {
  id: number;
  entity_type: string;
  entity_code: string;
  type_prestataire: string | null;
  base_remboursement: number | null;
  taux_remboursement: string | null;
  part_inam: number | null;
  part_assure: number | null;
  date_debut: string | null;
  date_fin: string | null;
  active: boolean;
}

export interface Acte {
  id: number;
  code: string;
  libelle: string | null;
  statut: string | null;
  article: string | null;
  chapitre: string | null;
  titre: string | null;
  extra_info: Record<string, string> | null;
  tarifs: Tarif[];
  first_seen_at: string | null;
  last_seen_at: string | null;
}

export interface Produit {
  id: number;
  code: string;
  nom_commercial: string | null;
  dci: string | null;
  forme: string | null;
  type_medicament: string | null;
  dosage: string | null;
  groupe_therapeutique: string | null;
  type_emballage: string | null;
  quantite: string | null;
  statut: string | null;
  extra_info: Record<string, string> | null;
  tarifs: Tarif[];
  first_seen_at: string | null;
  last_seen_at: string | null;
}

export interface SejourHospitalier {
  id: number;
  type_prestataire: string;
  salle_hospitalisation: string;
  libelle_duree_sejour: string;
  jour_debut: number;
  jour_fin: number | null;
  base_remboursement: number;
  taux_prise_en_charge: number;
}

export interface Prestataire {
  id: number;
  code: string;
  nom: string;
  type_prestataire: string | null;
  region: string | null;
  statut: string | null;
  telephone: string | null;
  extra_info: Record<string, string> | null;
  first_seen_at: string | null;
  last_seen_at: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
