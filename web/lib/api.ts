import axios from 'axios';

const api = axios.create({
  baseURL: '',
  headers: { 'Content-Type': 'application/json' },
});

const USER_TOKEN_KEY = 'user_access_token';
const USER_REFRESH_KEY = 'user_refresh_token';

function getUserToken(): string | null {
  if (typeof window === 'undefined') return null;
  return sessionStorage.getItem(USER_TOKEN_KEY);
}

function getUserRefreshToken(): string | null {
  if (typeof window === 'undefined') return null;
  return sessionStorage.getItem(USER_REFRESH_KEY);
}

async function refreshUserToken() {
  const rt = getUserRefreshToken();
  if (!rt) throw new Error('No refresh token');
  const res = await axios.post('/api/v1/auth/refresh', {}, {
    headers: { Authorization: `Bearer ${rt}` },
  });
  const newToken = res.data.data.access_token;
  sessionStorage.setItem(USER_TOKEN_KEY, newToken);
  return newToken;
}

api.interceptors.request.use(async (config) => {
  const token = getUserToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401 && !error.config._retry) {
      error.config._retry = true;
      try {
        const newToken = await refreshUserToken();
        error.config.headers.Authorization = `Bearer ${newToken}`;
        return api(error.config);
      } catch {
        // Refresh failed — clear session, user will see login
        if (typeof window !== 'undefined') {
          sessionStorage.removeItem(USER_TOKEN_KEY);
          sessionStorage.removeItem(USER_REFRESH_KEY);
          sessionStorage.removeItem('user_data');
          window.location.reload();
        }
      }
    }
    return Promise.reject(error);
  }
);

// ---------------------------------------------------------------------------
// Typed API helpers
// ---------------------------------------------------------------------------

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ApiResponse<T> {
  success: boolean;
  message: string;
  code: number;
  data: T;
}

export async function getStats() {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/db/stats');
  return res.data.data;
}

export async function getActes(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/actes', { params });
  return res.data.data;
}

export async function getActe(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/actes/${code}`);
  return res.data.data;
}

export async function getActesChapitres() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/actes/chapitres');
  return res.data.data;
}

export async function getActesStatuts() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/actes/statuts');
  return res.data.data;
}

export async function getProduits(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/produits', { params });
  return res.data.data;
}

export async function getProduit(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/produits/${code}`);
  return res.data.data;
}

export async function getProduitsTypes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/produits/types');
  return res.data.data;
}

export async function getProduitsFormes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/produits/formes');
  return res.data.data;
}

export async function getProduitsStatuts() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/produits/statuts');
  return res.data.data;
}

export async function getProduitsGroupesTherapeutiques() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/produits/groupes-therapeutiques');
  return res.data.data;
}

export interface TypePrestataireInfo {
  nom: string;
  level: number;
}

export async function getGlobalTypesPrestataire(): Promise<string[]> {
  const res = await api.get<ApiResponse<TypePrestataireInfo[]>>('/api/v2/db/types-prestataire');
  return res.data.data.map((t) => t.nom);
}

export async function getGlobalTypesPrestataireWithLevel(): Promise<TypePrestataireInfo[]> {
  const res = await api.get<ApiResponse<TypePrestataireInfo[]>>('/api/v2/db/types-prestataire');
  return res.data.data;
}

export async function getSejours(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/sejours', { params });
  return res.data.data;
}

export async function getSejoursTypesPrestataire() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/sejours/types-prestataire');
  return res.data.data;
}

export async function getSejoursSalles() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/sejours/salles');
  return res.data.data;
}

export async function getSejoursDurees() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/sejours/durees');
  return res.data.data;
}

export async function getTarifsHistory(entityType: string, entityCode: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/tarifs/history/${entityType}/${entityCode}`);
  return res.data.data;
}

export async function getPrestataires(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/prestataires', { params });
  return res.data.data;
}

export async function getPrestataire(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/prestataires/${code}`);
  return res.data.data;
}

export async function getPrestatairesRegions() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prestataires/regions');
  return res.data.data;
}

export async function getPrestatairesTypes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prestataires/types');
  return res.data.data;
}

export async function getPrestatairesStatuts() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prestataires/statuts');
  return res.data.data;
}

export async function getPrestatairesDistrictsSanitaires() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prestataires/districts');
  return res.data.data;
}

export async function getPrestatairesNiveaux() {
  const res = await api.get<ApiResponse<{ nom: string; level: number }[]>>('/api/v2/db/types-prestataire');
  return res.data.data.map((t) => t.nom);
}

export async function getPrestatairesSecteursExercice() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prestataires/secteurs');
  return res.data.data;
}

export async function dbSearch(q: string, limit = 10) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/db/search', { params: { q, limit } });
  return res.data.data;
}

export async function simulateSejour(params: Record<string, string | number>) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/db/simulation/sejour', { params });
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Prescripteurs
// ---------------------------------------------------------------------------

export async function getPrescripteurs(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/prescripteurs', { params });
  return res.data.data;
}

export async function getPrescripteur(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/prescripteurs/${code}`);
  return res.data.data;
}

export async function getPrescripteursSpecialites() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prescripteurs/specialites');
  return res.data.data;
}

export async function getPrescripteursCorps() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/prescripteurs/corps');
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Diseases (Pathologies)
// ---------------------------------------------------------------------------

export async function getDiseases(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/diseases', { params });
  return res.data.data;
}

export async function getDisease(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/diseases/${code}`);
  return res.data.data;
}

// ---------------------------------------------------------------------------
// ALD (Affections Longue Durée)
// ---------------------------------------------------------------------------

export async function getAlds(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/ald', { params });
  return res.data.data;
}

export async function getAld(code: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>(`/api/v2/db/ald/${code}`);
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Patients
// ---------------------------------------------------------------------------

export async function getPatients(params: Record<string, string | number> = {}) {
  const res = await api.get<ApiResponse<PaginatedResponse<Record<string, unknown>>>>('/api/v2/db/patients', { params });
  return res.data.data;
}

export async function getPatientsRegimes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/patients/regimes');
  return res.data.data;
}

export async function getPatientsStats(regime: string) {
  const res = await api.get<ApiResponse<Record<string, unknown>>>('/api/v2/db/patients/stats', { params: { regime } });
  return res.data.data;
}

export async function getPatientsCardTypes() {
  const res = await api.get<ApiResponse<string[]>>('/api/v2/db/patients/card-types');
  return res.data.data;
}

// ---------------------------------------------------------------------------
// User authentication (session-based for protected public pages)
// ---------------------------------------------------------------------------

const USER_DATA_KEY = 'user_data';

export interface AppUser {
  id: number;
  username: string;
  roles: string[];
  permissions: string[];
}

export async function userLogin(username: string, password: string): Promise<AppUser> {
  const res = await axios.post('/api/v1/auth/login', { username, password });
  const { access_token, refresh_token, roles, permissions, username: uname } = res.data.data;
  const user: AppUser = { id: 0, username: uname || username, roles: roles || [], permissions: permissions || [] };
  sessionStorage.setItem(USER_TOKEN_KEY, access_token);
  sessionStorage.setItem(USER_REFRESH_KEY, refresh_token);
  sessionStorage.setItem(USER_DATA_KEY, JSON.stringify(user));
  return user;
}

export function userLogout() {
  sessionStorage.removeItem(USER_TOKEN_KEY);
  sessionStorage.removeItem(USER_REFRESH_KEY);
  sessionStorage.removeItem(USER_DATA_KEY);
}

export function getStoredUser(): AppUser | null {
  const raw = typeof window !== 'undefined' ? sessionStorage.getItem(USER_DATA_KEY) : null;
  if (!raw) return null;
  try { return JSON.parse(raw); } catch { return null; }
}

export function isUserAuthenticated(): boolean {
  return typeof window !== 'undefined' && !!sessionStorage.getItem(USER_TOKEN_KEY);
}

export default api;
