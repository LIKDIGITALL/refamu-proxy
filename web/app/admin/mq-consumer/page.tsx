'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Zap,
  Layers,
  HardDrive,
  RefreshCw,
  ArrowUpDown,
  Clock,
  Wifi,
  WifiOff,
  BarChart3,
  Hash,
  Timer,
} from 'lucide-react';
import { useAdminAuth } from '../context';
import {
  fetchMqConsumerHealth,
  fetchMqConsumerMetrics,
  MqConsumerHealth,
  MqConsumerMetrics,
} from '@/lib/admin-api';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${Math.round(seconds)}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${Math.round(seconds % 60)}s`;
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (h < 24) return `${h}h ${m}m`;
  const d = Math.floor(h / 24);
  return `${d}j ${h % 24}h ${m}m`;
}

function formatTimestamp(ts: string): string {
  try {
    const d = new Date(ts);
    return d.toLocaleString('fr-FR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  } catch {
    return ts;
  }
}

const LANE_META: Record<string, { label: string; color: string; bgColor: string; borderColor: string; icon: typeof Zap; description: string }> = {
  fast: {
    label: 'Fast',
    color: 'text-emerald-700',
    bgColor: 'bg-emerald-50',
    borderColor: 'border-emerald-200',
    icon: Zap,
    description: 'Lookups unitaires, valeurs distinctes',
  },
  normal: {
    label: 'Normal',
    color: 'text-blue-700',
    bgColor: 'bg-blue-50',
    borderColor: 'border-blue-200',
    icon: Layers,
    description: 'Listes paginées, recherche, stats',
  },
  bulk: {
    label: 'Bulk',
    color: 'text-purple-700',
    bgColor: 'bg-purple-50',
    borderColor: 'border-purple-200',
    icon: HardDrive,
    description: 'Exports volumineux',
  },
};

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function MqConsumerPage() {
  const { hasRole } = useAdminAuth();
  const [health, setHealth] = useState<MqConsumerHealth | null>(null);
  const [metrics, setMetrics] = useState<MqConsumerMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [lastRefresh, setLastRefresh] = useState<Date | null>(null);

  const fetchData = useCallback(async () => {
    try {
      const [h, m] = await Promise.all([
        fetchMqConsumerHealth(),
        fetchMqConsumerMetrics(),
      ]);
      setHealth(h);
      setMetrics(m);
      setError(null);
      setLastRefresh(new Date());
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Erreur de connexion';
      setError(msg);
      setHealth(null);
      setMetrics(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchData]);

  const isHealthy = health?.status === 'healthy';
  const totalProcessed = health?.total_processed ?? 0;
  const totalErrors = health?.total_errors ?? 0;
  const errorRate = totalProcessed + totalErrors > 0
    ? ((totalErrors / (totalProcessed + totalErrors)) * 100).toFixed(1)
    : '0.0';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Activity className="w-6 h-6 text-blue-600" />
            Consumer MQ
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Monitoring du consumer RabbitMQ RefAMU (Request/Reply)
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
            Auto {autoRefresh ? '5s' : 'off'}
          </button>
          <button
            type="button"
            onClick={fetchData}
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
            <p className="text-sm font-medium text-red-800">Consumer inaccessible</p>
            <p className="text-xs text-red-600">{error}</p>
          </div>
        </div>
      )}

      {/* Status + summary cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Status */}
        <div className={`rounded-xl border p-4 ${
          loading ? 'bg-gray-50 border-gray-200' :
          error ? 'bg-red-50 border-red-200' :
          isHealthy ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'
        }`}>
          <div className="flex items-center gap-2 mb-2">
            {loading ? (
              <RefreshCw className="w-5 h-5 text-gray-400 animate-spin" />
            ) : error ? (
              <WifiOff className="w-5 h-5 text-red-500" />
            ) : isHealthy ? (
              <CheckCircle2 className="w-5 h-5 text-green-600" />
            ) : (
              <XCircle className="w-5 h-5 text-red-600" />
            )}
            <span className="text-xs font-medium text-gray-500 uppercase">Statut</span>
          </div>
          <p className={`text-lg font-bold ${
            loading ? 'text-gray-400' :
            error ? 'text-red-700' :
            isHealthy ? 'text-green-700' : 'text-red-700'
          }`}>
            {loading ? 'Chargement...' : error ? 'Hors ligne' : isHealthy ? 'En ligne' : 'Dégradé'}
          </p>
          {health && (
            <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
              {health.rabbitmq_connected ? (
                <><Wifi className="w-3 h-3 text-green-500" /> RabbitMQ connecté</>
              ) : (
                <><WifiOff className="w-3 h-3 text-red-500" /> RabbitMQ déconnecté</>
              )}
            </p>
          )}
        </div>

        {/* Uptime */}
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-2 mb-2">
            <Clock className="w-5 h-5 text-blue-500" />
            <span className="text-xs font-medium text-gray-500 uppercase">Uptime</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {health ? formatUptime(health.uptime_seconds) : '--'}
          </p>
          {health && (
            <p className="text-xs text-gray-500 mt-1">
              Exchange : {health.exchange}
            </p>
          )}
        </div>

        {/* Total processed */}
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center gap-2 mb-2">
            <ArrowUpDown className="w-5 h-5 text-blue-500" />
            <span className="text-xs font-medium text-gray-500 uppercase">Traités</span>
          </div>
          <p className="text-lg font-bold text-gray-900">
            {totalProcessed.toLocaleString('fr-FR')}
          </p>
          <p className="text-xs text-gray-500 mt-1">messages traités avec succès</p>
        </div>

        {/* Error rate */}
        <div className={`rounded-xl border p-4 ${
          totalErrors > 0 ? 'bg-amber-50 border-amber-200' : 'bg-white border-gray-200'
        }`}>
          <div className="flex items-center gap-2 mb-2">
            <AlertTriangle className={`w-5 h-5 ${totalErrors > 0 ? 'text-amber-500' : 'text-gray-400'}`} />
            <span className="text-xs font-medium text-gray-500 uppercase">Erreurs</span>
          </div>
          <p className={`text-lg font-bold ${totalErrors > 0 ? 'text-amber-700' : 'text-gray-900'}`}>
            {totalErrors.toLocaleString('fr-FR')}
          </p>
          <p className="text-xs text-gray-500 mt-1">
            Taux d&apos;erreur : {errorRate}%
          </p>
        </div>
      </div>

      {/* Lanes detail */}
      {health && (
        <div>
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3 flex items-center gap-2">
            <BarChart3 className="w-4 h-4" />
            Lanes (canaux de traitement)
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {Object.entries(health.lanes).map(([laneName, lane]) => {
              const meta = LANE_META[laneName] || {
                label: laneName,
                color: 'text-gray-700',
                bgColor: 'bg-gray-50',
                borderColor: 'border-gray-200',
                icon: Layers,
                description: '',
              };
              const Icon = meta.icon;
              const laneTotal = lane.processed + lane.errors;
              const laneErrorRate = laneTotal > 0
                ? ((lane.errors / laneTotal) * 100).toFixed(1)
                : '0.0';
              const successRate = laneTotal > 0
                ? (((lane.processed) / laneTotal) * 100).toFixed(1)
                : '100.0';

              return (
                <div
                  key={laneName}
                  className={`rounded-xl border ${meta.borderColor} ${meta.bgColor} p-5`}
                >
                  {/* Lane header */}
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-2">
                      <div className={`w-9 h-9 rounded-lg bg-white flex items-center justify-center shadow-sm`}>
                        <Icon className={`w-5 h-5 ${meta.color}`} />
                      </div>
                      <div>
                        <h3 className={`text-base font-bold ${meta.color}`}>{meta.label}</h3>
                        <p className="text-xs text-gray-500">{meta.description}</p>
                      </div>
                    </div>
                  </div>

                  {/* Queue info */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600 flex items-center gap-1.5">
                        <Hash className="w-3.5 h-3.5" /> Queue
                      </span>
                      <code className="text-xs bg-white px-2 py-0.5 rounded font-mono text-gray-700">
                        {lane.queue}
                      </code>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600 flex items-center gap-1.5">
                        <Layers className="w-3.5 h-3.5" /> Prefetch
                      </span>
                      <span className="font-semibold text-gray-900">{lane.prefetch}</span>
                    </div>

                    {/* Separator */}
                    <div className="h-px bg-white/70" />

                    {/* Metrics */}
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600 flex items-center gap-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5 text-green-500" /> Traités
                      </span>
                      <span className="font-bold text-gray-900">
                        {lane.processed.toLocaleString('fr-FR')}
                      </span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-600 flex items-center gap-1.5">
                        <XCircle className="w-3.5 h-3.5 text-red-500" /> Erreurs
                      </span>
                      <span className={`font-bold ${lane.errors > 0 ? 'text-red-600' : 'text-gray-900'}`}>
                        {lane.errors.toLocaleString('fr-FR')}
                      </span>
                    </div>

                    {/* Progress bar */}
                    {laneTotal > 0 && (
                      <div>
                        <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
                          <span>Taux de succès</span>
                          <span className="font-medium">{successRate}%</span>
                        </div>
                        <div className="w-full bg-white rounded-full h-2 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-green-500 transition-all duration-500"
                            style={{ width: `${successRate}%` }}
                          />
                        </div>
                      </div>
                    )}
                    {laneTotal === 0 && (
                      <p className="text-xs text-gray-400 text-center py-1">
                        Aucun message traité
                      </p>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Topology info */}
      {health && (
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
            Topologie
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
            <div>
              <span className="text-gray-500">Exchange</span>
              <p className="font-mono text-gray-900 mt-0.5">{health.exchange}</p>
            </div>
            <div>
              <span className="text-gray-500">Type</span>
              <p className="font-medium text-gray-900 mt-0.5">Topic (durable)</p>
            </div>
            <div>
              <span className="text-gray-500">Lanes</span>
              <p className="font-medium text-gray-900 mt-0.5">{Object.keys(health.lanes).length} canaux</p>
            </div>
            <div>
              <span className="text-gray-500">Dernière mise à jour</span>
              <p className="font-medium text-gray-900 mt-0.5">{formatTimestamp(health.timestamp)}</p>
            </div>
          </div>

          {/* Routing key examples */}
          <div className="mt-4 pt-4 border-t border-gray-100">
            <p className="text-xs font-medium text-gray-500 mb-2">Exemples de routing keys :</p>
            <div className="flex flex-wrap gap-2">
              {[
                'refamu.fast.acte.get',
                'refamu.normal.acte.list',
                'refamu.normal.search',
                'refamu.bulk.acte.export',
              ].map((key) => (
                <code
                  key={key}
                  className="text-xs bg-gray-50 text-gray-600 px-2 py-1 rounded-md font-mono border border-gray-100"
                >
                  {key}
                </code>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Loading skeleton */}
      {loading && !health && !error && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="bg-gray-100 rounded-xl h-64 animate-pulse" />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
