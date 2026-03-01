import axios from 'axios';

// ---------------------------------------------------------------------------
// Separate Axios instance for admin — tokens in sessionStorage
// ---------------------------------------------------------------------------

const adminApi = axios.create({
  baseURL: '',
  headers: { 'Content-Type': 'application/json' },
});

const TOKEN_KEY = 'admin_access_token';
const REFRESH_KEY = 'admin_refresh_token';
const USER_KEY = 'admin_user';

function getToken() {
  if (typeof window === 'undefined') return null;
  return sessionStorage.getItem(TOKEN_KEY);
}

function getRefreshToken() {
  if (typeof window === 'undefined') return null;
  return sessionStorage.getItem(REFRESH_KEY);
}

function setTokens(access: string, refresh: string) {
  sessionStorage.setItem(TOKEN_KEY, access);
  sessionStorage.setItem(REFRESH_KEY, refresh);
}

function clearTokens() {
  sessionStorage.removeItem(TOKEN_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
  sessionStorage.removeItem(USER_KEY);
}

// ---------------------------------------------------------------------------
// Interceptors
// ---------------------------------------------------------------------------

adminApi.interceptors.request.use((config) => {
  const token = getToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

adminApi.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401 && !error.config._retry) {
      error.config._retry = true;
      const rt = getRefreshToken();
      if (rt) {
        try {
          const res = await axios.post('/api/v1/auth/refresh', {}, {
            headers: { Authorization: `Bearer ${rt}` },
          });
          const newAccess = res.data.data.access_token;
          sessionStorage.setItem(TOKEN_KEY, newAccess);
          error.config.headers.Authorization = `Bearer ${newAccess}`;
          return adminApi(error.config);
        } catch {
          // refresh failed
        }
      }
      clearTokens();
      if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/admin/login')) {
        window.location.href = '/admin/login';
      }
    }
    return Promise.reject(error);
  }
);

// ---------------------------------------------------------------------------
// Auth helpers
// ---------------------------------------------------------------------------

export interface AdminUser {
  id: number;
  username: string;
  roles: string[];
  is_active: boolean;
}

export async function adminLogin(username: string, password: string): Promise<AdminUser> {
  const res = await axios.post('/api/v1/auth/login', { username, password });
  const { access_token, refresh_token, roles } = res.data.data;
  setTokens(access_token, refresh_token);

  const user: AdminUser = {
    id: res.data.data.user_id ?? 0,
    username,
    roles: typeof roles === 'string' ? roles.split(',') : (roles || ['user']),
    is_active: true,
  };
  sessionStorage.setItem(USER_KEY, JSON.stringify(user));
  return user;
}

export function adminLogout() {
  clearTokens();
  if (typeof window !== 'undefined') {
    window.location.href = '/admin/login';
  }
}

export function getAdminUser(): AdminUser | null {
  if (typeof window === 'undefined') return null;
  const raw = sessionStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AdminUser;
  } catch {
    return null;
  }
}

export function isAdminAuthenticated(): boolean {
  return !!getToken() && !!getAdminUser();
}

// ---------------------------------------------------------------------------
// Response types
// ---------------------------------------------------------------------------

interface ApiResponse<T> {
  success: boolean;
  message: string;
  code: number;
  data: T;
}

export interface PaginatedData<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ---------------------------------------------------------------------------
// Generic CRUD helpers
// ---------------------------------------------------------------------------

export async function adminList(
  model: string,
  params: Record<string, string | number> = {}
): Promise<PaginatedData<Record<string, unknown>>> {
  const res = await adminApi.get<ApiResponse<PaginatedData<Record<string, unknown>>>>(
    `/api/v2/admin/${model}`,
    { params }
  );
  return res.data.data;
}

export async function adminGet(
  model: string,
  id: number
): Promise<Record<string, unknown>> {
  const res = await adminApi.get<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/${model}/${id}`
  );
  return res.data.data;
}

export async function adminCreate(
  model: string,
  data: Record<string, unknown>
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/${model}`,
    data
  );
  return res.data.data;
}

export async function adminUpdate(
  model: string,
  id: number,
  data: Record<string, unknown>
): Promise<Record<string, unknown>> {
  const res = await adminApi.put<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/${model}/${id}`,
    data
  );
  return res.data.data;
}

export async function adminDelete(model: string, id: number): Promise<void> {
  await adminApi.delete(`/api/v2/admin/${model}/${id}`);
}

export async function adminPublish(
  model: string,
  id: number
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/${model}/${id}/publish`
  );
  return res.data.data;
}

export async function adminReject(
  model: string,
  id: number,
  reason?: string
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/${model}/${id}/reject`,
    { reason: reason || '' }
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Pending / Batch publish
// ---------------------------------------------------------------------------

export async function adminGetPending(): Promise<
  Record<string, { count: number; items: Record<string, unknown>[] }>
> {
  const res = await adminApi.get<
    ApiResponse<Record<string, { count: number; items: Record<string, unknown>[] }>>
  >('/api/v2/admin/pending');
  return res.data.data;
}

export async function adminBatchPublish(
  items: { type: string; id: number }[]
): Promise<{ published: number }> {
  const res = await adminApi.post<ApiResponse<{ published: number }>>(
    '/api/v2/admin/batch-publish',
    { items }
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Audit log
// ---------------------------------------------------------------------------

export async function adminGetAuditLog(
  params: Record<string, string | number> = {}
): Promise<PaginatedData<Record<string, unknown>>> {
  const res = await adminApi.get<ApiResponse<PaginatedData<Record<string, unknown>>>>(
    '/api/v2/admin/audit-log',
    { params }
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// User management
// ---------------------------------------------------------------------------

export async function adminListUsers(
  params: Record<string, string | number> = {}
): Promise<PaginatedData<Record<string, unknown>>> {
  const res = await adminApi.get<ApiResponse<PaginatedData<Record<string, unknown>>>>(
    '/api/v2/admin/users',
    { params }
  );
  return res.data.data;
}

export async function adminCreateUser(data: {
  username: string;
  password: string;
  roles: string;
}): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    '/api/v2/admin/users',
    data
  );
  return res.data.data;
}

export async function adminUpdateUser(
  userId: number,
  data: Record<string, unknown>
): Promise<Record<string, unknown>> {
  const res = await adminApi.put<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/users/${userId}`,
    data
  );
  return res.data.data;
}

export async function adminDeactivateUser(userId: number): Promise<void> {
  await adminApi.delete(`/api/v2/admin/users/${userId}`);
}

// ---------------------------------------------------------------------------
// API Key management
// ---------------------------------------------------------------------------

export async function adminListApiKeys(
  userId: number
): Promise<Record<string, unknown>[]> {
  const res = await adminApi.get<ApiResponse<Record<string, unknown>[]>>(
    `/api/v2/admin/users/${userId}/api-keys`
  );
  return res.data.data;
}

export async function adminCreateApiKey(
  userId: number,
  label: string,
  expiresInDays?: number
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    `/api/v2/admin/users/${userId}/api-keys`,
    { label, expires_in_days: expiresInDays }
  );
  return res.data.data;
}

export async function adminRevokeApiKey(
  userId: number,
  keyId: number
): Promise<void> {
  await adminApi.delete(`/api/v2/admin/users/${userId}/api-keys/${keyId}`);
}

// ---------------------------------------------------------------------------
// Generic options fetch (for searchable selects — returns string[])
// ---------------------------------------------------------------------------

export async function adminFetchOptions(endpoint: string): Promise<string[]> {
  const res = await adminApi.get<ApiResponse<unknown[]>>(endpoint);
  const data = res.data?.data;
  if (!Array.isArray(data)) return [];
  // Handle both string[] and {nom: string, ...}[] responses
  if (data.length > 0 && typeof data[0] === 'object' && data[0] !== null && 'nom' in data[0]) {
    return (data as { nom: string }[]).map((item) => item.nom);
  }
  return data as string[];
}

// ---------------------------------------------------------------------------
// Tarif history
// ---------------------------------------------------------------------------

export async function adminGetTarifHistory(
  entityType: string,
  entityCode: string
): Promise<Record<string, unknown>[]> {
  const res = await adminApi.get<
    ApiResponse<{ prices: Record<string, unknown>[]; count: number }>
  >(`/api/v2/db/tarifs/history/${entityType}/${encodeURIComponent(entityCode)}`);
  return res.data.data.prices;
}

// ---------------------------------------------------------------------------
// Actes Chapitres (categories) management
// ---------------------------------------------------------------------------

export interface ChapitreInfo {
  chapitre: string;
  count: number;
}

export async function adminListChapitres(): Promise<ChapitreInfo[]> {
  const res = await adminApi.get<ApiResponse<ChapitreInfo[]>>(
    '/api/v2/admin/actes/chapitres'
  );
  return res.data.data;
}

export async function adminRenameChapitre(
  oldName: string,
  newName: string
): Promise<{ updated: number }> {
  const res = await adminApi.put<ApiResponse<{ updated: number }>>(
    '/api/v2/admin/actes/chapitres',
    { old_name: oldName, new_name: newName }
  );
  return res.data.data;
}

export async function adminDeleteChapitre(
  chapitre: string
): Promise<{ updated: number }> {
  const res = await adminApi.delete<ApiResponse<{ updated: number }>>(
    '/api/v2/admin/actes/chapitres',
    { data: { chapitre } }
  );
  return res.data.data;
}

export async function adminBackfillActesLibelle(): Promise<{ updated: number }> {
  const res = await adminApi.post<ApiResponse<{ updated: number }>>(
    '/api/v2/admin/actes/backfill-libelle'
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Types Prestataire management
// ---------------------------------------------------------------------------

export interface TypePrestataireItem {
  id: number;
  nom: string;
  niveau_soins: number;
}

export async function adminListTypesPrestataire(): Promise<TypePrestataireItem[]> {
  const res = await adminApi.get<ApiResponse<TypePrestataireItem[]>>(
    '/api/v2/admin/types-prestataire'
  );
  return res.data.data;
}

export async function adminCreateTypePrestataire(
  data: { nom: string; niveau_soins: number }
): Promise<TypePrestataireItem> {
  const res = await adminApi.post<ApiResponse<TypePrestataireItem>>(
    '/api/v2/admin/types-prestataire',
    data
  );
  return res.data.data;
}

export async function adminUpdateTypePrestataire(
  id: number,
  data: { nom?: string; niveau_soins?: number }
): Promise<TypePrestataireItem> {
  const res = await adminApi.put<ApiResponse<TypePrestataireItem>>(
    `/api/v2/admin/types-prestataire/${id}`,
    data
  );
  return res.data.data;
}

export async function adminDeleteTypePrestataire(id: number): Promise<void> {
  await adminApi.delete(`/api/v2/admin/types-prestataire/${id}`);
}

// ---------------------------------------------------------------------------
// Update / Sync management
// ---------------------------------------------------------------------------

export interface UpdateStatus {
  consumer: Record<string, {
    current_prefix: string;
    current_offset: number;
    total_processed: number;
    cycle_count: number;
    last_run_at: string | null;
  }>;
  counts: Record<string, number>;
  files: Record<string, { path: string; exists: boolean }>;
}

export async function adminGetUpdateStatus(): Promise<UpdateStatus> {
  const res = await adminApi.get<ApiResponse<UpdateStatus>>(
    '/api/v2/admin/update/status'
  );
  return res.data.data;
}

export async function adminTriggerConsumerSync(): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    '/api/v2/admin/update/consumer-sync'
  );
  return res.data.data;
}

export async function adminImportSejours(): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    '/api/v2/admin/update/import-sejours'
  );
  return res.data.data;
}

export async function adminImportPrescripteurs(): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    '/api/v2/admin/update/import-prescripteurs'
  );
  return res.data.data;
}

export async function adminImportTns(
  type: string
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    `/api/v2/tns/import/${type}`
  );
  return res.data.data;
}

export async function adminCleanupTnsActesSansCode(): Promise<{ deleted: number }> {
  const res = await adminApi.post<ApiResponse<{ deleted: number }>>(
    '/api/v2/admin/tns/cleanup-actes-sans-code'
  );
  return res.data.data;
}

export async function adminGetTnsImportStatus(): Promise<Record<string, unknown>> {
  const res = await adminApi.get<ApiResponse<Record<string, unknown>>>(
    '/api/v2/tns/import/status'
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// MQ Consumer monitoring
// ---------------------------------------------------------------------------

export interface MqLaneHealth {
  queue: string;
  prefetch: number;
  processed: number;
  errors: number;
}

export interface MqConsumerHealth {
  status: 'healthy' | 'unhealthy';
  service: string;
  rabbitmq_connected: boolean;
  exchange: string;
  lanes: Record<string, MqLaneHealth>;
  total_processed: number;
  total_errors: number;
  uptime_seconds: number;
  timestamp: string;
}

export async function fetchMqConsumerHealth(): Promise<MqConsumerHealth> {
  const res = await axios.get<MqConsumerHealth>('/api/mq-consumer/health');
  return res.data;
}

export interface MqConsumerMetrics {
  lanes: Record<string, { processed: number; errors: number }>;
  total_processed: number;
  total_errors: number;
}

export async function fetchMqConsumerMetrics(): Promise<MqConsumerMetrics> {
  const res = await axios.get<MqConsumerMetrics>('/api/mq-consumer/metrics');
  return res.data;
}

export default adminApi;
