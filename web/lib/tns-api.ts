import api from './api';
import type { ApiResponse } from './api';
import type {
  TnsStats,
  TnsCategory,
  TnsActe,
  TnsProduit,
  TnsGroupe,
  TnsHospitalisationOptions,
  TnsHospitalisationResult,
  TnsSearchResult,
  PaginatedResponse,
} from '@/app/tns-types';

// ---------------------------------------------------------------------------
// Stats
// ---------------------------------------------------------------------------

export async function getTnsStats() {
  const res = await api.get<ApiResponse<TnsStats>>('/api/v2/tns/stats');
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Categories
// ---------------------------------------------------------------------------

export async function getTnsCategories(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<TnsCategory[]>>('/api/v2/tns/categories', { params });
  return res.data.data;
}

export async function getTnsCategoriesTree(type?: string) {
  const params: Record<string, string> = {};
  if (type) params.type = type;
  const res = await api.get<ApiResponse<TnsCategory[]>>('/api/v2/tns/categories/tree', { params });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Groupes
// ---------------------------------------------------------------------------

export async function getTnsGroupesSourceTypes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/tns/groupes/source-types');
  return res.data.data;
}

export async function getTnsGroupesTree(params: Record<string, string> = {}) {
  const res = await api.get<ApiResponse<TnsGroupe[]>>('/api/v2/tns/groupes/tree', { params });
  return res.data.data;
}

export async function getTnsGroupe(id: number) {
  const res = await api.get<ApiResponse<TnsGroupe>>(`/api/v2/tns/groupes/${id}`);
  return res.data.data;
}

export async function getTnsGroupeActes(id: number, params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<TnsActe>>>(`/api/v2/tns/groupes/${id}/actes`, { params });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Actes
// ---------------------------------------------------------------------------

export async function getTnsActes(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<TnsActe>>>('/api/v2/tns/actes', { params });
  return res.data.data;
}

export async function getTnsActesTypesPrestataires() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/tns/actes/types-prestataires');
  return res.data.data;
}

export async function getTnsActe(id: number) {
  const res = await api.get<ApiResponse<TnsActe>>(`/api/v2/tns/actes/${id}`);
  return res.data.data;
}

export async function getTnsActePrix(id: number, params: Record<string, string> = {}) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/tns/actes/${id}/prix`, { params });
  return res.data.data;
}

export async function getTnsActeHistoriquePrix(id: number, params: Record<string, string> = {}) {
  const res = await api.get<ApiResponse<Record<string, unknown[]>>>(`/api/v2/tns/actes/${id}/historique-prix`, { params });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Produits
// ---------------------------------------------------------------------------

export async function getTnsProduits(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<TnsProduit>>>('/api/v2/tns/produits', { params });
  return res.data.data;
}

export async function getTnsProduitsClasses() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/tns/produits/classes');
  return res.data.data;
}

export async function getTnsProduitsFormes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/tns/produits/formes');
  return res.data.data;
}

export async function getTnsProduit(id: number) {
  const res = await api.get<ApiResponse<TnsProduit>>(`/api/v2/tns/produits/${id}`);
  return res.data.data;
}

export async function getTnsProduitHistoriquePrix(id: number) {
  const res = await api.get<ApiResponse<Record<string, unknown>[]>>(`/api/v2/tns/produits/${id}/historique-prix`);
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Hospitalisation
// ---------------------------------------------------------------------------

export async function getTnsHospitalisationOptions() {
  const res = await api.get<ApiResponse<TnsHospitalisationOptions>>('/api/v2/tns/hospitalisation/options');
  return res.data.data;
}

export async function getTnsHospitalisationTarifs(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<TnsHospitalisationResult>>('/api/v2/tns/hospitalisation/tarifs', { params });
  return res.data.data;
}

export async function getTnsHospitalisationListe(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/tns/hospitalisation/liste', { params });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Search
// ---------------------------------------------------------------------------

export async function tnsSearch(q: string, params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<TnsSearchResult>>('/api/v2/tns/search', { params: { q, ...params } });
  return res.data.data;
}

export async function tnsSearchSuggestions(q: string, limit = 10) {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/tns/search/suggestions', { params: { q, limit } });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Hospitalisation – Acte simulator
// ---------------------------------------------------------------------------

export async function getTnsHospActesOptions() {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/tns/hospitalisation/actes/options');
  return res.data.data;
}

export async function tnsSimulerActe(params: Record<string, string | number>) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/tns/hospitalisation/actes/simuler', { params });
  return res.data.data;
}

export async function tnsSimulerMultiActes(body: Record<string, unknown>) {
  const res = await api.post<ApiResponse<Record<string, unknown>>>('/api/v2/tns/hospitalisation/actes/simuler-multi', body);
  return res.data.data;
}
