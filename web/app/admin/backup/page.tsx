'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  HardDrive,
  Play,
  Download,
  Trash2,
  Loader2,
  AlertTriangle,
  CheckCircle2,
  Clock,
  ToggleLeft,
  ToggleRight,
  RefreshCw,
} from 'lucide-react';
import {
  adminGetBackupConfig,
  adminUpdateBackupConfig,
  adminTriggerBackup,
  adminDownloadBackupFile,
  adminDeleteBackupFile,
  BackupConfig,
} from '@/lib/admin-api';

const FREQUENCY_OPTIONS = [
  { value: 1, label: 'Toutes les heures' },
  { value: 6, label: 'Toutes les 6 heures' },
  { value: 12, label: 'Toutes les 12 heures' },
  { value: 24, label: 'Toutes les 24 heures' },
  { value: 48, label: 'Tous les 2 jours' },
  { value: 168, label: 'Toutes les semaines' },
];

export default function BackupSettingsPage() {
  const [config, setConfig] = useState<BackupConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [triggering, setTriggering] = useState(false);
  const [deletingFile, setDeletingFile] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const load = useCallback(async () => {
    try {
      const data = await adminGetBackupConfig();
      setConfig(data);
    } catch {
      setError('Impossible de charger la configuration');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Auto-dismiss success message
  useEffect(() => {
    if (!success) return;
    const t = setTimeout(() => setSuccess(''), 4000);
    return () => clearTimeout(t);
  }, [success]);

  const handleToggle = async () => {
    if (!config) return;
    setSaving(true);
    setError('');
    try {
      const data = await adminUpdateBackupConfig({ enabled: !config.enabled });
      setConfig({ ...config, ...data, backups: config.backups });
      setSuccess(data.enabled ? 'Sauvegarde automatique activée' : 'Sauvegarde automatique désactivée');
    } catch {
      setError('Erreur lors de la mise à jour');
    } finally {
      setSaving(false);
    }
  };

  const handleFrequencyChange = async (hours: number) => {
    if (!config) return;
    setSaving(true);
    setError('');
    try {
      const data = await adminUpdateBackupConfig({ frequency_hours: hours });
      setConfig({ ...config, ...data, backups: config.backups });
      setSuccess('Fréquence mise à jour');
    } catch {
      setError('Erreur lors de la mise à jour');
    } finally {
      setSaving(false);
    }
  };

  const handleRetentionChange = async (count: number) => {
    if (!config) return;
    setSaving(true);
    setError('');
    try {
      const data = await adminUpdateBackupConfig({ retention_count: count });
      setConfig({ ...config, ...data, backups: config.backups });
      setSuccess('Rétention mise à jour');
    } catch {
      setError('Erreur lors de la mise à jour');
    } finally {
      setSaving(false);
    }
  };

  const handleTrigger = async () => {
    setTriggering(true);
    setError('');
    try {
      const data = await adminTriggerBackup();
      setConfig(data);
      setSuccess('Sauvegarde effectuée');
    } catch {
      setError('Erreur lors de la sauvegarde');
    } finally {
      setTriggering(false);
    }
  };

  const handleDownload = async (filename: string) => {
    try {
      await adminDownloadBackupFile(filename);
    } catch {
      setError('Erreur lors du téléchargement');
    }
  };

  const handleDelete = async (filename: string) => {
    if (!config) return;
    setDeletingFile(filename);
    setError('');
    try {
      await adminDeleteBackupFile(filename);
      setConfig({
        ...config,
        backups: config.backups.filter((b) => b.filename !== filename),
      });
      setSuccess('Fichier supprimé');
    } catch {
      setError('Erreur lors de la suppression');
    } finally {
      setDeletingFile(null);
    }
  };

  const formatDate = (iso: string | null) => {
    if (!iso) return '—';
    try {
      return new Date(iso).toLocaleString('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return iso;
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
      </div>
    );
  }

  if (!config) {
    return (
      <div className="flex items-center justify-center py-20 text-red-600">
        Impossible de charger la configuration
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
            <HardDrive className="w-5 h-5 text-blue-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Sauvegardes</h1>
            <p className="text-sm text-gray-500">Configuration et historique des sauvegardes automatiques</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => { setLoading(true); load(); }}
          className="p-2 rounded-lg hover:bg-gray-100 text-gray-500"
          title="Actualiser"
        >
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {/* Alerts */}
      {error && (
        <div className="flex items-start gap-2 bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
          <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {success && (
        <div className="flex items-start gap-2 bg-green-50 text-green-700 text-sm px-4 py-3 rounded-lg border border-green-200">
          <CheckCircle2 className="w-4 h-4 mt-0.5 flex-shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {/* Config card */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 divide-y divide-gray-100">
        {/* Toggle */}
        <div className="flex items-center justify-between px-6 py-4">
          <div>
            <p className="text-sm font-medium text-gray-900">Sauvegarde automatique</p>
            <p className="text-xs text-gray-500 mt-0.5">
              {config.enabled ? 'Activée' : 'Désactivée'}
              {config.scheduler_running && config.enabled && ' — planificateur actif'}
            </p>
          </div>
          <button
            type="button"
            onClick={handleToggle}
            disabled={saving}
            className="text-gray-600 hover:text-gray-900 disabled:opacity-50"
          >
            {config.enabled ? (
              <ToggleRight className="w-10 h-10 text-blue-600" />
            ) : (
              <ToggleLeft className="w-10 h-10 text-gray-400" />
            )}
          </button>
        </div>

        {/* Frequency */}
        <div className="px-6 py-4">
          <label className="text-sm font-medium text-gray-900 block mb-2">Fréquence</label>
          <div className="flex flex-wrap gap-2">
            {FREQUENCY_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => handleFrequencyChange(opt.value)}
                disabled={saving}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  config.frequency_hours === opt.value
                    ? 'bg-blue-100 text-blue-700 ring-1 ring-blue-300'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                } disabled:opacity-50`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Retention */}
        <div className="px-6 py-4">
          <label className="text-sm font-medium text-gray-900 block mb-2">
            Nombre de sauvegardes conservées
          </label>
          <div className="flex items-center gap-3">
            <input
              type="number"
              min={1}
              max={100}
              value={config.retention_count}
              onChange={(e) => {
                const v = parseInt(e.target.value, 10);
                if (v >= 1) setConfig({ ...config, retention_count: v });
              }}
              onBlur={(e) => {
                const v = parseInt(e.target.value, 10);
                if (v >= 1 && v !== config.retention_count) handleRetentionChange(v);
              }}
              className="w-20 border border-gray-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            <span className="text-sm text-gray-500">
              Les sauvegardes les plus anciennes seront supprimées automatiquement
            </span>
          </div>
        </div>

        {/* Status */}
        <div className="px-6 py-4 space-y-2">
          <p className="text-sm font-medium text-gray-900">Statut</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-gray-400" />
              <span className="text-gray-500">Dernière sauvegarde :</span>
              <span className="font-medium">{formatDate(config.last_backup_at)}</span>
            </div>
            {config.next_backup_at && config.enabled && (
              <div className="flex items-center gap-2">
                <Clock className="w-4 h-4 text-gray-400" />
                <span className="text-gray-500">Prochaine :</span>
                <span className="font-medium">{formatDate(config.next_backup_at)}</span>
              </div>
            )}
            {config.last_backup_file && (
              <div className="flex items-center gap-2">
                <HardDrive className="w-4 h-4 text-gray-400" />
                <span className="text-gray-500">Dernier fichier :</span>
                <span className="font-medium">{config.last_backup_size} MB — {config.last_backup_records?.toLocaleString()} enr.</span>
              </div>
            )}
            {config.last_error && (
              <div className="flex items-start gap-2 col-span-2">
                <AlertTriangle className="w-4 h-4 text-red-500 mt-0.5" />
                <span className="text-red-600 text-xs">{config.last_error}</span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Manual trigger */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 px-6 py-4 flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-900">Sauvegarde manuelle</p>
          <p className="text-xs text-gray-500 mt-0.5">Lancer une sauvegarde immédiatement</p>
        </div>
        <button
          type="button"
          onClick={handleTrigger}
          disabled={triggering}
          className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {triggering ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              En cours...
            </>
          ) : (
            <>
              <Play className="w-4 h-4" />
              Sauvegarder maintenant
            </>
          )}
        </button>
      </div>

      {/* Backup files */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200">
        <div className="px-6 py-4 border-b border-gray-100">
          <p className="text-sm font-medium text-gray-900">
            Historique des sauvegardes ({config.backups.length})
          </p>
        </div>

        {config.backups.length === 0 ? (
          <div className="px-6 py-10 text-center text-sm text-gray-400">
            Aucune sauvegarde disponible
          </div>
        ) : (
          <div className="divide-y divide-gray-50">
            {config.backups.map((file) => (
              <div
                key={file.filename}
                className="px-6 py-3 flex items-center justify-between hover:bg-gray-50 transition-colors"
              >
                <div className="min-w-0 flex-1">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {file.filename}
                  </p>
                  <p className="text-xs text-gray-500">
                    {file.size_mb} MB — {formatDate(file.created_at)}
                  </p>
                </div>
                <div className="flex items-center gap-1 ml-4">
                  <button
                    type="button"
                    onClick={() => handleDownload(file.filename)}
                    className="p-2 rounded-lg hover:bg-blue-50 text-gray-500 hover:text-blue-600 transition-colors"
                    title="Télécharger"
                  >
                    <Download className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(file.filename)}
                    disabled={deletingFile === file.filename}
                    className="p-2 rounded-lg hover:bg-red-50 text-gray-500 hover:text-red-600 transition-colors disabled:opacity-50"
                    title="Supprimer"
                  >
                    {deletingFile === file.filename ? (
                      <Loader2 className="w-4 h-4 animate-spin" />
                    ) : (
                      <Trash2 className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
