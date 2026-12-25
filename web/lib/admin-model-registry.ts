// ---------------------------------------------------------------------------
// Admin model registry — mirrors backend MODEL_REGISTRY
// ---------------------------------------------------------------------------

export interface ColumnDef {
  key: string;
  label: string;
  type?: 'text' | 'number' | 'boolean' | 'date' | 'currency' | 'percent';
}

export interface GroupFieldDef {
  key: string;
  label: string;
}

export interface FormFieldDef {
  key: string;
  label: string;
  type: 'text' | 'number' | 'select' | 'searchable-select' | 'textarea' | 'boolean' | 'json';
  required?: boolean;
  options?: (string | { value: string; label: string })[];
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
  group: 'cnss' | 'tns' | 'patients' | 'referentiels' | 'medical';
  columns: ColumnDef[];
  formFields: FormFieldDef[];
  searchPlaceholder: string;
  /** If set, detail page shows tarifs section */
  tarif?: TarifConfig;
  /** Optional sidebar filter endpoint (returns string[] for grouping, e.g. chapitres) */
  categoryField?: string;
  categoryEndpoint?: string;
  categoryLabel?: string;
  /** Whether deletion is allowed (default: true) */
  canDelete?: boolean;
  /** Hide the ID column in the list table (default: false) */
  hideId?: boolean;
  /** Optional table grouping fields */
  groupFields?: GroupFieldDef[];
}

export const MODEL_REGISTRY: Record<string, ModelConfig> = {
  actes: {
    slug: 'actes',
    label: 'Acte Médical',
    labelPlural: 'Actes Médicaux',
    group: 'cnss',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'label', label: 'Libellé' },
      { key: 'category', label: 'Chapitre' },
      { key: 'status', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'label', label: 'Libellé', type: 'text', required: true },
      { key: 'status', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/actes/statuts' },
      { key: 'group_code', label: 'Article', type: 'text' },
      { key: 'category', label: 'Chapitre', type: 'searchable-select', optionsEndpoint: '/api/v2/db/actes/chapitres' },
      { key: 'group', label: 'Titre', type: 'text' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou libellé...',
    tarif: { entityType: 'acte', codeField: 'code' },
    categoryField: 'category',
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
      { key: 'label', label: 'Nom commercial' },
      { key: 'dci', label: 'DCI' },
      { key: 'form', label: 'Forme' },
      { key: 'status', label: 'Statut' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'label', label: 'Nom commercial', type: 'text', required: true },
      { key: 'dci', label: 'DCI', type: 'text' },
      { key: 'form', label: 'Forme', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/formes' },
      { key: 'drug_type', label: 'Type', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/types' },
      { key: 'dosage', label: 'Dosage', type: 'text' },
      { key: 'therapeutic_group', label: 'Groupe thérapeutique', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/groupes-therapeutiques' },
      { key: 'packaging', label: 'Type emballage', type: 'text' },
      { key: 'quantity', label: 'Quantité', type: 'text' },
      { key: 'status', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/produits/statuts' },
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
      { key: 'provider_type', label: 'Type prestataire' },
      { key: 'base_price', label: 'Base remb.', type: 'number' },
      { key: 'rate', label: 'Taux remb.' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'entity_type', label: 'Type entité', type: 'select', required: true, options: ['acte', 'medicament'] },
      { key: 'entity_code', label: 'Code entité', type: 'text', required: true },
      { key: 'provider_type', label: 'Type prestataire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/types-prestataire' },
      { key: 'base_price', label: 'Base remboursement', type: 'number' },
      { key: 'rate', label: 'Taux remboursement', type: 'text' },
      { key: 'inam_share', label: 'Part CNSS', type: 'number' },
      { key: 'insured_share', label: 'Part assuré', type: 'number' },
      { key: 'start_date', label: 'Date début', type: 'text' },
      { key: 'end_date', label: 'Date fin', type: 'text' },
    ],
    searchPlaceholder: 'Rechercher par code entité...',
  },
  sejours: {
    slug: 'sejours',
    label: 'Séjour Hospitalier',
    labelPlural: 'Séjours Hospitaliers',
    group: 'cnss',
    columns: [
      { key: 'provider_type', label: 'Type prestataire' },
      { key: 'provider_type_default_level_reference', label: 'Niv. indicatif type' },
      { key: 'level_reference', label: 'Réf. niveau tarifaire' },
      { key: 'room_name', label: 'Salle' },
      { key: 'type_commodite', label: 'Commodité' },
      { key: 'room_min', label: 'Lits min', type: 'number' },
      { key: 'room_max', label: 'Lits max', type: 'number' },
      { key: 'duration_name', label: 'Durée' },
      { key: 'base_price', label: 'Base remb.', type: 'number' },
      { key: 'rate', label: 'Taux', type: 'number' },
      { key: 'publish_status', label: 'Publication' },
    ],
    groupFields: [
      { key: 'provider_type', label: 'Type prestataire' },
      { key: 'provider_type_default_level_reference', label: 'Niveau indicatif du type' },
      { key: 'level_reference', label: 'Réf. niveau tarifaire' },
      { key: 'room_name', label: 'Salle' },
      { key: 'type_commodite', label: 'Commodité' },
    ],
    formFields: [
      { key: 'provider_type', label: 'Type prestataire', type: 'searchable-select', required: true, optionsEndpoint: '/api/v2/db/sejours/types-prestataire' },
      { key: 'room_name', label: 'Salle hospitalisation', type: 'searchable-select', required: true, optionsEndpoint: '/api/v2/db/sejours/salles' },
      {
        key: 'type_commodite',
        label: 'Type de chambre',
        type: 'select',
        options: [
          { value: 'ac', label: 'Climatisée' },
          { value: 'fan', label: 'Ventilée' },
          { value: 'common', label: 'Commune' },
          { value: 'observation', label: 'Observation' },
          { value: 'reanimation', label: 'Réanimation' },
          { value: 'rea', label: 'Réanimation polyvalente' },
        ],
      },
      { key: 'room_min', label: 'Lits min', type: 'number' },
      { key: 'room_max', label: 'Lits max', type: 'number' },
      { key: 'duration_name', label: 'Libellé durée séjour', type: 'searchable-select', optionsEndpoint: '/api/v2/db/sejours/durees' },
      { key: 'duration_min', label: 'Jour début', type: 'number' },
      { key: 'duration_max', label: 'Jour fin', type: 'number' },
      { key: 'base_price', label: 'Base remboursement', type: 'number' },
      { key: 'rate', label: 'Taux prise en charge', type: 'number' },
    ],
    searchPlaceholder: 'Rechercher par type ou salle...',
  },
  prestataires: {
    slug: 'prestataires',
    label: 'Prestataire',
    labelPlural: 'Prestataires',
    group: 'referentiels',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'reference', label: 'Réf.' },
      { key: 'name', label: 'Raison sociale' },
      { key: 'type', label: 'Type' },
      { key: 'sector', label: 'Secteur' },
      { key: 'level', label: 'Niveau prestataire' },
      { key: 'medical_region', label: 'Région' },
      { key: 'medical_district', label: 'District' },
      { key: 'active', label: 'Actif' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'reference', label: 'Référence', type: 'text' },
      { key: 'name', label: 'Raison sociale', type: 'text', required: true },
      { key: 'type', label: 'Type prestataire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/types' },
      { key: 'sector', label: 'Secteur d\'exercice', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/secteurs' },
      {
        key: 'level',
        label: 'Niveau prestataire explicite',
        type: 'searchable-select',
        options: [
          { value: '0', label: 'Point de vente' },
          { value: '1', label: 'Niveau 1' },
          { value: '2', label: 'Niveau 2' },
          { value: '3', label: 'Niveau 3' },
          { value: '4', label: 'Niveau 4' },
        ],
      },
      { key: 'medical_region', label: 'Région sanitaire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/regions' },
      { key: 'medical_district', label: 'District sanitaire', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/districts' },
      { key: 'status', label: 'Statut', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prestataires/statuts' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'can_do_polyvalent_rea', label: 'Réanimation polyvalente', type: 'boolean' },
      { key: 'phone', label: 'Téléphone', type: 'text' },
      { key: 'email', label: 'E-mail', type: 'text' },
      { key: 'address', label: 'Adresse', type: 'textarea' },
      { key: 'insurance_number', label: 'N° Employeur CNSS', type: 'text' },
      { key: 'bank_name', label: 'Banque', type: 'text' },
      { key: 'account_number', label: 'N° de compte', type: 'text' },
      { key: 'agency_code', label: 'Code agence', type: 'text' },
      { key: 'agency_name', label: 'Nom agence', type: 'text' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou nom...',
  },
  prescripteurs: {
    slug: 'prescripteurs',
    label: 'Prescripteur',
    labelPlural: 'Prescripteurs',
    group: 'referentiels',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'last_name', label: 'Nom' },
      { key: 'first_name', label: 'Prénom' },
      { key: 'speciality', label: 'Spécialité' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'last_name', label: 'Nom', type: 'text', required: true },
      { key: 'first_name', label: 'Prénom', type: 'text' },
      { key: 'speciality', label: 'Spécialité', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prescripteurs/specialites' },
      { key: 'category', label: 'Corps', type: 'searchable-select', optionsEndpoint: '/api/v2/db/prescripteurs/corps' },
      { key: 'phone', label: 'Téléphone', type: 'text' },
      { key: 'phone_2', label: 'Téléphone 2', type: 'text' },
      { key: 'email', label: 'Email', type: 'text' },
      { key: 'address', label: 'Adresse', type: 'textarea' },
      { key: 'fax', label: 'Fax', type: 'text' },
      { key: 'id_card_number', label: 'N° carte identité', type: 'text' },
      { key: 'status', label: 'Statut', type: 'number' },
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
      { key: 'taux_prise_en_charge', label: 'Taux', type: 'number' },
      { key: 'duree_sejour', label: 'Durée' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'acte_id', label: 'ID acte', type: 'number', required: true },
      { key: 'type_prestataire', label: 'Type prestataire', type: 'text' },
      { key: 'salle_hospitalisation', label: 'Salle hospitalisation', type: 'text' },
      {
        key: 'type_commodite',
        label: 'Type de chambre',
        type: 'select',
        options: [
          { value: 'ac', label: 'Climatisée' },
          { value: 'fan', label: 'Ventilée' },
          { value: 'common', label: 'Commune' },
          { value: 'observation', label: 'Observation' },
          { value: 'reanimation', label: 'Réanimation' },
          { value: 'rea', label: 'Réanimation polyvalente' },
        ],
      },
      { key: 'bed_min', label: 'Lits min', type: 'number' },
      { key: 'bed_max', label: 'Lits max', type: 'number' },
      { key: 'duree_sejour', label: 'Durée séjour', type: 'text' },
      { key: 'jour_debut', label: 'Jour début', type: 'number' },
      { key: 'jour_fin', label: 'Jour fin', type: 'number' },
      { key: 'base_remboursement', label: 'Base remboursement', type: 'number' },
      { key: 'taux_prise_en_charge', label: 'Taux prise en charge', type: 'number' },
    ],
    searchPlaceholder: 'Rechercher par salle, commodité ou type prestataire...',
  },
  'tns-produits': {
    slug: 'tns-produits',
    label: 'Produit TNS',
    labelPlural: 'Produits TNS',
    group: 'tns',
    hideId: true,
    columns: [
      { key: 'code_produit', label: 'Code' },
      { key: 'nom_medicament', label: 'Nom' },
      { key: 'dci', label: 'DCI' },
      { key: 'forme', label: 'Forme' },
      { key: 'prix_public', label: 'Prix public', type: 'currency' },
      { key: 'base_remboursement', label: 'PBR', type: 'currency' },
      { key: 'taux_remboursement', label: 'Taux', type: 'percent' },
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
  patients: {
    slug: 'patients',
    label: 'Patient',
    labelPlural: 'Patients',
    group: 'patients',
    columns: [
      { key: 'amu_number', label: 'N\u00b0 AMU' },
      { key: 'last_name', label: 'Nom' },
      { key: 'first_name', label: 'Prenom' },
      { key: 'regime', label: 'Regime' },
      { key: 'card_type', label: 'Type carte' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'amu_number', label: 'N\u00b0 AMU', type: 'text', required: true },
      { key: 'first_name', label: 'Prenom', type: 'text', required: true },
      { key: 'last_name', label: 'Nom', type: 'text', required: true },
      { key: 'full_name', label: 'Nom complet', type: 'text' },
      { key: 'birth_date', label: 'Date de naissance', type: 'text' },
      { key: 'birth_place', label: 'Lieu de naissance', type: 'text' },
      { key: 'sex', label: 'Sexe', type: 'select', options: ['M', 'F'] },
      { key: 'phone', label: 'Telephone', type: 'text' },
      { key: 'email', label: 'Email', type: 'text' },
      { key: 'address', label: 'Adresse', type: 'textarea' },
      { key: 'region', label: 'Region', type: 'text' },
      { key: 'prefecture', label: 'Prefecture', type: 'text' },
      { key: 'commune', label: 'Commune', type: 'text' },
      { key: 'ville', label: 'Ville', type: 'text' },
      { key: 'quartier', label: 'Quartier', type: 'text' },
      { key: 'citizenship', label: 'Nationalite', type: 'text' },
      { key: 'regime', label: 'Regime', type: 'select', required: true, options: ['cnss', 'tns'] },
      { key: 'card_number', label: 'N\u00b0 Carte', type: 'text' },
      { key: 'card_type', label: 'Type carte', type: 'select', options: ['P', 'A', 'O'] },
      { key: 'insurance_number', label: 'N\u00b0 Assurance', type: 'text' },
      { key: 'employer_number', label: 'N\u00b0 Employeur', type: 'text' },
      { key: 'employer_name', label: 'Nom employeur', type: 'text' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'is_deceased', label: 'Decede', type: 'boolean' },
      { key: 'is_compliant', label: 'Conforme', type: 'boolean' },
      { key: 'eligibility_state', label: 'Etat eligibilite TNS', type: 'text' },
      { key: 'eligibility_block_reason', label: 'Motif blocage eligibilite', type: 'textarea' },
      { key: 'eligibility_reason', label: 'Detail eligibilite', type: 'textarea' },
      { key: 'eligibility_checked_at', label: 'Date controle eligibilite', type: 'text' },
      { key: 'deactivation_reason', label: 'Motif desactivation', type: 'textarea' },
      { key: 'subscription_status', label: 'Statut cotisation TNS', type: 'text' },
      { key: 'subscription_end_date', label: 'Fin droits TNS', type: 'text' },
      { key: 'supplementary_status', label: 'Statut complementaire TNS', type: 'text' },
      { key: 'main_insured_subscription_status', label: 'Statut cotisation assure principal', type: 'text' },
      { key: 'main_insured_subscription_end_date', label: 'Fin droits assure principal', type: 'text' },
      { key: 'main_insured_supplementary_status', label: 'Statut complementaire assure principal', type: 'text' },
    ],
    searchPlaceholder: 'Rechercher par N\u00b0 AMU, nom ou prenom...',
    categoryField: 'regime',
    categoryEndpoint: '/api/v2/db/patients/regimes',
    categoryLabel: 'Regime',
    canDelete: false,
  },
  diseases: {
    slug: 'diseases',
    label: 'Pathologie',
    labelPlural: 'Pathologies',
    group: 'medical',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'name', label: 'Libellé' },
      { key: 'description', label: 'Chapitre' },
      { key: 'is_longterm', label: 'Chronique', type: 'boolean' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'name', label: 'Libellé', type: 'text', required: true },
      { key: 'description', label: 'Chapitre / Description', type: 'textarea' },
      { key: 'icd_version', label: 'Version CIM', type: 'select', options: ['icd10', 'icd11'] },
      { key: 'icd_year', label: 'Année CIM', type: 'number' },
      { key: 'symptoms', label: 'Symptômes', type: 'textarea' },
      { key: 'treatment', label: 'Traitement', type: 'textarea' },
      { key: 'prevention', label: 'Prévention', type: 'textarea' },
      { key: 'complications', label: 'Complications', type: 'textarea' },
      { key: 'is_longterm', label: 'Maladie chronique (ALD)', type: 'boolean' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou libellé...',
  },
  ald: {
    slug: 'ald',
    label: 'ALD',
    labelPlural: 'ALD (Affections Longue Durée)',
    group: 'medical',
    columns: [
      { key: 'code', label: 'Code' },
      { key: 'name', label: 'Libellé' },
      { key: 'disease_code', label: 'Code pathologie' },
      { key: 'is_longterm', label: 'Chronique', type: 'boolean' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'publish_status', label: 'Publication' },
    ],
    formFields: [
      { key: 'code', label: 'Code', type: 'text', required: true },
      { key: 'name', label: 'Libellé', type: 'text', required: true },
      { key: 'disease_code', label: 'Code pathologie liée', type: 'text' },
      { key: 'is_longterm', label: 'Maladie chronique', type: 'boolean' },
      { key: 'active', label: 'Actif', type: 'boolean' },
      { key: 'extra_info', label: 'Info supplémentaire', type: 'json' },
    ],
    searchPlaceholder: 'Rechercher par code ou libellé...',
  },
};

export function getModelConfig(slug: string): ModelConfig | undefined {
  return MODEL_REGISTRY[slug];
}

export function getModelsByGroup(group: 'cnss' | 'tns' | 'patients' | 'referentiels' | 'medical'): ModelConfig[] {
  return Object.values(MODEL_REGISTRY).filter((m) => m.group === group);
}
