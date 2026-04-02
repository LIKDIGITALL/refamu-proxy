'use client';

import { useEffect, useState, useCallback } from 'react';
import { useParams, useRouter, useSearchParams } from 'next/navigation';
import {
  Plus,
  Search,
  ChevronLeft,
  ChevronRight,
  Trash2,
  CheckCircle2,
  XCircle,
  Pencil,
  FolderOpen,
} from 'lucide-react';
import { getModelConfig } from '@/lib/admin-model-registry';
import { adminList, adminDelete, adminPublish, adminReject, adminFetchOptions } from '@/lib/admin-api';
import { useAdminAuth } from '../../context';
import AdminConfirmDialog from '../../components/AdminConfirmDialog';

// ---------------------------------------------------------------------------
// Publish status badge
// ---------------------------------------------------------------------------

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    published: 'bg-green-100 text-green-700',
    pending: 'bg-amber-100 text-amber-700',
    draft: 'bg-gray-100 text-gray-600',
  };
  const labels: Record<string, string> = {
    published: 'Publié',
    pending: 'En attente',
    draft: 'Brouillon',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${map[status] || map.draft}`}>
      {labels[status] || status}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function AdminDataModelPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const modelSlug = params.model as string;
  const config = getModelConfig(modelSlug);
  const { hasRole } = useAdminAuth();

  const [items, setItems] = useState<Record<string, unknown>[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState(searchParams.get('publish_status') || '');
  const [loading, setLoading] = useState(true);

  // Category filter — initialize from URL if navigating from categories page
  const [categories, setCategories] = useState<string[]>([]);
  const [categoryFilter, setCategoryFilter] = useState(
    searchParams.get('filter_field') && searchParams.get('filter_value')
      ? searchParams.get('filter_value') || ''
      : ''
  );

  // Confirm dialog state
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmAction, setConfirmAction] = useState<'delete' | 'reject'>('delete');
  const [confirmItemId, setConfirmItemId] = useState<number>(0);

  // Fetch categories if model has categoryEndpoint
  useEffect(() => {
    if (!config?.categoryEndpoint) return;
    adminFetchOptions(config.categoryEndpoint)
      .then(setCategories)
      .catch(() => {});
  }, [config?.categoryEndpoint]);

  const fetchData = useCallback(async () => {
    if (!config) return;
    setLoading(true);
    try {
      const p: Record<string, string | number> = { page, page_size: 20 };
      if (search) p.search = search;
      if (statusFilter) p.publish_status = statusFilter;
      if (categoryFilter && config.categoryField) {
        p.filter_field = config.categoryField;
        p.filter_value = categoryFilter;
      }
      const data = await adminList(modelSlug, p);
      setItems(data.items);
      setTotal(data.total);
      setTotalPages(data.total_pages);
    } catch (err) {
      console.error('Fetch error:', err);
    } finally {
      setLoading(false);
    }
  }, [config, modelSlug, page, search, statusFilter, categoryFilter]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Reset to page 1 on filter change
  useEffect(() => {
    setPage(1);
  }, [search, statusFilter, categoryFilter]);

  if (!config) {
    return (
      <div className="text-center py-20">
        <p className="text-lg text-gray-500">Modèle &quot;{modelSlug}&quot; non trouvé</p>
      </div>
    );
  }

  const handleDelete = (id: number) => {
    setConfirmAction('delete');
    setConfirmItemId(id);
    setConfirmOpen(true);
  };

  const handleReject = (id: number) => {
    setConfirmAction('reject');
    setConfirmItemId(id);
    setConfirmOpen(true);
  };

  const handleConfirm = async (reason?: string) => {
    try {
      if (confirmAction === 'delete') {
        await adminDelete(modelSlug, confirmItemId);
      } else {
        await adminReject(modelSlug, confirmItemId, reason);
      }
      setConfirmOpen(false);
      fetchData();
    } catch (err) {
      console.error('Action error:', err);
    }
  };

  const handlePublish = async (id: number) => {
    try {
      await adminPublish(modelSlug, id);
      fetchData();
    } catch (err) {
      console.error('Publish error:', err);
    }
  };

  const hasCategories = config.categoryField && categories.length > 0;

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">{config.labelPlural}</h1>
          <p className="text-sm text-gray-500">{total.toLocaleString('fr-FR')} enregistrement{total !== 1 ? 's' : ''}</p>
        </div>
        <button
          type="button"
          onClick={() => router.push(`/admin/data/${modelSlug}/new`)}
          className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-colors"
        >
          <Plus className="w-4 h-4" />
          Nouveau
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={config.searchPlaceholder}
            className="w-full pl-9 pr-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
        {hasCategories && (
          <select
            title={`Filtrer par ${config.categoryLabel || 'catégorie'}`}
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 max-w-xs"
          >
            <option value="">Tous les {config.categoryLabel?.toLowerCase() || 'catégories'}s</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        )}
        <select
          title="Filtrer par statut de publication"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">Tous les statuts</option>
          <option value="published">Publié</option>
          <option value="pending">En attente</option>
          <option value="draft">Brouillon</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                {!config.hideId && <th className="text-left px-4 py-3 font-medium text-gray-600 w-12">ID</th>}
                {config.columns.map((col) => (
                  <th key={col.key} className="text-left px-4 py-3 font-medium text-gray-600">
                    {col.label}
                  </th>
                ))}
                <th className="text-right px-4 py-3 font-medium text-gray-600 w-40">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={config.columns.length + (config.hideId ? 1 : 2)} className="text-center py-8 text-gray-400">
                    Chargement...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={config.columns.length + (config.hideId ? 1 : 2)} className="text-center py-8">
                    <FolderOpen className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                    <p className="text-gray-400">Aucun enregistrement trouvé</p>
                  </td>
                </tr>
              ) : (
                items.map((item) => (
                  <tr
                    key={item.id as number}
                    onClick={() => router.push(`/admin/data/${modelSlug}/${item.id}`)}
                    className="border-b border-gray-100 hover:bg-gray-50 transition-colors cursor-pointer"
                  >
                    {!config.hideId && <td className="px-4 py-3 text-gray-500">{item.id as number}</td>}
                    {config.columns.map((col) => (
                      <td key={col.key} className="px-4 py-3 text-gray-900">
                        {col.key === 'publish_status' ? (
                          <StatusBadge status={String(item[col.key] ?? 'draft')} />
                        ) : col.type === 'boolean' ? (
                          item[col.key] ? (
                            <span className="text-green-600">Oui</span>
                          ) : (
                            <span className="text-gray-400">Non</span>
                          )
                        ) : col.type === 'currency' ? (
                          <span className="text-right block font-medium tabular-nums">
                            {item[col.key] != null
                              ? `${Number(item[col.key]).toLocaleString('fr-FR')} F`
                              : '-'}
                          </span>
                        ) : col.type === 'percent' ? (
                          <span className="text-right block tabular-nums">
                            {item[col.key] != null
                              ? `${Number(item[col.key])}%`
                              : '-'}
                          </span>
                        ) : col.type === 'number' ? (
                          <span>
                            {item[col.key] != null
                              ? Number(item[col.key]).toLocaleString('fr-FR')
                              : '-'}
                          </span>
                        ) : (
                          <span className="truncate max-w-[200px] block">
                            {item[col.key] != null ? String(item[col.key]) : '-'}
                          </span>
                        )}
                      </td>
                    ))}
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1" onClick={(e) => e.stopPropagation()}>
                        <button
                          type="button"
                          title="Modifier"
                          onClick={() => router.push(`/admin/data/${modelSlug}/${item.id}`)}
                          className="p-1.5 rounded hover:bg-gray-100 text-gray-500 hover:text-blue-600"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>

                        {hasRole('admin', 'manager') &&
                          item.publish_status !== 'published' && (
                            <button
                              type="button"
                              title="Publier"
                              onClick={() => handlePublish(item.id as number)}
                              className="p-1.5 rounded hover:bg-green-50 text-gray-500 hover:text-green-600"
                            >
                              <CheckCircle2 className="w-4 h-4" />
                            </button>
                          )}

                        {hasRole('admin', 'manager') &&
                          item.publish_status === 'pending' && (
                            <button
                              type="button"
                              title="Rejeter"
                              onClick={() => handleReject(item.id as number)}
                              className="p-1.5 rounded hover:bg-amber-50 text-gray-500 hover:text-amber-600"
                            >
                              <XCircle className="w-4 h-4" />
                            </button>
                          )}

                        {hasRole('admin', 'manager') && config.canDelete !== false && (
                          <button
                            type="button"
                            title="Supprimer"
                            onClick={() => handleDelete(item.id as number)}
                            className="p-1.5 rounded hover:bg-red-50 text-gray-500 hover:text-red-600"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200">
            <p className="text-sm text-gray-500">
              Page {page} sur {totalPages}
            </p>
            <div className="flex gap-1">
              <button
                type="button"
                title="Page précédente"
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page <= 1}
                className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                type="button"
                title="Page suivante"
                onClick={() => setPage(Math.min(totalPages, page + 1))}
                disabled={page >= totalPages}
                className="p-1.5 rounded hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Confirm Dialog */}
      <AdminConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={handleConfirm}
        title={confirmAction === 'delete' ? 'Supprimer' : 'Rejeter'}
        message={
          confirmAction === 'delete'
            ? 'Êtes-vous sûr de vouloir supprimer cet enregistrement ? Cette action est irréversible.'
            : 'Êtes-vous sûr de vouloir rejeter cet enregistrement ? Il sera remis en brouillon.'
        }
        confirmLabel={confirmAction === 'delete' ? 'Supprimer' : 'Rejeter'}
        confirmColor={confirmAction === 'delete' ? 'red' : 'blue'}
        showReasonField={confirmAction === 'reject'}
      />
    </div>
  );
}
