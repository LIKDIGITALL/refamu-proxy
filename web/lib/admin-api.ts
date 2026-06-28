import axios from 'axios';

// ---------------------------------------------------------------------------
// Separate Axios instance for admin — tokens in sessionStorage
// ---------------------------------------------------------------------------

const adminApi = axios.create({
  baseURL: '',
  headers: { 'Content-Type': 'application/json' },
  withCredentials: true,
});

const TOKEN_KEY = 'admin_access_token';
const REFRESH_KEY = 'admin_refresh_token';
const USER_KEY = 'admin_user';
const CRED_KEY = 'admin_cred';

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
  sessionStorage.removeItem(CRED_KEY);
}

// ---------------------------------------------------------------------------
// Interceptors
// ---------------------------------------------------------------------------

adminApi.interceptors.request.use((config) => {
  const token = getToken();
  console.log('[ADMIN-API] Token from getToken():', token ? token.substring(0, 20) + '...' : 'NONE');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
    console.log('[ADMIN-API] Added Authorization header');
  } else {
    console.log('[ADMIN-API] No token found!');
  }
  return config;
});

adminApi.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401 && !error.config._retry) {
      error.config._retry = true;

      // Try 1: refresh with existing refresh token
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
          // refresh failed — try re-login
        }
      }

      // Try 2: re-login with stored credentials
      if (typeof window !== 'undefined') {
        const cred = sessionStorage.getItem(CRED_KEY);
        if (cred) {
          try {
            const { u, p } = JSON.parse(cred);
            const res = await axios.post('/api/v1/auth/login', { username: u, password: p });
            const { access_token, refresh_token } = res.data.data;
            setTokens(access_token, refresh_token);
            error.config.headers.Authorization = `Bearer ${access_token}`;
            return adminApi(error.config);
          } catch {
            // re-login also failed
          }
        }
      }

      clearTokens();
      if (typeof window !== 'undefined') {
        window.location.href = '/';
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

  // Store credentials for transparent re-login on token expiry
  sessionStorage.setItem(CRED_KEY, JSON.stringify({ u: username, p: password }));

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
    window.location.href = '/';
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

/**
 * Bridge: if user is already logged in via the main login (user_access_token)
 * and has admin role, copy tokens to admin session storage.
 */
export function bridgeUserSession(): AdminUser | null {
  if (typeof window === 'undefined') return null;

  const userToken = sessionStorage.getItem('user_access_token');
  const userRefresh = sessionStorage.getItem('user_refresh_token');
  const userData = sessionStorage.getItem('user_data');

  if (!userToken || !userData) return null;

  try {
    const parsed = JSON.parse(userData);
    const roles: string[] = parsed.roles || [];

    if (!roles.includes('admin')) return null;

    // Copy tokens to admin session
    setTokens(userToken, userRefresh || '');

    const adminUser: AdminUser = {
      id: parsed.id || 0,
      username: parsed.username,
      roles,
      is_active: true,
    };
    sessionStorage.setItem(USER_KEY, JSON.stringify(adminUser));
    return adminUser;
  } catch {
    return null;
  }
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

export async function adminGetNeighbors(
  model: string,
  id: number
): Promise<{ prev_id: number | null; next_id: number | null }> {
  const res = await adminApi.get<
    ApiResponse<{ prev_id: number | null; next_id: number | null }>
  >(`/api/v2/admin/${model}/${id}/neighbors`);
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
  permissions?: string;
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

export async function adminImportPrestaplusRamo(
  type: 'actes' | 'hospitalisation' | 'medicaments' | 'all',
  url?: string
): Promise<Record<string, unknown>> {
  const res = await adminApi.post<ApiResponse<Record<string, unknown>>>(
    '/api/v2/admin/update/import-prestaplus-ramo',
    { type, ...(url ? { url } : {}) }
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
// Subscribers management
// ---------------------------------------------------------------------------

export interface SubscriberEntity {
  entity_type: string;
  active: boolean;
  registered_at: string | null;
  last_notified_at: string | null;
}

export interface SubscriberClient {
  reply_exchange: string;
  subscription_count: number;
  last_registered: string | null;
  last_notified: string | null;
  has_active: boolean;
  entities: SubscriberEntity[];
}

export interface SubscriberSummary {
  clients: SubscriberClient[];
  by_entity: Record<string, { total: number; active: number }>;
  total_subscribers: number;
  active_subscribers: number;
  unique_exchanges: number;
}

export interface SubscriberItem {
  id: number;
  reply_exchange: string;
  entity_type: string;
  registered_at: string | null;
  last_notified_at: string | null;
  active: boolean;
}

export async function adminGetSubscribersSummary(): Promise<SubscriberSummary> {
  const res = await adminApi.get<ApiResponse<SubscriberSummary>>(
    '/api/v2/admin/subscribers/summary'
  );
  return res.data.data;
}

export async function adminListSubscribers(
  params: Record<string, string | number> = {}
): Promise<PaginatedData<SubscriberItem>> {
  const res = await adminApi.get<ApiResponse<PaginatedData<SubscriberItem>>>(
    '/api/v2/admin/subscribers',
    { params }
  );
  return res.data.data;
}

export async function adminDeactivateSubscriber(subId: number): Promise<SubscriberItem> {
  const res = await adminApi.post<ApiResponse<SubscriberItem>>(
    `/api/v2/admin/subscribers/${subId}/deactivate`
  );
  return res.data.data;
}

export async function adminActivateSubscriber(subId: number): Promise<SubscriberItem> {
  const res = await adminApi.post<ApiResponse<SubscriberItem>>(
    `/api/v2/admin/subscribers/${subId}/activate`
  );
  return res.data.data;
}

export async function adminDeactivateExchange(exchangeName: string): Promise<{ deactivated: number }> {
  const res = await adminApi.post<ApiResponse<{ deactivated: number }>>(
    `/api/v2/admin/subscribers/exchange/${encodeURIComponent(exchangeName)}/deactivate`
  );
  return res.data.data;
}

// ---------------------------------------------------------------------------
// Backup / Restore
// ---------------------------------------------------------------------------

export async function adminDownloadBackup(): Promise<void> {
  const res = await adminApi.get('/api/v2/backup/download', {
    responseType: 'blob',
  });
  const blob = new Blob([res.data], { type: 'application/zip' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  // Extract filename from Content-Disposition or generate one
  const cd = res.headers['content-disposition'];
  const match = cd?.match(/filename=(.+)/);
  a.download = match ? match[1] : `referamu_backup_${new Date().toISOString().slice(0, 10)}.zip`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

// ---------------------------------------------------------------------------
// Auto-backup config
// ---------------------------------------------------------------------------

export interface BackupFileInfo {
  filename: string;
  size_bytes: number;
  size_mb: number;
  created_at: string;
}

export interface BackupConfig {
  enabled: boolean;
  frequency_hours: number;
  retention_count: number;
  last_backup_at: string | null;
  last_backup_file: string | null;
  last_backup_size: number | null;
  last_backup_records: number | null;
  last_error: string | null;
  next_backup_at: string | null;
  backup_dir: string;
  backups: BackupFileInfo[];
  scheduler_running: boolean;
}

export async function adminGetBackupConfig(): Promise<BackupConfig> {
  const res = await adminApi.get<ApiResponse<BackupConfig>>('/api/v2/backup/config');
  return res.data.data;
}

export async function adminUpdateBackupConfig(data: {
  enabled?: boolean;
  frequency_hours?: number;
  retention_count?: number;
}): Promise<BackupConfig> {
  const res = await adminApi.put<ApiResponse<BackupConfig>>('/api/v2/backup/config', data);
  return res.data.data;
}

export async function adminTriggerBackup(): Promise<BackupConfig> {
  const res = await adminApi.post<ApiResponse<BackupConfig>>('/api/v2/backup/trigger');
  return res.data.data;
}

export async function adminDownloadBackupFile(filename: string): Promise<void> {
  const res = await adminApi.get(`/api/v2/backup/files/${encodeURIComponent(filename)}`, {
    responseType: 'blob',
  });
  const blob = new Blob([res.data], { type: 'application/zip' });
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function adminDeleteBackupFile(filename: string): Promise<void> {
  await adminApi.delete(`/api/v2/backup/files/${encodeURIComponent(filename)}`);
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

// ---------------------------------------------------------------------------
// Data Import (chunked async with progress)
// ---------------------------------------------------------------------------

export interface ImportModelField {
  key: string;
  label: string;
  required: boolean;
  is_upsert_key: boolean;
}

export interface ImportUploadResult {
  import_id: string;
  file_columns: string[];
  model_fields: ImportModelField[];
  suggested_mapping: Record<string, string>;
  preview_rows: Record<string, string>[];
  total_rows: number;
  upsert_keys: string[];
}

export interface ImportProgressEvent {
  status: 'ready' | 'running' | 'completed' | 'failed' | 'cancelled';
  processed: number;
  total_rows: number;
  created: number;
  updated: number;
  skipped: number;
  error_count: number;
  current_chunk: number;
  total_chunks: number;
  progress_pct: number;
  recent_errors: { row: number; field: string; message: string }[];
  errors?: { row: number; field: string; message: string }[];
  completed_at?: string;
  started_at?: string;
}

export async function adminImportUpload(
  file: File,
  model: string,
  chunkSize?: number
): Promise<ImportUploadResult> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('model', model);
  if (chunkSize) formData.append('chunk_size', String(chunkSize));

  const res = await adminApi.post<ApiResponse<ImportUploadResult>>(
    '/api/v2/admin/import/upload',
    formData,
    { headers: { 'Content-Type': 'multipart/form-data' } }
  );
  return res.data.data;
}

export async function adminImportStart(
  importId: string,
  columnMapping: Record<string, string>,
  options?: { chunk_size?: number; static_values?: Record<string, string> }
): Promise<{ import_id: string; status: string; total_rows: number; total_chunks: number }> {
  const { static_values, ...rest } = options || {};
  const res = await adminApi.post<
    ApiResponse<{ import_id: string; status: string; total_rows: number; total_chunks: number }>
  >(`/api/v2/admin/import/${importId}/start`, {
    column_mapping: columnMapping,
    ...(static_values && Object.keys(static_values).length > 0 ? { static_values } : {}),
    ...rest,
  });
  return res.data.data;
}

export async function adminImportStatus(
  importId: string
): Promise<ImportProgressEvent> {
  const res = await adminApi.get<ApiResponse<ImportProgressEvent>>(
    `/api/v2/admin/import/${importId}/status`
  );
  return res.data.data;
}

export async function adminImportCancel(importId: string): Promise<void> {
  await adminApi.post(`/api/v2/admin/import/${importId}/cancel`);
}

export function getImportProgressUrl(importId: string): string {
  const token = getToken();
  return `/api/v2/admin/import/${importId}/progress?token=${encodeURIComponent(token || '')}`;
}

// ---------------------------------------------------------------------------
// Message Log (MQ Monitoring)
// ---------------------------------------------------------------------------

export interface MessageLogItem {
  id: number;
  direction: 'sent' | 'received';
  exchange: string;
  routing_key: string | null;
  entity_type: string | null;
  action: string | null;
  record_id: string | null;
  source_instance: string | null;
  destination: string | null;
  status: 'success' | 'error';
  error_message: string | null;
  payload_summary: string | null;
  message_id: string | null;
  created_at: string;
}

export interface MessageLogStats {
  total: number;
  sent: number;
  received: number;
  errors: number;
  by_entity: Record<string, { sent: number; received: number; total: number }>;
  by_exchange: Record<string, { sent: number; received: number; total: number }>;
  timeline: Array<{ hour: string; direction: string; count: number }>;
}

export async function adminGetMessageLog(params?: {
  page?: number;
  page_size?: number;
  direction?: string;
  entity_type?: string;
  action?: string;
  exchange?: string;
  status?: string;
  search?: string;
  date_from?: string;
  date_to?: string;
}): Promise<{
  items: MessageLogItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}> {
  const res = await adminApi.get<ApiResponse<{
    items: MessageLogItem[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
  }>>('/api/v2/admin/message-log', { params });
  return res.data.data;
}

export async function adminGetMessageLogStats(params?: {
  date_from?: string;
  date_to?: string;
}): Promise<MessageLogStats> {
  const res = await adminApi.get<ApiResponse<MessageLogStats>>(
    '/api/v2/admin/message-log/stats',
    { params }
  );
  return res.data.data;
}

export default adminApi;
