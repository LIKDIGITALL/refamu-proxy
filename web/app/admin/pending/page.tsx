'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Clock,
  CheckCircle2,
  XCircle,
  ChevronRight,
} from 'lucide-react';
import { adminGetPending, adminPublish, adminReject, adminBatchPublish } from '@/lib/admin-api';
import { MODEL_REGISTRY } from '@/lib/admin-model-registry';
import AdminConfirmDialog from '../components/AdminConfirmDialog';

interface PendingGroup {
  modelSlug: string;
  count: number;
  items: Record<string, unknown>[];
}

export default function AdminPendingPage() {
  const [groups, setGroups] = useState<PendingGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [publishing, setPublishing] = useState(false);

  // Reject dialog
  const [rejectOpen, setRejectOpen] = useState(false);
  const [rejectTarget, setRejectTarget] = useState<{ model: string; id: number } | null>(null);

  const fetchPending = async () => {
    setLoading(true);
    try {
      const data = await adminGetPending();
      const result: PendingGroup[] = [];
      for (const [slug, val] of Object.entries(data)) {
        result.push({ modelSlug: slug, count: val.count, items: val.items });
      }
      setGroups(result);
      setSelected(new Set());
    } catch (err) {
      console.error('Fetch pending error:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPending();
  }, []);

  const toggleSelect = (key: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const selectAll = () => {
    const all = new Set<string>();
    groups.forEach((g) => g.items.forEach((item) => all.add(`${g.modelSlug}:${item.id}`)));
    setSelected(all);
  };

  const handleBatchPublish = async () => {
    setPublishing(true);
    try {
      const items = Array.from(selected).map((key) => {
        const [type, id] = key.split(':');
        return { type, id: Number(id) };
      });
      await adminBatchPublish(items);
      await fetchPending();
    } catch (err) {
      console.error('Batch publish error:', err);
    } finally {
      setPublishing(false);
    }
  };

  const handlePublishOne = async (model: string, id: number) => {
    try {
      await adminPublish(model, id);
      await fetchPending();
    } catch (err) {
      console.error('Publish error:', err);
    }
  };

  const handleRejectConfirm = async (reason?: string) => {
    if (!rejectTarget) return;
    try {
      await adminReject(rejectTarget.model, rejectTarget.id, reason);
      setRejectOpen(false);
      setRejectTarget(null);
      await fetchPending();
    } catch (err) {
      console.error('Reject error:', err);
    }
  };

  const totalPending = groups.reduce((s, g) => s + g.count, 0);

  // Get primary display field for a model
  const getDisplayLabel = (slug: string, item: Record<string, unknown>): string => {
    const config = MODEL_REGISTRY[slug];
    if (!config) return `#${item.id}`;
    const firstCol = config.columns[0];
    return firstCol ? String(item[firstCol.key] ?? `#${item.id}`) : `#${item.id}`;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">En attente de validation</h1>
          <p className="text-sm text-gray-500 mt-1">
            {totalPending} enregistrement{totalPending !== 1 ? 's' : ''} en attente
          </p>
        </div>
        <div className="flex gap-2">
          {totalPending > 0 && (
            <>
              <button
                type="button"
                onClick={selectAll}
                className="text-sm text-blue-600 hover:text-blue-800 transition-colors"
              >
                Tout sélectionner
              </button>
              <button
                type="button"
                onClick={handleBatchPublish}
                disabled={selected.size === 0 || publishing}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-semibold hover:bg-green-700 disabled:opacity-50 transition-colors"
              >
                <CheckCircle2 className="w-4 h-4" />
                {publishing
                  ? 'Publication...'
                  : `Publier (${selected.size})`}
              </button>
            </>
          )}
        </div>
      </div>

      {loading ? (
        <div className="text-center py-12 text-gray-400">Chargement...</div>
      ) : groups.length === 0 ? (
        <div className="text-center py-16">
          <Clock className="w-12 h-12 text-gray-300 mx-auto mb-3" />
          <p className="text-gray-500">Aucun enregistrement en attente</p>
        </div>
      ) : (
        groups.map((group) => {
          const config = MODEL_REGISTRY[group.modelSlug];
          return (
            <div key={group.modelSlug} className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <h2 className="font-semibold text-gray-900">
                    {config?.labelPlural || group.modelSlug}
                  </h2>
                  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                    {group.count}
                  </span>
                </div>
                <Link
                  href={`/admin/data/${group.modelSlug}?publish_status=pending`}
                  className="text-sm text-blue-600 hover:text-blue-800 flex items-center gap-1"
                >
                  Voir tout <ChevronRight className="w-3 h-3" />
                </Link>
              </div>

              <div className="divide-y divide-gray-100">
                {group.items.map((item) => {
                  const key = `${group.modelSlug}:${item.id}`;
                  const isSelected = selected.has(key);
                  return (
                    <div
                      key={key}
                      className="px-4 py-3 flex items-center gap-3 hover:bg-gray-50 transition-colors"
                    >
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleSelect(key)}
                        className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">
                          {getDisplayLabel(group.modelSlug, item)}
                        </p>
                        <p className="text-xs text-gray-500">
                          ID: {item.id as number}
                          {config?.columns[1] && item[config.columns[1].key]
                            ? ` — ${item[config.columns[1].key]}`
                            : ''}
                        </p>
                      </div>
                      <div className="flex gap-1">
                        <button
                          type="button"
                          title="Publier"
                          onClick={() => handlePublishOne(group.modelSlug, item.id as number)}
                          className="p-1.5 rounded hover:bg-green-50 text-gray-500 hover:text-green-600"
                        >
                          <CheckCircle2 className="w-4 h-4" />
                        </button>
                        <button
                          type="button"
                          title="Rejeter"
                          onClick={() => {
                            setRejectTarget({ model: group.modelSlug, id: item.id as number });
                            setRejectOpen(true);
                          }}
                          className="p-1.5 rounded hover:bg-red-50 text-gray-500 hover:text-red-600"
                        >
                          <XCircle className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })
      )}

      <AdminConfirmDialog
        open={rejectOpen}
        onClose={() => {
          setRejectOpen(false);
          setRejectTarget(null);
        }}
        onConfirm={handleRejectConfirm}
        title="Rejeter"
        message="Êtes-vous sûr de vouloir rejeter cet enregistrement ? Il sera remis en brouillon."
        confirmLabel="Rejeter"
        confirmColor="red"
        showReasonField
      />
    </div>
  );
}
