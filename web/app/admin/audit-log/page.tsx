'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  ScrollText,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { adminGetAuditLog } from '@/lib/admin-api';
import { MODEL_REGISTRY } from '@/lib/admin-model-registry';

const ACTION_LABELS: Record<string, { label: string; color: string }> = {
  create: { label: 'Création', color: 'bg-green-100 text-green-700' },
  update: { label: 'Modification', color: 'bg-blue-100 text-blue-700' },
  delete: { label: 'Suppression', color: 'bg-red-100 text-red-700' },
  publish: { label: 'Publication', color: 'bg-blue-100 text-blue-700' },
  reject: { label: 'Rejet', color: 'bg-amber-100 text-amber-700' },
};

const entityTypeOptions = Object.keys(MODEL_REGISTRY);
const actionOptions = Object.keys(ACTION_LABELS);

export default function AdminAuditLogPage() {
  const [items, setItems] = useState<Record<string, unknown>[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const [filterEntityType, setFilterEntityType] = useState('');
  const [filterAction, setFilterAction] = useState('');
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 30 };
      if (filterEntityType) params.entity_type = filterEntityType;
      if (filterAction) params.action = filterAction;
      const data = await adminGetAuditLog(params);
      setItems(data.items);
      setTotal(data.total);
      setTotalPages(data.total_pages);
    } catch (err) {
      console.error('Fetch audit log error:', err);
    } finally {
      setLoading(false);
    }
  }, [page, filterEntityType, filterAction]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    setPage(1);
  }, [filterEntityType, filterAction]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-gray-900">Journal d&apos;audit</h1>
        <p className="text-sm text-gray-500 mt-1">{total} entrée{total !== 1 ? 's' : ''}</p>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <select
          title="Filtrer par type d'entité"
          value={filterEntityType}
          onChange={(e) => setFilterEntityType(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">Tous les types</option>
          {entityTypeOptions.map((t) => (
            <option key={t} value={t}>
              {MODEL_REGISTRY[t]?.labelPlural || t}
            </option>
          ))}
        </select>
        <select
          title="Filtrer par action"
          value={filterAction}
          onChange={(e) => setFilterAction(e.target.value)}
          className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">Toutes les actions</option>
          {actionOptions.map((a) => (
            <option key={a} value={a}>
              {ACTION_LABELS[a]?.label || a}
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="text-left px-4 py-3 font-medium text-gray-600 w-40">Date</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Action</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Type</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600 w-20">ID</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Utilisateur</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600 w-20">IP</th>
                <th className="text-right px-4 py-3 font-medium text-gray-600 w-12" />
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} className="text-center py-8 text-gray-400">
                    Chargement...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-8">
                    <ScrollText className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                    <p className="text-gray-400">Aucune entrée dans le journal</p>
                  </td>
                </tr>
              ) : (
                items.map((entry) => {
                  const id = entry.id as number;
                  const isExpanded = expandedId === id;
                  const action = String(entry.action ?? '');
                  const actionInfo = ACTION_LABELS[action];
                  const entityType = String(entry.entity_type ?? '');
                  const modelConfig = MODEL_REGISTRY[entityType];

                  return (
                    <tr key={id} className="border-b border-gray-100">
                      <td colSpan={7} className="p-0">
                        <div
                          className="flex items-center hover:bg-gray-50 transition-colors cursor-pointer px-4 py-3"
                          onClick={() => setExpandedId(isExpanded ? null : id)}
                        >
                          <div className="w-40 text-xs text-gray-500 shrink-0">
                            {entry.created_at
                              ? new Date(entry.created_at as string).toLocaleString('fr-FR', {
                                  day: '2-digit',
                                  month: '2-digit',
                                  year: 'numeric',
                                  hour: '2-digit',
                                  minute: '2-digit',
                                })
                              : '-'}
                          </div>
                          <div className="flex-1 flex items-center gap-4 min-w-0">
                            <span
                              className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium shrink-0 ${
                                actionInfo?.color || 'bg-gray-100 text-gray-600'
                              }`}
                            >
                              {actionInfo?.label || action}
                            </span>
                            <span className="text-sm text-gray-900 truncate">
                              {modelConfig?.label || entityType}
                            </span>
                            <span className="text-xs text-gray-500">#{entry.entity_id as number}</span>
                          </div>
                          <div className="text-xs text-gray-500 w-20 shrink-0 text-center">
                            {entry.user_id ? `#${entry.user_id}` : '-'}
                          </div>
                          <div className="text-xs text-gray-400 w-20 shrink-0 text-center truncate">
                            {(entry.ip_address as string) || '-'}
                          </div>
                          <div className="w-8 flex justify-end shrink-0">
                            {entry.changes != null ? (
                              isExpanded ? (
                                <ChevronUp className="w-4 h-4 text-gray-400" />
                              ) : (
                                <ChevronDown className="w-4 h-4 text-gray-400" />
                              )
                            ) : null}
                          </div>
                        </div>
                        {isExpanded && entry.changes != null && (
                          <div className="px-4 pb-3">
                            <pre className="bg-gray-50 border border-gray-200 rounded-lg p-3 text-xs text-gray-700 overflow-x-auto">
                              {JSON.stringify(entry.changes, null, 2)}
                            </pre>
                          </div>
                        )}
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
    </div>
  );
}
