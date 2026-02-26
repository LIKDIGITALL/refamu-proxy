// ---------------------------------------------------------------------------
// Admin model registry — mirrors backend MODEL_REGISTRY
// ---------------------------------------------------------------------------

export interface ColumnDef {
  key: string;
  label: string;
  type?: 'text' | 'number' | 'boolean' | 'date';
}

export interface FormFieldDef {
  key: string;
  label: string;
  type: 'text' | 'number' | 'select' | 'searchable-select' | 'textarea' | 'boolean' | 'json';
  required?: boolean;
  options?: string[];
  /** API endpoint returning string[] for dynamic options (searchable-select) */
  optionsEndpoint?: string;
}

/** Tarif linkage config: how to fetch pricing for this model */
export interface TarifConfig {
  /** entity_type value in Tarif table (e.g. "acte", "medicament") */
  entityType: string;
  /** field on the item that holds the entity code */
  codeField: string;
}

export interface ModelConfig {
  slug: string;
  label: string;
  labelPlural: string;
  group: 'cnss' | 'tns';
  columns: ColumnDef[];
  formFields: FormFieldDef[];
  searchPlaceholder: string;
  /** If set, detail page shows tarifs section */
  tarif?: TarifConfig;
  /** Optional sidebar filter endpoint (returns string[] for grouping, e.g. chapitres) */
  categoryField?: string;
  categoryEndpoint?: string;
  categoryLabel?: string;
}

export const MODEL_REGISTRY: Record<string, ModelConfig> = {
  actes: {
    slug: 'actes',
    label: 'Acte Médical',
    labelPlural: 'Actes Médicaux',
    group: 'cnss',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'libelle', label: 'Libellé' },
      { key: 'chapitre', label: 'Chapitre' },
      { key: 'statut', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'libelle', label: 'Libellé', type: 'text', required: true },
      { key: 'statut', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/actes/statuts' },
      { key: 'article', label: 'Article', type: 'text' },
      { key: 'chapitre', label: 'Chapitre', type: 'searchable-select', optionsEndpoint: '/api/v2/db/actes/chapitres' },
      { key: 'titre', label: 'Titre', type: 'text' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou libellé...',
    tarif: { entityType: 'acte', codeField: 'code' },
    categoryField: 'chapitre',
    categoryEndpoint: '/api/v2/db/actes/chapitres',
    categoryLabel: 'Chapitre',
  },
  produits: {
    slug: 'produits',
    label: 'Produit Pharmaceutique',
    labelPlural: 'Produits Pharmaceutiques',
    group: 'cnss',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'nom_commercial', label: 'Nom commercial' },
      { key: 'dci', label: 'DCI' },
      { key: 'forme', label: 'Forme' },
      { key: 'statut', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'nom_commercial', label: 'Nom commercial', type: 'text', required: true },
      { key: 'dci', label: 'DCI', type: 'text' },
      { key: 'forme', label: 'Forme', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/formes' },
      { key: 'type_medicament', label: 'Type', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/types' },
      { key: 'dosage', label: 'Dosage', type: 'text' },
      { key: 'groupe_therapeutique', label: 'Groupe thérapeutique', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/groupes-therapeutiques' },
      { key: 'type_emballage', label: 'Type emballage', type: 'text' },
      { key: 'quantite', label: 'Quantité', type: 'text' },
      { key: 'statut', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/statuts' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code, nom ou DCI...',
    tarif: { entityType: 'medicament', codeField: 'code' },
  },
  tarifs: {
    slug: 'tarifs',
    label: 'Tarif',
    labelPlural: 'Tarifs',
    group: 'cnss',
    columns: [
      { key: 'entity_type', label: 'Type entité' },
      { key: 'entity_code', label: 'Code entité' },
      { key: 'type_prestataire', label: 'Type prestataire' },
      { key: 'base_remboursement', label: 'Base remb.', type: 'number' },
      { key: 'taux_remboursement', label: 'Taux remb.' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'entity_type', label: 'Type entité', type: 'select', required: true, options: ['acte', 'medicament'] },
      { key: 'entity_code', label: 'Code entité', type: 'text', required: true },
      { key: 'type_prestataire', label: 'Type prestataire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/types-prestataire' },
      { key: 'base_remboursement', label: 'Base remboursement', type: 'number' },
      { key: 'taux_remboursement', label: 'Taux remboursement', type: 'text' },
      { key: 'part_inam', label: 'Part CNSS', type: 'number' },
      { key: 'part_assure', label: 'Part assuré', type: 'number' },
      { key: 'date_debut', label: 'Date début', type: 'text' },
      { key: 'date_fin', label: 'Date fin', type: 'text' },
    ],
    searchPlaceholder: 'Rechercher par code entité...',
  },
  sejours: {
    slug: 'sejours',
    label: 'Séjour Hospitalier',
    labelPlural: 'Séjours Hospitaliers',
    group: 'cnss',
    columns: [
      { key: 'type_prestataire', label: 'Type prestataire' },
      { key: 'salle_hospitalisation', label: 'Salle' },
      { key: 'libelle_duree_sejour', label: 'Durée' },
      { key: 'base_remboursement', label: 'Base remb.', type: 'number' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'type_prestataire', label: 'Type prestataire', type: 'searchable-select', required: true, optionsEndpoint: '/api/v2/db/sejours/types-prestataire' },
      { key: 'salle_hospitalisation', label: 'Salle hospitalisation', type: 'searchable-select', required: true, optionsEndpoint: '/api/v2/db/sejours/salles' },
      { key: 'libelle_duree_sejour', label: 'Libellé durée séjour', type: 'searchable-select', optionsEndpoint: '/api/v2/db/sejours/durees' },
      { key: 'jour_debut', label: 'Jour début', type: 'number' },
      { key: 'jour_fin', label: 'Jour fin', type: 'number' },
      { key: 'base_remboursement', label: 'Base remboursement', type: 'number' },
      { key: 'taux_prise_en_charge', label: 'Taux prise en charge', type: 'number' },
    ],
    searchPlaceholder: 'Rechercher par type ou salle...',
  },
  prestataires: {
    slug: 'prestataires',
    label: 'Prestataire',
    labelPlural: 'Prestataires',
    group: 'cnss',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'nom', label: 'Nom' },
      { key: 'type_prestataire', label: 'Type' },
      { key: 'region', label: 'Région' },
      { key: 'statut', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'nom', label: 'Nom', type: 'text', required: true },
      { key: 'type_prestataire', label: 'Type prestataire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/types' },
      { key: 'region', label: 'Région', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/regions' },
      { key: 'statut', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/statuts' },
      { key: 'telephone', label: 'Téléphone', type: 'text' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou nom...',
  },
  prescripteurs: {
    slug: 'prescripteurs',
    label: 'Prescripteur',
    labelPlural: 'Prescripteurs',
    group: 'cnss',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'nom', label: 'Nom' },
      { key: 'prenom', label: 'Prénom' },
      { key: 'specialite', label: 'Spécialité' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'nom', label: 'Nom', type: 'text', required: true },
      { key: 'prenom', label: 'Prénom', type: 'text' },
      { key: 'specialite', label: 'Spécialité', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prescripteurs/specialites' },
      { key: 'corps', label: 'Corps', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prescripteurs/corps' },
      { key: 'telephone', label: 'Téléphone', type: 'text' },
      { key: 'telephone2', label: 'Téléphone 2', type: 'text' },
      { key: 'email', label: 'Email', type: 'text' },
      { key: 'adresse', label: 'Adresse', type: 'textarea' },
      { key: 'fax', label: 'Fax', type: 'text' },
      { key: 'num_carte_identite', label: 'N° carte identité', type: 'text' },
      { key: 'statut', label: 'Statut', type: 'number' },
    ],
    searchPlaceholder: 'Rechercher par code, nom ou prénom...',
  },
  'tns-categories': {
    slug: 'tns-categories',
    label: 'Catégorie TNS',
    labelPlural: 'Catégories TNS',
    group: 'tns',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'nom', label: 'Nom' },
      { key: 'type', label: 'Type' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'nom', label: 'Nom', type: 'text', required: true },
      { key: 'description', label: 'Description', type: 'textarea' },
      { key: 'parent_id', label: 'ID parent', type: 'number' },
      { key: 'type', label: 'Type', type: 'text' },
    ],
    searchPlaceholder: 'Rechercher par code ou nom...',
  },
  'tns-actes': {
    slug: 'tns-actes',
    label: 'Acte TNS',
    labelPlural: 'Actes TNS',
    group: 'tns',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'libelle', label: 'Libellé' },
      { key: 'actif', label: 'Actif', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'libelle', label: 'Libellé', type: 'text', required: true },
      { key: 'description', label: 'Description', type: 'textarea' },
      { key: 'category_id', label: 'ID catégorie', type: 'number' },
      { key: 'unite', label: 'Unité', type: 'text' },
      { key: 'conditions', label: 'Conditions', type: 'textarea' },
      { key: 'is_section_header', label: 'En-tête de section', type: 'boolean' },
      { key: 'ordre', label: 'Ordre', type: 'number' },
      { key: 'actif', label: 'Actif', type: 'boolean' },
      { key: 'source_file', label: 'Fichier source', type: 'text' },
    ],
    searchPlaceholder: 'Rechercher par code ou libellé...',
  },
  'tns-tarifs': {
    slug: 'tns-tarifs',
    label: 'Tarif TNS',
    labelPlural: 'Tarifs TNS',
    group: 'tns',
    columns: [
      { key: 'acte_id', label: 'ID acte', type: 'number' },
      { key: 'type_prestataire', label: 'Type prestataire' },
      { key: 'base_remboursement', label: 'Base remb.', type: 'number' },
      { key: 'statut_remboursement', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'acte_id', label: 'ID acte', type: 'number', required: true },
      { key: 'type_prestataire', label: 'Type prestataire', type: 'text', required: true },
      { key: 'base_remboursement', label: 'Base remboursement', type: 'number' },
      { key: 'taux_prise_en_charge', label: 'Taux prise en charge', type: 'number' },
      { key: 'statut_remboursement', label: 'Statut remboursement', type: 'text' },
      { key: 'actif', label: 'Actif', type: 'boolean' },
    ],
    searchPlaceholder: 'Rechercher par type prestataire...',
  },
  'tns-hospitalisation': {
    slug: 'tns-hospitalisation',
    label: 'Séjour Hospitalier TNS',
    labelPlural: 'Séjours Hospitaliers TNS',
    group: 'tns',
    columns: [
      { key: 'type_prestataire', label: 'Type prestataire' },
      { key: 'libelle', label: 'Libellé' },
      { key: 'salle_hospitalisation', label: 'Salle' },
      { key: 'type_commodite', label: 'Commodité' },
      { key: 'base_remboursement', label: 'Base remb.', type: 'number' },
      { key: 'duree_sejour', label: 'Durée' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'acte_id', label: 'ID acte', type: 'number', required: true },
      { key: 'salle_hospitalisation', label: 'Salle hospitalisation', type: 'text' },
      { key: 'type_commodite', label: 'Type commodité', type: 'text' },
      { key: 'bed_min', label: 'Lits min', type: 'number' },
      { key: 'bed_max', label: 'Lits max', type: 'number' },
      { key: 'duree_sejour', label: 'Durée séjour', type: 'text' },
      { key: 'jour_debut', label: 'Jour début', type: 'number' },
      { key: 'jour_fin', label: 'Jour fin', type: 'number' },
    ],
    searchPlaceholder: 'Rechercher par salle, commodité ou type prestataire...',
  },
  'tns-produits': {
    slug: 'tns-produits',
    label: 'Produit TNS',
    labelPlural: 'Produits TNS',
    group: 'tns',
    columns: [
      { key: 'code_produit', label: 'Code' },
      { key: 'nom_medicament', label: 'Nom' },
      { key: 'dci', label: 'DCI' },
      { key: 'forme', label: 'Forme' },
      { key: 'actif', label: 'Actif', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code_produit', label: 'Code produit', type: 'text', required: true },
      { key: 'nom_medicament', label: 'Nom médicament', type: 'text', required: true },
      { key: 'dci', label: 'DCI', type: 'text' },
      { key: 'classe_pharmacotherapeutique', label: 'Classe pharmaco.', type: 'text' },
      { key: 'forme', label: 'Forme', type: 'text' },
      { key: 'dosage', label: 'Dosage', type: 'text' },
      { key: 'quantite', label: 'Quantité', type: 'text' },
      { key: 'unite', label: 'Unité', type: 'text' },
      { key: 'emballage', label: 'Emballage', type: 'text' },
      { key: 'type_produit', label: 'Type produit', type: 'text' },
      { key: 'prix_public', label: 'Prix public', type: 'number' },
      { key: 'base_remboursement', label: 'Base remboursement', type: 'number' },
      { key: 'taux_remboursement', label: 'Taux remboursement', type: 'number' },
      { key: 'statut_remboursement', label: 'Statut remboursement', type: 'text' },
      { key: 'actif', label: 'Actif', type: 'boolean' },
    ],
    searchPlaceholder: 'Rechercher par code, nom ou DCI...',
  },
  'tns-groupes': {
    slug: 'tns-groupes',
    label: 'Groupe TNS',
    labelPlural: 'Groupes TNS',
    group: 'tns',
    columns: [
      { key: 'nom', label: 'Nom' },
      { key: 'source_type', label: 'Type source' },
      { key: 'level', label: 'Niveau', type: 'number' },
      { key: 'visible', label: 'Visible', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'nom', label: 'Nom', type: 'text', required: true },
      { key: 'description', label: 'Description', type: 'textarea' },
      { key: 'parent_id', label: 'ID parent', type: 'number' },
      { key: 'source_type', label: 'Type source', type: 'text' },
      { key: 'level', label: 'Niveau', type: 'number' },
      { key: 'ordre', label: 'Ordre', type: 'number' },
      { key: 'visible', label: 'Visible', type: 'boolean' },
    ],
    searchPlaceholder: 'Rechercher par nom...',
  },
};

export function getModelConfig(slug: string): ModelConfig | undefined {
  return MODEL_REGISTRY[slug];
}

export function getModelsByGroup(group: 'cnss' | 'tns'): ModelConfig[] {
  return Object.values(MODEL_REGISTRY).filter((m) => m.group === group);
}
