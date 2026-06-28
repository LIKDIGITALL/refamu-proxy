'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Radio,
  Users,
  Bell,
  BellOff,
  CheckCircle2,
  XCircle,
  RefreshCw,
  ChevronDown,
  ChevronRight,
  Clock,
  Activity,
  AlertTriangle,
  Timer,
  Send,
  Hash,
} from 'lucide-react';
import { useAdminAuth } from '../context';
import {
  adminGetSubscribersSummary,
  adminDeactivateSubscriber,
  adminActivateSubscriber,
  adminDeactivateExchange,
  adminListSubscribers,
  SubscriberSummary,
  SubscriberClient,
  SubscriberItem,
} from '@/lib/admin-api';
import AdminConfirmDialog from '../components/AdminConfirmDialog';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatDate(ts: string | null): string {
  if (!ts) return '--';
  try {
    const d = new Date(ts);
    return d.toLocaleString('fr-FR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return ts;
  }
}

function timeAgo(ts: string | null): string {
  if (!ts) return 'jamais';
  try {
    const d = new Date(ts);
    const now = new Date();
    const diff = now.getTime() - d.getTime();
    const minutes = Math.floor(diff / 60000);
    if (minutes < 1) return "a l'instant";
    if (minutes < 60) return `il y a ${minutes}m`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `il y a ${hours}h`;
    const days = Math.floor(hours / 24);
    return `il y a ${days}j`;
  } catch {
    return ts;
  }
}

const ENTITY_COLORS: Record<string, { bg: string; text: string; border: string }> = {
  actes: { bg: 'bg-blue-50', text: 'text-blue-700', border: 'border-blue-200' },
  produits: { bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200' },
  sejours: { bg: 'bg-purple-50', text: 'text-purple-700', border: 'border-purple-200' },
  prestataires: { bg: 'bg-orange-50', text: 'text-orange-700', border: 'border-orange-200' },
  prescripteurs: { bg: 'bg-teal-50', text: 'text-teal-700', border: 'border-teal-200' },
  tarifs: { bg: 'bg-amber-50', text: 'text-amber-700', border: 'border-amber-200' },
  patients: { bg: 'bg-pink-50', text: 'text-pink-700', border: 'border-pink-200' },
};

function getEntityColor(entity: string) {
  return ENTITY_COLORS[entity] || { bg: 'bg-gray-50', text: 'text-gray-700', border: 'border-gray-200' };
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function SubscribersPage() {
  const { hasRole } = useAdminAuth();
  const [summary, setSummary] = useState<SubscriberSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(false);
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);
  const [expandedClients, setExpandedClients] = useState<Set<string>>(new Set());
  const [actionLoading, setActionLoading] = useState<string | null>(null);

  // Detail view for a specific exchange
  const [detailExchange, setDetailExchange] = useState<string | null>(null);
  const [detailSubs, setDetailSubs] = useState<SubscriberItem[]>([]);
  const [detailLoading, setDetailLoading] = useState(false);

  // Confirm dialog
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmAction, setConfirmAction] = useState<(() => Promise<void>) | null>(null);
  const [confirmTitle, setConfirmTitle] = useState('');
  const [confirmMessage, setConfirmMessage] = useState('');

  const fetchData = useCallback(async () => {
    try {
      const data = await adminGetSubscribersSummary();
      setSummary(data);
      setError(null);
      setLastRefresh(new Date());
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Erreur de connexion';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchData]);

  const toggleClient = (exchange: string) => {
    setExpandedClients((prev) => {
      const next = new Set(prev);
      if (next.has(exchange)) {
        next.delete(exchange);
      } else {
        next.add(exchange);
      }
      return next;
    });
  };

  const loadExchangeDetail = async (exchange: string) => {
    setDetailExchange(exchange);
    setDetailLoading(true);
    try {
      const data = await adminListSubscribers({ search: exchange, page_size: 100 });
      setDetailSubs(data.items);
    } catch {
      setDetailSubs([]);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleDeactivateExchange = (exchange: string) => {
    setConfirmTitle('Desactiver le client');
    setConfirmMessage(`Desactiver toutes les souscriptions pour "${exchange}" ? Ce client ne recevra plus de notifications.`);
    setConfirmAction(() => async () => {
      setActionLoading(exchange);
      try {
        await adminDeactivateExchange(exchange);
        await fetchData();
        if (detailExchange === exchange) {
          await loadExchangeDetail(exchange);
        }
      } finally {
        setActionLoading(null);
      }
    });
    setConfirmOpen(true);
  };

  const handleToggleSubscriber = async (sub: SubscriberItem) => {
    setActionLoading(`sub-${sub.id}`);
    try {
      if (sub.active) {
        await adminDeactivateSubscriber(sub.id);
      } else {
        await adminActivateSubscriber(sub.id);
      }
      await fetchData();
      if (detailExchange) {
        await loadExchangeDetail(detailExchange);
      }
    } finally {
      setActionLoading(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Radio className="w-6 h-6 text-blue-600" />
            Clients & Souscriptions
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Suivi des clients abonnes aux notifications de changement
          </p>
        </div>
        <div className="flex items-center gap-3">
          {lastRefresh && (
            <span className="text-xs text-gray-400">
              MAJ : {lastRefresh.toLocaleTimeString('fr-FR')}
            </span>
          )}
          <button
            type="button"
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              autoRefresh
                ? 'bg-green-50 text-green-700 border border-green-200'
                : 'bg-gray-100 text-gray-600 border border-gray-200'
            }`}
          >
            <Timer className="w-3.5 h-3.5" />
            Auto {autoRefresh ? '10s' : 'off'}
          </button>
          <button
            type="button"
            onClick={() => { setLoading(true); fetchData(); }}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            Rafraichir
          </button>
        </div>
      </div>

      {/* Error banner */}
      {error && (
        <div className="flex items-center gap-3 bg-red-50 border border-red-200 rounded-xl px-4 py-3">
          <AlertTriangle className="w-5 h-5 text-red-600 shrink-0" />
          <div className="flex-1">
            <p className="text-sm font-medium text-red-800">Erreur de chargement</p>
            <p className="text-xs text-red-600">{error}</p>
          </div>
        </div>
      )}

      {/* Summary cards */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex items-center gap-2 mb-2">
              <Users className="w-5 h-5 text-blue-500" />
              <span className="text-xs font-medium text-gray-500 uppercase">Clients</span>
            </div>
            <p className="text-2xl font-bold text-gray-900">
              {summary.unique_exchanges}
            </p>
            <p className="text-xs text-gray-500 mt-1">exchanges uniques enregistres</p>
          </div>

          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex items-center gap-2 mb-2">
              <Bell className="w-5 h-5 text-green-500" />
              <span className="text-xs font-medium text-gray-500 uppercase">Souscriptions actives</span>
            </div>
            <p className="text-2xl font-bold text-green-700">
              {summary.active_subscribers}
            </p>
            <p className="text-xs text-gray-500 mt-1">
              sur {summary.total_subscribers} total
            </p>
          </div>

          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex items-center gap-2 mb-2">
              <Hash className="w-5 h-5 text-purple-500" />
              <span className="text-xs font-medium text-gray-500 uppercase">Types de donnees</span>
            </div>
            <p className="text-2xl font-bold text-gray-900">
              {Object.keys(summary.by_entity).length}
            </p>
            <p className="text-xs text-gray-500 mt-1">entity types suivis</p>
          </div>

          <div className="bg-white rounded-xl border border-gray-200 p-4">
            <div className="flex items-center gap-2 mb-2">
              <Activity className="w-5 h-5 text-amber-500" />
              <span className="text-xs font-medium text-gray-500 uppercase">Couverture</span>
            </div>
            <div className="flex flex-wrap gap-1.5 mt-2">
              {Object.entries(summary.by_entity).map(([entity, counts]) => {
                const colors = getEntityColor(entity);
                return (
                  <span
                    key={entity}
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${colors.bg} ${colors.text} border ${colors.border}`}
                  >
                    {entity}
                    <span className="opacity-60">{counts.active}</span>
                  </span>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {/* Client list */}
      {summary && summary.clients.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3 flex items-center gap-2">
            <Users className="w-4 h-4" />
            Clients enregistres ({summary.clients.length})
          </h2>
          <div className="space-y-3">
            {summary.clients.map((client) => (
              <ClientCard
                key={client.reply_exchange}
                client={client}
                expanded={expandedClients.has(client.reply_exchange)}
                onToggle={() => toggleClient(client.reply_exchange)}
                onViewDetail={() => loadExchangeDetail(client.reply_exchange)}
                onDeactivate={() => handleDeactivateExchange(client.reply_exchange)}
                actionLoading={actionLoading === client.reply_exchange}
              />
            ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {summary && summary.clients.length === 0 && (
        <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
          <BellOff className="w-12 h-12 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-900 mb-2">Aucun client enregistre</h3>
          <p className="text-sm text-gray-500 max-w-md mx-auto">
            Les clients sont automatiquement enregistres lorsqu&apos;ils effectuent un pull
            de donnees via le protocole MQ RefAMU.
          </p>
        </div>
      )}

      {/* Detail panel */}
      {detailExchange && (
        <DetailPanel
          exchange={detailExchange}
          subscribers={detailSubs}
          loading={detailLoading}
          onClose={() => setDetailExchange(null)}
          onToggle={handleToggleSubscriber}
          actionLoading={actionLoading}
        />
      )}

      {/* Loading skeleton */}
      {loading && !summary && !error && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="bg-gray-100 rounded-xl h-28 animate-pulse" />
            ))}
          </div>
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-gray-100 rounded-xl h-24 animate-pulse" />
            ))}
          </div>
        </div>
      )}

      {/* Confirm dialog */}
      <AdminConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={async () => {
          if (confirmAction) await confirmAction();
          setConfirmOpen(false);
        }}
        title={confirmTitle}
        message={confirmMessage}
        confirmLabel="Desactiver"
        confirmColor="red"
      />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Client Card
// ---------------------------------------------------------------------------

function ClientCard({
  client,
  expanded,
  onToggle,
  onViewDetail,
  onDeactivate,
  actionLoading,
}: {
  client: SubscriberClient;
  expanded: boolean;
  onToggle: () => void;
  onViewDetail: () => void;
  onDeactivate: () => void;
  actionLoading: boolean;
}) {
  return (
    <div className={`bg-white rounded-xl border ${
      client.has_active ? 'border-gray-200' : 'border-gray-100 opacity-60'
    } overflow-hidden`}>
      {/* Header */}
      <div
        className="px-5 py-4 flex items-center gap-4 cursor-pointer hover:bg-gray-50 transition-colors"
        onClick={onToggle}
      >
        <div className="shrink-0">
          {expanded ? (
            <ChevronDown className="w-4 h-4 text-gray-400" />
          ) : (
            <ChevronRight className="w-4 h-4 text-gray-400" />
          )}
        </div>

        <div className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${
          client.has_active
            ? 'bg-green-50'
            : 'bg-gray-100'
        }`}>
          {client.has_active ? (
            <Radio className="w-5 h-5 text-green-600" />
          ) : (
            <BellOff className="w-5 h-5 text-gray-400" />
          )}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <code className="text-sm font-mono font-semibold text-gray-900 truncate">
              {client.reply_exchange}
            </code>
            {client.has_active ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-green-50 text-green-700 border border-green-200">
                <CheckCircle2 className="w-3 h-3" />
                actif
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-500">
                <XCircle className="w-3 h-3" />
                inactif
              </span>
            )}
          </div>
          <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
            <span className="flex items-center gap-1">
              <Bell className="w-3 h-3" />
              {client.subscription_count} souscription{client.subscription_count > 1 ? 's' : ''}
            </span>
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              Enregistre {timeAgo(client.last_registered)}
            </span>
            {client.last_notified && (
              <span className="flex items-center gap-1">
                <Send className="w-3 h-3" />
                Dernier envoi {timeAgo(client.last_notified)}
              </span>
            )}
          </div>
        </div>

        {/* Entity badges */}
        <div className="hidden lg:flex flex-wrap gap-1.5 shrink-0">
          {client.entities.slice(0, 4).map((e) => {
            const colors = getEntityColor(e.entity_type);
            return (
              <span
                key={e.entity_type}
                className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                  e.active
                    ? `${colors.bg} ${colors.text} border ${colors.border}`
                    : 'bg-gray-100 text-gray-400 border border-gray-200 line-through'
                }`}
              >
                {e.entity_type}
              </span>
            );
          })}
          {client.entities.length > 4 && (
            <span className="text-xs text-gray-400">+{client.entities.length - 4}</span>
          )}
        </div>
      </div>

      {/* Expanded detail */}
      {expanded && (
        <div className="border-t border-gray-100 px-5 py-4 bg-gray-50/50">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Subscriptions table */}
            <div>
              <h4 className="text-xs font-semibold text-gray-500 uppercase mb-2">
                Souscriptions
              </h4>
              <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-gray-50 text-xs text-gray-500 uppercase">
                      <th className="text-left px-3 py-2">Type</th>
                      <th className="text-left px-3 py-2">Statut</th>
                      <th className="text-left px-3 py-2">Dernier envoi</th>
                    </tr>
                  </thead>
                  <tbody>
                    {client.entities.map((e) => {
                      const colors = getEntityColor(e.entity_type);
                      return (
                        <tr key={e.entity_type} className="border-t border-gray-100">
                          <td className="px-3 py-2">
                            <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${colors.bg} ${colors.text}`}>
                              {e.entity_type}
                            </span>
                          </td>
                          <td className="px-3 py-2">
                            {e.active ? (
                              <span className="text-green-600 text-xs flex items-center gap-1">
                                <CheckCircle2 className="w-3 h-3" /> actif
                              </span>
                            ) : (
                              <span className="text-gray-400 text-xs flex items-center gap-1">
                                <XCircle className="w-3 h-3" /> inactif
                              </span>
                            )}
                          </td>
                          <td className="px-3 py-2 text-xs text-gray-500">
                            {e.last_notified_at ? formatDate(e.last_notified_at) : '--'}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Info & actions */}
            <div>
              <h4 className="text-xs font-semibold text-gray-500 uppercase mb-2">
                Details
              </h4>
              <div className="bg-white rounded-lg border border-gray-200 p-4 space-y-3">
                <div>
                  <span className="text-xs text-gray-500">Exchange</span>
                  <p className="font-mono text-sm text-gray-900 break-all">{client.reply_exchange}</p>
                </div>
                <div>
                  <span className="text-xs text-gray-500">Premier enregistrement</span>
                  <p className="text-sm text-gray-900">{formatDate(client.last_registered)}</p>
                </div>
                <div>
                  <span className="text-xs text-gray-500">Derniere notification</span>
                  <p className="text-sm text-gray-900">
                    {client.last_notified ? formatDate(client.last_notified) : 'Aucune notification envoyee'}
                  </p>
                </div>

                <div className="pt-2 flex gap-2">
                  <button
                    type="button"
                    onClick={(e) => { e.stopPropagation(); onViewDetail(); }}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200 hover:bg-blue-100 transition-colors"
                  >
                    <Activity className="w-3.5 h-3.5" />
                    Details complets
                  </button>
                  {client.has_active && (
                    <button
                      type="button"
                      onClick={(e) => { e.stopPropagation(); onDeactivate(); }}
                      disabled={actionLoading}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-red-50 text-red-700 border border-red-200 hover:bg-red-100 transition-colors disabled:opacity-50"
                    >
                      {actionLoading ? (
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <BellOff className="w-3.5 h-3.5" />
                      )}
                      Desactiver
                    </button>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Detail Panel (individual subscriptions for an exchange)
// ---------------------------------------------------------------------------

function DetailPanel({
  exchange,
  subscribers,
  loading,
  onClose,
  onToggle,
  actionLoading,
}: {
  exchange: string;
  subscribers: SubscriberItem[];
  loading: boolean;
  onClose: () => void;
  onToggle: (sub: SubscriberItem) => void;
  actionLoading: string | null;
}) {
  return (
    <div className="bg-white rounded-xl border border-blue-200 overflow-hidden">
      <div className="bg-blue-50 px-5 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-blue-600" />
          <h3 className="text-sm font-semibold text-blue-900">
            Souscriptions : <code className="font-mono">{exchange}</code>
          </h3>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="text-blue-400 hover:text-blue-700 transition-colors"
        >
          <XCircle className="w-5 h-5" />
        </button>
      </div>

      {loading ? (
        <div className="px-5 py-8 text-center text-gray-400">
          <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2" />
          Chargement...
        </div>
      ) : subscribers.length === 0 ? (
        <div className="px-5 py-8 text-center text-gray-400">
          Aucune souscription trouvee
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50 text-xs text-gray-500 uppercase">
                <th className="text-left px-4 py-2.5">ID</th>
                <th className="text-left px-4 py-2.5">Type entite</th>
                <th className="text-left px-4 py-2.5">Statut</th>
                <th className="text-left px-4 py-2.5">Enregistre le</th>
                <th className="text-left px-4 py-2.5">Derniere notification</th>
                <th className="text-right px-4 py-2.5">Actions</th>
              </tr>
            </thead>
            <tbody>
              {subscribers.map((sub) => {
                const colors = getEntityColor(sub.entity_type);
                const isLoading = actionLoading === `sub-${sub.id}`;
                return (
                  <tr key={sub.id} className="border-t border-gray-100 hover:bg-gray-50">
                    <td className="px-4 py-2.5 text-gray-500 font-mono text-xs">
                      #{sub.id}
                    </td>
                    <td className="px-4 py-2.5">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${colors.bg} ${colors.text} border ${colors.border}`}>
                        {sub.entity_type}
                      </span>
                    </td>
                    <td className="px-4 py-2.5">
                      {sub.active ? (
                        <span className="inline-flex items-center gap-1 text-green-600 text-xs">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Actif
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-gray-400 text-xs">
                          <XCircle className="w-3.5 h-3.5" /> Inactif
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-xs text-gray-600">
                      {formatDate(sub.registered_at)}
                    </td>
                    <td className="px-4 py-2.5 text-xs text-gray-600">
                      {sub.last_notified_at ? formatDate(sub.last_notified_at) : (
                        <span className="text-gray-400">--</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => onToggle(sub)}
                        disabled={isLoading}
                        className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs font-medium transition-colors disabled:opacity-50 ${
                          sub.active
                            ? 'bg-red-50 text-red-700 border border-red-200 hover:bg-red-100'
                            : 'bg-green-50 text-green-700 border border-green-200 hover:bg-green-100'
                        }`}
                      >
                        {isLoading ? (
                          <RefreshCw className="w-3 h-3 animate-spin" />
                        ) : sub.active ? (
                          <BellOff className="w-3 h-3" />
                        ) : (
                          <Bell className="w-3 h-3" />
                        )}
                        {sub.active ? 'Desactiver' : 'Activer'}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
