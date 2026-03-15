'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  Activity,
  ArrowDown,
  ArrowUp,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Search,
  Filter,
  Clock,
  Send,
  Inbox,
  BarChart3,
  Radio,
  CalendarDays,
} from 'lucide-react';
import { useAdminAuth } from '../context';
import {
  adminGetMessageLog,
  adminGetMessageLogStats,
  MessageLogItem,
  MessageLogStats,
  fetchMqConsumerHealth,
  MqConsumerHealth,
} from '@/lib/admin-api';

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
      second: '2-digit',
    });
  } catch {
    return ts;
  }
}

function formatHour(ts: string): string {
  try {
    const d = new Date(ts);
    return d.toLocaleString('fr-FR', { hour: '2-digit', minute: '2-digit' });
  } catch {
    return ts;
  }
}

function cn(...classes: (string | false | undefined | null)[]): string {
  return classes.filter(Boolean).join(' ');
}

// ---------------------------------------------------------------------------
// Stat Card
// ---------------------------------------------------------------------------

function StatCard({
  label,
  value,
  icon: Icon,
  color = 'blue',
  sub,
}: {
  label: string;
  value: number | string;
  icon: React.ElementType;
  color?: string;
  sub?: string;
}) {
  const colors: Record<string, string> = {
    blue: 'bg-blue-50 text-blue-600 border-blue-200',
    green: 'bg-emerald-50 text-emerald-600 border-emerald-200',
    amber: 'bg-amber-50 text-amber-600 border-amber-200',
    red: 'bg-red-50 text-red-600 border-red-200',
    purple: 'bg-purple-50 text-purple-600 border-purple-200',
  };
  return (
    <div className={cn('rounded-lg border p-4', colors[color] || colors.blue)}>
      <div className="flex items-center gap-3">
        <Icon className="h-5 w-5 shrink-0" />
        <div className="min-w-0">
          <p className="text-2xl font-bold leading-none">{value}</p>
          <p className="mt-1 text-xs font-medium opacity-75">{label}</p>
          {sub && <p className="mt-0.5 text-[10px] opacity-60">{sub}</p>}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Timeline bar chart (simple CSS-based)
// ---------------------------------------------------------------------------

function TimelineChart({ data }: { data: MessageLogStats['timeline'] }) {
  if (!data || data.length === 0) {
    return (
      <div className="text-center text-sm text-gray-400 py-8">
        Aucune activite dans les dernieres 24h
      </div>
    );
  }

  // Group by hour, merge sent/received
  const hourMap: Record<string, { sent: number; received: number }> = {};
  for (const d of data) {
    if (!hourMap[d.hour]) hourMap[d.hour] = { sent: 0, received: 0 };
    if (d.direction === 'sent') hourMap[d.hour].sent = d.count;
    else hourMap[d.hour].received = d.count;
  }

  const hours = Object.keys(hourMap).sort();
  const maxVal = Math.max(
    1,
    ...hours.map((h) => hourMap[h].sent + hourMap[h].received)
  );

  return (
    <div className="flex items-end gap-1 h-32">
      {hours.map((h) => {
        const { sent, received } = hourMap[h];
        const total = sent + received;
        const pct = (total / maxVal) * 100;
        return (
          <div
            key={h}
            className="flex-1 flex flex-col items-center gap-0.5 min-w-0"
            title={`${formatHour(h)}: ${sent} envoyes, ${received} recus`}
          >
            <div className="w-full flex flex-col justify-end" style={{ height: '100px' }}>
              <div
                className="w-full bg-blue-400 rounded-t"
                style={{ height: `${(sent / maxVal) * 100}%`, minHeight: sent > 0 ? 2 : 0 }}
              />
              <div
                className="w-full bg-emerald-400"
                style={{ height: `${(received / maxVal) * 100}%`, minHeight: received > 0 ? 2 : 0 }}
              />
            </div>
            <span className="text-[9px] text-gray-400 truncate w-full text-center">
              {formatHour(h)}
            </span>
          </div>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Entity breakdown table
// ---------------------------------------------------------------------------

function EntityTable({
  data,
}: {
  data: Record<string, { sent: number; received: number; total: number }>;
}) {
  const entries = Object.entries(data).sort((a, b) => b[1].total - a[1].total);
  if (entries.length === 0)
    return <p className="text-sm text-gray-400">Aucune donnee</p>;

  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-xs text-gray-500 border-b">
          <th className="text-left py-1 font-medium">Type</th>
          <th className="text-right py-1 font-medium">
            <ArrowUp className="inline h-3 w-3" /> Envoyes
          </th>
          <th className="text-right py-1 font-medium">
            <ArrowDown className="inline h-3 w-3" /> Recus
          </th>
          <th className="text-right py-1 font-medium">Total</th>
        </tr>
      </thead>
      <tbody>
        {entries.map(([name, stats]) => (
          <tr key={name} className="border-b border-gray-50 hover:bg-gray-50">
            <td className="py-1.5 font-mono text-xs">{name || '(unknown)'}</td>
            <td className="py-1.5 text-right text-blue-600">{stats.sent}</td>
            <td className="py-1.5 text-right text-emerald-600">{stats.received}</td>
            <td className="py-1.5 text-right font-medium">{stats.total}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// ---------------------------------------------------------------------------
// Message row
// ---------------------------------------------------------------------------

function MessageRow({ msg }: { msg: MessageLogItem }) {
  const isSent = msg.direction === 'sent';
  const isError = msg.status === 'error';

  return (
    <tr className={cn('border-b border-gray-50 hover:bg-gray-50', isError && 'bg-red-50/50')}>
      <td className="py-2 px-2">
        <span
          className={cn(
            'inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium',
            isSent
              ? 'bg-blue-100 text-blue-700'
              : 'bg-emerald-100 text-emerald-700'
          )}
        >
          {isSent ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" />}
          {isSent ? 'Envoye' : 'Recu'}
        </span>
      </td>
      <td className="py-2 px-2">
        <span
          className={cn(
            'inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium',
            isError
              ? 'bg-red-100 text-red-700'
              : 'bg-green-100 text-green-700'
          )}
        >
          {isError ? <XCircle className="h-3 w-3" /> : <CheckCircle2 className="h-3 w-3" />}
          {msg.status}
        </span>
      </td>
      <td className="py-2 px-2 text-xs font-mono text-gray-700">
        {msg.entity_type || '--'}
      </td>
      <td className="py-2 px-2 text-xs text-gray-600">{msg.action || '--'}</td>
      <td className="py-2 px-2 text-xs font-mono text-gray-500 max-w-[160px] truncate" title={msg.exchange}>
        {msg.exchange}
      </td>
      <td className="py-2 px-2 text-xs text-gray-500 max-w-[140px] truncate" title={msg.routing_key || ''}>
        {msg.routing_key || '--'}
      </td>
      <td className="py-2 px-2 text-xs text-gray-500">{msg.record_id || '--'}</td>
      <td className="py-2 px-2 text-xs text-gray-400 max-w-[200px] truncate" title={msg.payload_summary || ''}>
        {msg.payload_summary || '--'}
      </td>
      <td className="py-2 px-2 text-xs text-gray-400 whitespace-nowrap">
        {formatDate(msg.created_at)}
      </td>
      {isError && msg.error_message && (
        <td className="py-2 px-2 text-xs text-red-500 max-w-[200px] truncate" title={msg.error_message}>
          {msg.error_message}
        </td>
      )}
    </tr>
  );
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------

export default function MonitoringPage() {
  const { user } = useAdminAuth();

  const [stats, setStats] = useState<MessageLogStats | null>(null);
  const [messages, setMessages] = useState<MessageLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [mqHealth, setMqHealth] = useState<MqConsumerHealth | null>(null);

  // Filters
  const [direction, setDirection] = useState('');
  const [entityType, setEntityType] = useState('');
  const [status, setStatus] = useState('');
  const [search, setSearch] = useState('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [statsRes, logRes] = await Promise.all([
        adminGetMessageLogStats({
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
        }),
        adminGetMessageLog({
          page,
          page_size: 50,
          direction: direction || undefined,
          entity_type: entityType || undefined,
          status: status || undefined,
          search: search || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
        }),
      ]);
      setStats(statsRes);
      setMessages(logRes.items);
      setTotal(logRes.total);
      setTotalPages(logRes.total_pages);
    } catch (err) {
      console.error('Failed to load monitoring data:', err);
    } finally {
      setLoading(false);
    }
  }, [page, direction, entityType, status, search, dateFrom, dateTo]);

  const loadHealth = useCallback(async () => {
    try {
      const h = await fetchMqConsumerHealth();
      setMqHealth(h);
    } catch {
      setMqHealth(null);
    }
  }, []);

  useEffect(() => {
    setLoading(true);
    loadData();
    loadHealth();
  }, [loadData, loadHealth]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(() => {
      loadData();
      loadHealth();
    }, 10000);
    return () => clearInterval(interval);
  }, [autoRefresh, loadData, loadHealth]);

  const resetFilters = () => {
    setDirection('');
    setEntityType('');
    setStatus('');
    setSearch('');
    setDateFrom('');
    setDateTo('');
    setPage(1);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
            <Activity className="h-6 w-6 text-blue-600" />
            Monitoring MQ
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Suivi en temps reel des messages RabbitMQ envoyes et recus
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
              className="rounded"
            />
            Auto-refresh (10s)
          </label>
          <button
            onClick={() => { setLoading(true); loadData(); loadHealth(); }}
            className="flex items-center gap-1.5 rounded-md bg-gray-100 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-200"
          >
            <RefreshCw className={cn('h-4 w-4', loading && 'animate-spin')} />
            Actualiser
          </button>
        </div>
      </div>

      {/* Service status banner */}
      {mqHealth && (
        <div
          className={cn(
            'rounded-lg border px-4 py-2 flex items-center gap-3 text-sm',
            mqHealth.status === 'healthy'
              ? 'bg-green-50 border-green-200 text-green-700'
              : 'bg-red-50 border-red-200 text-red-700'
          )}
        >
          <Radio className="h-4 w-4" />
          <span className="font-medium">Consumer Service:</span>
          <span>{mqHealth.status === 'healthy' ? 'Connecte' : 'Deconnecte'}</span>
          {mqHealth.rabbitmq_connected && (
            <span className="text-xs opacity-70 ml-2">
              RabbitMQ OK
            </span>
          )}
        </div>
      )}

      {/* Stats cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total messages" value={stats.total} icon={BarChart3} color="blue" />
          <StatCard
            label="Envoyes"
            value={stats.sent}
            icon={Send}
            color="purple"
            sub={`${stats.total > 0 ? Math.round((stats.sent / stats.total) * 100) : 0}%`}
          />
          <StatCard
            label="Recus"
            value={stats.received}
            icon={Inbox}
            color="green"
            sub={`${stats.total > 0 ? Math.round((stats.received / stats.total) * 100) : 0}%`}
          />
          <StatCard
            label="Erreurs"
            value={stats.errors}
            icon={AlertTriangle}
            color={stats.errors > 0 ? 'red' : 'amber'}
            sub={`${stats.total > 0 ? ((stats.errors / stats.total) * 100).toFixed(1) : 0}%`}
          />
        </div>
      )}

      {/* Timeline + Breakdown */}
      {stats && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Timeline chart */}
          <div className="rounded-lg border bg-white p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <Clock className="h-4 w-4" />
              Activite (24h)
            </h3>
            <div className="flex items-center gap-4 mb-2 text-xs text-gray-500">
              <span className="flex items-center gap-1">
                <span className="inline-block w-3 h-3 bg-blue-400 rounded" /> Envoyes
              </span>
              <span className="flex items-center gap-1">
                <span className="inline-block w-3 h-3 bg-emerald-400 rounded" /> Recus
              </span>
            </div>
            <TimelineChart data={stats.timeline} />
          </div>

          {/* Entity breakdown */}
          <div className="rounded-lg border bg-white p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
              <BarChart3 className="h-4 w-4" />
              Par type d&apos;entite
            </h3>
            <EntityTable data={stats.by_entity} />
          </div>
        </div>
      )}

      {/* Exchange breakdown */}
      {stats && Object.keys(stats.by_exchange).length > 0 && (
        <div className="rounded-lg border bg-white p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
            <Radio className="h-4 w-4" />
            Par exchange (clients / destinations)
          </h3>
          <EntityTable data={stats.by_exchange} />
        </div>
      )}

      {/* Filters */}
      <div className="rounded-lg border bg-white p-4">
        <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
          <Filter className="h-4 w-4" />
          Filtres
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3">
          <select
            value={direction}
            onChange={(e) => { setDirection(e.target.value); setPage(1); }}
            className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          >
            <option value="">Direction</option>
            <option value="sent">Envoyes</option>
            <option value="received">Recus</option>
          </select>
          <select
            value={entityType}
            onChange={(e) => { setEntityType(e.target.value); setPage(1); }}
            className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          >
            <option value="">Entite</option>
            <option value="patients">patients</option>
            <option value="actes">actes</option>
            <option value="produits">produits</option>
            <option value="sejours">sejours</option>
            <option value="prestataires">prestataires</option>
            <option value="prescripteurs">prescripteurs</option>
          </select>
          <select
            value={status}
            onChange={(e) => { setStatus(e.target.value); setPage(1); }}
            className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
          >
            <option value="">Statut</option>
            <option value="success">Succes</option>
            <option value="error">Erreur</option>
          </select>
          <div className="relative">
            <Search className="absolute left-2 top-1/2 -translate-y-1/2 h-4 w-4 text-gray-400" />
            <input
              type="text"
              placeholder="Rechercher..."
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1); }}
              className="w-full rounded-md border border-gray-300 pl-8 pr-2 py-1.5 text-sm"
            />
          </div>
          <div className="relative">
            <CalendarDays className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" />
            <input
              type="datetime-local"
              value={dateFrom}
              onChange={(e) => { setDateFrom(e.target.value); setPage(1); }}
              className="w-full rounded-md border border-gray-300 pl-8 pr-1 py-1.5 text-xs"
              title="Date debut"
            />
          </div>
          <div className="relative">
            <CalendarDays className="absolute left-2 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-gray-400" />
            <input
              type="datetime-local"
              value={dateTo}
              onChange={(e) => { setDateTo(e.target.value); setPage(1); }}
              className="w-full rounded-md border border-gray-300 pl-8 pr-1 py-1.5 text-xs"
              title="Date fin"
            />
          </div>
          <button
            onClick={resetFilters}
            className="rounded-md bg-gray-100 px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-200"
          >
            Reinitialiser
          </button>
        </div>
      </div>

      {/* Message log table */}
      <div className="rounded-lg border bg-white">
        <div className="px-4 py-3 border-b flex items-center justify-between">
          <h3 className="text-sm font-semibold text-gray-700">
            Messages ({total})
          </h3>
          <div className="flex items-center gap-2 text-sm text-gray-500">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="px-2 py-1 rounded hover:bg-gray-100 disabled:opacity-30"
            >
              &laquo; Precedent
            </button>
            <span>
              Page {page} / {totalPages}
            </span>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
              className="px-2 py-1 rounded hover:bg-gray-100 disabled:opacity-30"
            >
              Suivant &raquo;
            </button>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-gray-500 border-b bg-gray-50">
                <th className="text-left py-2 px-2 font-medium">Direction</th>
                <th className="text-left py-2 px-2 font-medium">Statut</th>
                <th className="text-left py-2 px-2 font-medium">Entite</th>
                <th className="text-left py-2 px-2 font-medium">Action</th>
                <th className="text-left py-2 px-2 font-medium">Exchange</th>
                <th className="text-left py-2 px-2 font-medium">Routing Key</th>
                <th className="text-left py-2 px-2 font-medium">Record ID</th>
                <th className="text-left py-2 px-2 font-medium">Resume</th>
                <th className="text-left py-2 px-2 font-medium">Date</th>
              </tr>
            </thead>
            <tbody>
              {messages.length === 0 ? (
                <tr>
                  <td colSpan={9} className="text-center py-8 text-gray-400">
                    {loading ? 'Chargement...' : 'Aucun message'}
                  </td>
                </tr>
              ) : (
                messages.map((msg) => <MessageRow key={msg.id} msg={msg} />)
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
