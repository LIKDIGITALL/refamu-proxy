'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  Key,
  Trash2,
  Pencil,
  X,
  Copy,
  Check,
  Shield,
} from 'lucide-react';
import {
  adminListUsers,
  adminCreateUser,
  adminUpdateUser,
  adminDeactivateUser,
  adminListApiKeys,
  adminCreateApiKey,
  adminRevokeApiKey,
} from '@/lib/admin-api';
import AdminConfirmDialog from '../components/AdminConfirmDialog';
import { ALL_PERMISSIONS } from '../../client-layout';

const ALL_ROLES = ['admin', 'manager', 'user', 'prestataire'] as const;

// ---------------------------------------------------------------------------
// User Form Modal
// ---------------------------------------------------------------------------

function UserFormModal({
  open,
  onClose,
  onSaved,
  editUser,
}: {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  editUser: Record<string, unknown> | null;
}) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [roles, setRoles] = useState<Set<string>>(new Set(['user']));
  const [permissions, setPermissions] = useState<Set<string>>(new Set());
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const isEdit = !!editUser;

  useEffect(() => {
    if (editUser) {
      setUsername(String(editUser.username ?? ''));
      setPassword('');
      const r = String(editUser.roles ?? 'user').split(',').map((s) => s.trim());
      setRoles(new Set(r));
      const p = Array.isArray(editUser.permissions)
        ? editUser.permissions as string[]
        : String(editUser.permissions ?? '').split(',').map((s: string) => s.trim()).filter(Boolean);
      setPermissions(new Set(p));
    } else {
      setUsername('');
      setPassword('');
      setRoles(new Set(['user']));
      setPermissions(new Set());
    }
    setError('');
  }, [editUser, open]);

  if (!open) return null;

  const toggleRole = (role: string) => {
    setRoles((prev) => {
      const next = new Set(prev);
      if (next.has(role)) next.delete(role);
      else next.add(role);
      return next;
    });
  };

  const togglePermission = (perm: string) => {
    setPermissions((prev) => {
      const next = new Set(prev);
      if (next.has(perm)) next.delete(perm);
      else next.add(perm);
      return next;
    });
  };

  const selectAllPermissions = () => {
    setPermissions(new Set(ALL_PERMISSIONS.map((p) => p.key)));
  };

  const clearAllPermissions = () => {
    setPermissions(new Set());
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const permsStr = Array.from(permissions).join(',');
      if (isEdit) {
        const data: Record<string, unknown> = {
          roles: Array.from(roles).join(','),
          permissions: permsStr,
        };
        if (password) data.password = password;
        await adminUpdateUser(editUser!.id as number, data);
      } else {
        if (!username || !password) {
          setError('Nom d\'utilisateur et mot de passe requis');
          setSaving(false);
          return;
        }
        await adminCreateUser({
          username,
          password,
          roles: Array.from(roles).join(','),
          permissions: permsStr,
        });
      }
      onSaved();
      onClose();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Erreur lors de la sauvegarde';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className="fixed inset-0 bg-black/50 z-50" onClick={onClose} />
      <div className="fixed inset-0 z-50 flex items-start justify-center pt-10 px-4">
        <div className="bg-white rounded-xl shadow-xl w-full max-w-md" onClick={(e) => e.stopPropagation()}>
          <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">
              {isEdit ? 'Modifier l\'utilisateur' : 'Nouvel utilisateur'}
            </h2>
            <button type="button" title="Fermer" onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500">
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="p-5 space-y-4">
            {error && (
              <div className="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
                {error}
              </div>
            )}

            <div>
              <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-1">
                Nom d&apos;utilisateur
              </label>
              <input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                disabled={isEdit}
                required={!isEdit}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-1">
                Mot de passe {isEdit && '(laisser vide pour ne pas changer)'}
              </label>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required={!isEdit}
                minLength={8}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Rôles</label>
              <div className="flex flex-wrap gap-2">
                {ALL_ROLES.map((role) => (
                  <label
                    key={role}
                    className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm cursor-pointer border transition-colors ${
                      roles.has(role)
                        ? 'bg-blue-50 border-blue-300 text-blue-700'
                        : 'bg-gray-50 border-gray-200 text-gray-600 hover:bg-gray-100'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={roles.has(role)}
                      onChange={() => toggleRole(role)}
                      className="sr-only"
                    />
                    <Shield className="w-3.5 h-3.5" />
                    {role}
                  </label>
                ))}
              </div>
            </div>

            {/* Permissions — pages accessibles */}
            {!roles.has('admin') && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="block text-sm font-medium text-gray-700">Pages accessibles</label>
                  <div className="flex gap-2">
                    <button type="button" onClick={selectAllPermissions} className="text-xs text-blue-600 hover:underline">Tout</button>
                    <button type="button" onClick={clearAllPermissions} className="text-xs text-gray-500 hover:underline">Aucun</button>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {ALL_PERMISSIONS.map((p) => (
                    <label
                      key={p.key}
                      className={`inline-flex items-center gap-2 px-3 py-2 rounded-lg text-sm cursor-pointer border transition-colors ${
                        permissions.has(p.key)
                          ? 'bg-green-50 border-green-300 text-green-700'
                          : 'bg-gray-50 border-gray-200 text-gray-500 hover:bg-gray-100'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={permissions.has(p.key)}
                        onChange={() => togglePermission(p.key)}
                        className="sr-only"
                      />
                      <span className={`w-2 h-2 rounded-full ${permissions.has(p.key) ? 'bg-green-500' : 'bg-gray-300'}`} />
                      {p.label}
                    </label>
                  ))}
                </div>
                {roles.has('admin') ? null : (
                  <p className="text-xs text-gray-400 mt-1.5">Les administrateurs ont acces a toutes les pages.</p>
                )}
              </div>
            )}
            {roles.has('admin') && (
              <div className="bg-blue-50 border border-blue-200 rounded-lg px-4 py-3 text-sm text-blue-700">
                Les administrateurs ont automatiquement acces a toutes les pages.
              </div>
            )}

            <div className="flex justify-end gap-3 pt-2">
              <button type="button" onClick={onClose} className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors">
                Annuler
              </button>
              <button
                type="submit"
                disabled={saving}
                className="px-4 py-2 text-sm bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                {saving ? 'Enregistrement...' : isEdit ? 'Enregistrer' : 'Créer'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  );
}

// ---------------------------------------------------------------------------
// API Keys Panel
// ---------------------------------------------------------------------------

function ApiKeysPanel({
  userId,
  isPrestataire,
  open,
  onClose,
}: {
  userId: number;
  isPrestataire: boolean;
  open: boolean;
  onClose: () => void;
}) {
  const [keys, setKeys] = useState<Record<string, unknown>[]>([]);
  const [loading, setLoading] = useState(true);
  const [label, setLabel] = useState('');
  const [creating, setCreating] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const fetchKeys = useCallback(async () => {
    setLoading(true);
    try {
      const data = await adminListApiKeys(userId);
      setKeys(data);
    } catch (err) {
      console.error('Fetch keys error:', err);
    } finally {
      setLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    if (open) fetchKeys();
  }, [open, fetchKeys]);

  if (!open) return null;

  const handleCreate = async () => {
    setCreating(true);
    try {
      const result = await adminCreateApiKey(userId, label);
      setNewKey(result.key as string);
      setLabel('');
      await fetchKeys();
    } catch (err) {
      console.error('Create key error:', err);
    } finally {
      setCreating(false);
    }
  };

  const handleRevoke = async (keyId: number) => {
    try {
      await adminRevokeApiKey(userId, keyId);
      await fetchKeys();
    } catch (err) {
      console.error('Revoke error:', err);
    }
  };

  const handleCopy = () => {
    if (newKey) {
      navigator.clipboard.writeText(newKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <>
      <div className="fixed inset-0 bg-black/50 z-50" onClick={onClose} />
      <div className="fixed inset-0 z-50 flex items-start justify-center pt-10 px-4 overflow-y-auto">
        <div className="bg-white rounded-xl shadow-xl w-full max-w-lg mb-10" onClick={(e) => e.stopPropagation()}>
          <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">Clés API</h2>
            <button type="button" title="Fermer" onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500">
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="p-5 space-y-4">
            {/* New key alert */}
            {newKey && (
              <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                <p className="text-sm font-medium text-green-800 mb-2">
                  Clé créée avec succès. Copiez-la maintenant, elle ne sera plus affichée.
                </p>
                <div className="flex items-center gap-2">
                  <code className="flex-1 bg-white border border-green-300 rounded px-3 py-1.5 text-xs font-mono break-all">
                    {newKey}
                  </code>
                  <button
                    type="button"
                    onClick={handleCopy}
                    className="p-2 rounded hover:bg-green-100 text-green-700"
                    title="Copier"
                  >
                    {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            )}

            {/* Create form */}
            {isPrestataire ? (
              <div className="flex gap-2">
                <input
                  type="text"
                  value={label}
                  onChange={(e) => setLabel(e.target.value)}
                  placeholder="Libellé de la clé..."
                  className="flex-1 border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  type="button"
                  onClick={handleCreate}
                  disabled={creating}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 disabled:opacity-50 transition-colors"
                >
                  <Plus className="w-4 h-4" />
                  Créer
                </button>
              </div>
            ) : (
              <div className="bg-amber-50 text-amber-700 text-sm px-4 py-3 rounded-lg border border-amber-200">
                Seuls les utilisateurs avec le rôle &quot;prestataire&quot; peuvent avoir des clés API.
              </div>
            )}

            {/* Keys list */}
            {loading ? (
              <p className="text-gray-400 text-sm text-center py-4">Chargement...</p>
            ) : keys.length === 0 ? (
              <p className="text-gray-400 text-sm text-center py-4">Aucune clé API</p>
            ) : (
              <div className="space-y-2">
                {keys.map((k) => (
                  <div
                    key={k.id as number}
                    className="flex items-center gap-3 px-3 py-2.5 bg-gray-50 rounded-lg"
                  >
                    <Key className="w-4 h-4 text-gray-400 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-gray-900 truncate">
                        {(k.label as string) || 'Sans libellé'}
                      </p>
                      <p className="text-xs text-gray-500">
                        {k.prefix as string}*** &mdash;{' '}
                        {k.is_active ? (
                          <span className="text-green-600">Active</span>
                        ) : (
                          <span className="text-red-500">Révoquée</span>
                        )}
                      </p>
                    </div>
                    {!!k.is_active && (
                      <button
                        type="button"
                        onClick={() => handleRevoke(k.id as number)}
                        title="Révoquer"
                        className="p-1.5 rounded hover:bg-red-50 text-gray-500 hover:text-red-600"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </>
  );
}

// ---------------------------------------------------------------------------
// Main Users Page
// ---------------------------------------------------------------------------

export default function AdminUsersPage() {
  const [users, setUsers] = useState<Record<string, unknown>[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const [formOpen, setFormOpen] = useState(false);
  const [editUser, setEditUser] = useState<Record<string, unknown> | null>(null);

  const [keysOpen, setKeysOpen] = useState(false);
  const [keysUserId, setKeysUserId] = useState(0);
  const [keysIsPrestataire, setKeysIsPrestataire] = useState(false);

  const [deactivateOpen, setDeactivateOpen] = useState(false);
  const [deactivateUserId, setDeactivateUserId] = useState(0);

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20 };
      if (search) params.search = search;
      const data = await adminListUsers(params);
      setUsers(data.items);
      setTotal(data.total);
      setTotalPages(data.total_pages);
    } catch (err) {
      console.error('Fetch users error:', err);
    } finally {
      setLoading(false);
    }
  }, [page, search]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    setPage(1);
  }, [search]);

  const handleDeactivate = async () => {
    try {
      await adminDeactivateUser(deactivateUserId);
      setDeactivateOpen(false);
      await fetchUsers();
    } catch (err) {
      console.error('Deactivate error:', err);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Utilisateurs</h1>
          <p className="text-sm text-gray-500">{total} utilisateur{total !== 1 ? 's' : ''}</p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditUser(null);
            setFormOpen(true);
          }}
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Nouvel utilisateur
        </button>
      </div>

      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Rechercher un utilisateur..."
          className="w-full pl-9 pr-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="text-left px-4 py-3 font-medium text-gray-600">ID</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Utilisateur</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Rôles</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Pages autorisées</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Statut</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Créé le</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="text-center py-8 text-gray-400">
                    Chargement...
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-8 text-gray-400">
                    Aucun utilisateur trouvé
                  </td>
                </tr>
              ) : (
                users.map((u) => {
                  const userRoles = String(u.roles ?? 'user');
                  return (
                    <tr key={u.id as number} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="px-4 py-3 text-gray-500">{u.id as number}</td>
                      <td className="px-4 py-3 font-medium text-gray-900">{u.username as string}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {userRoles.split(',').map((r) => (
                            <span
                              key={r}
                              className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-50 text-blue-700"
                            >
                              {r.trim()}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        {userRoles.includes('admin') ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-50 text-blue-600">
                            Toutes
                          </span>
                        ) : (
                          <div className="flex flex-wrap gap-1">
                            {Array.isArray(u.permissions) && (u.permissions as string[]).length > 0
                              ? (u.permissions as string[]).map((p) => {
                                  const label = ALL_PERMISSIONS.find((ap) => ap.key === p)?.label || p;
                                  return (
                                    <span key={p} className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium bg-green-50 text-green-700">
                                      {label}
                                    </span>
                                  );
                                })
                              : <span className="text-xs text-gray-400">Aucune</span>
                            }
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        {u.is_active ? (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
                            Actif
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-700">
                            Inactif
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-gray-500 text-xs">
                        {u.created_at
                          ? new Date(u.created_at as string).toLocaleDateString('fr-FR')
                          : '-'}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            type="button"
                            title="Modifier"
                            onClick={() => {
                              setEditUser(u);
                              setFormOpen(true);
                            }}
                            className="p-1.5 rounded hover:bg-gray-100 text-gray-500 hover:text-blue-600"
                          >
                            <Pencil className="w-4 h-4" />
                          </button>
                          <button
                            type="button"
                            title="Clés API"
                            onClick={() => {
                              setKeysUserId(u.id as number);
                              setKeysIsPrestataire(userRoles.includes('prestataire'));
                              setKeysOpen(true);
                            }}
                            className="p-1.5 rounded hover:bg-gray-100 text-gray-500 hover:text-amber-600"
                          >
                            <Key className="w-4 h-4" />
                          </button>
                          {!!u.is_active && (
                            <button
                              type="button"
                              title="Désactiver"
                              onClick={() => {
                                setDeactivateUserId(u.id as number);
                                setDeactivateOpen(true);
                              }}
                              className="p-1.5 rounded hover:bg-red-50 text-gray-500 hover:text-red-600"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200">
            <p className="text-sm text-gray-500">Page {page} sur {totalPages}</p>
            <div className="flex gap-1">
              <button
                type="button"
                title="Page précédente"
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page <= 1}
                className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-30"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                type="button"
                title="Page suivante"
                onClick={() => setPage(Math.min(totalPages, page + 1))}
                disabled={page >= totalPages}
                className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-30"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      <UserFormModal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onSaved={fetchUsers}
        editUser={editUser}
      />

      <ApiKeysPanel
        userId={keysUserId}
        isPrestataire={keysIsPrestataire}
        open={keysOpen}
        onClose={() => {
          setKeysOpen(false);
          setKeysUserId(0);
        }}
      />

      <AdminConfirmDialog
        open={deactivateOpen}
        onClose={() => setDeactivateOpen(false)}
        onConfirm={handleDeactivate}
        title="Désactiver l'utilisateur"
        message="Êtes-vous sûr de vouloir désactiver cet utilisateur ? Il ne pourra plus se connecter."
        confirmLabel="Désactiver"
        confirmColor="red"
      />
    </div>
  );
}
