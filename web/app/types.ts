export interface Tarif {
  id: number;
  entity_type: string;
  entity_code: string;
  provider_type?: string | null;
  type_prestataire?: string | null;
  level_reference: string | null;
  base_price: number | null;
  rate: string | null;
  inam_share: number | null;
  insured_share: number | null;
  start_date: string | null;
  end_date: string | null;
  active: boolean;
}

export interface Acte {
  id: number;
  code: string;
  label: string | null;
  status: string | null;
  group_code: string | null;
  category: string | null;
  group: string | null;
  extra_info: Record<string, string> | null;
  prices: Tarif[];
  first_seen_at: string | null;
  last_seen_at: string | null;
}

export interface Produit {
  id: number;
  code: string;
  label: string | null;
  dci: string | null;
  form: string | null;
  drug_type: string | null;
  dosage: string | null;
  therapeutic_group: string | null;
  packaging: string | null;
  quantity: string | null;
  status: string | null;
  extra_info: Record<string, string> | null;
  prices: Tarif[];
  first_seen_at: string | null;
  last_seen_at: string | null;
}

export interface SejourHospitalier {
  id: number;
  provider_type?: string;
  provider_type_default_level_reference?: string;
  level_reference: string;
  room_type: string;
  type_commodite?: string;
  room_name?: string;
  salle_hospitalisation?: string;
  room_min?: number;
  room_max?: number;
  bed_min?: number;
  bed_max?: number;
  duration_name: string;
  duration_min: number;
  duration_max: number | null;
  base_price: number;
  rate: number;
}

export interface Prestataire {
  id: number;
  code: string;
  reference: string | null;
  name: string;
  type: string | null;
  sector: string | null;
  level: string | null;
  provider_type_default_level_reference?: string | null;
  medical_region: string | null;
  medical_district: string | null;
  status: string | null;
  active: boolean;
  can_do_polyvalent_rea: boolean;
  phone: string | null;
  email: string | null;
  address: string | null;
  insurance_number: string | null;
  bank_name: string | null;
  account_number: string | null;
  agency_code: string | null;
  agency_name: string | null;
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
