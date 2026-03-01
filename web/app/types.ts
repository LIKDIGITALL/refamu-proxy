export interface Tarif {
  id: number;
  entity_type: string;
  entity_code: string;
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
  level_reference: string;
  room_type: string;
  duration_name: string;
  duration_min: number;
  duration_max: number | null;
  base_price: number;
  rate: number;
}

export interface Prestataire {
  id: number;
  code: string;
  name: string;
  type: string | null;
  medical_region: string | null;
  status: string | null;
  phone: string | null;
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
