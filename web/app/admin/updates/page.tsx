'use client';

import { useEffect, useState, useCallback } from 'react';
import {
  RefreshCw,
  Database,
  FileSpreadsheet,
  Play,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Wrench,
} from 'lucide-react';
import {
  adminGetUpdateStatus,
  adminTriggerConsumerSync,
  adminImportSejours,
  adminImportPrescripteurs,
  adminImportPrestaplusRamo,
  adminImportTns,
  adminBackfillActesLibelle,
  adminCleanupTnsActesSansCode,
  UpdateStatus,
} from '@/lib/admin-api';
import { useAdminAuth } from '../context';

// ---------------------------------------------------------------------------
// Action button with loading/result state
// ---------------------------------------------------------------------------

function ActionButton({
  label,
  loadingLabel,
  icon: Icon,
  onClick,
  disabled,
  color = 'blue',
}: {
  label: string;
  loadingLabel: string;
  icon: typeof Play;
  onClick: () => Promise<void>;
  disabled?: boolean;
  color?: 'blue' | 'green' | 'amber';
}) {
  const [running, setRunning] = useState(false);

  const handleClick = async () => {
    setRunning(true);
    try {
      await onClick();
    } finally {
      setRunning(false);
    }
  };

  const colorClasses = {
    blue: 'bg-blue-600 hover:bg-blue-700',
    green: 'bg-green-600 hover:bg-green-700',
    amber: 'bg-amber-600 hover:bg-amber-700',
  };

  return (
    <button
      type="button"
      onClick={handleClick}
      disabled={running || disabled}
      className={`inline-flex items-center gap-1.5 px-3 py-2 text-white text-sm font-medium rounded-lg disabled:opacity-50 transition-colors ${colorClasses[color]}`}
    >
      {running ? (
        <Loader2 className="w-4 h-4 animate-spin" />
      ) : (
        <Icon className="w-4 h-4" />
      )}
      {running ? loadingLabel : label}
    </button>
  );
}

// ---------------------------------------------------------------------------
// Status card
// ---------------------------------------------------------------------------

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-gray-50 rounded-lg px-4 py-3">
      <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
      <p className="text-lg font-semibold text-gray-900 mt-0.5">
        {typeof value === 'number' ? value.toLocaleString('fr-FR') : value}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------------------
// TNS import types
// ---------------------------------------------------------------------------

const TNS_IMPORTS = [
  { key: 'actes-hospitalisation', label: 'Hospitalisation', fileKey: 'tns_hospitalisation' },
  { key: 'actes-labo-imagerie', label: 'Labo / Imagerie', fileKey: 'tns_labo' },
  { key: 'actes-non-ionisants', label: 'Non-Ionisants', fileKey: 'tns_non-ionisants' },
  { key: 'produits-sante', label: 'Produits Santé', fileKey: 'tns_produits' },
  { key: 'actes-specifiques', label: 'Actes Spécifiques', fileKey: 'tns_specifiques' },
];

const PRESTAPLUS_RAMO_IMPORTS = [
  {
    key: 'actes' as const,
    label: 'Actes',
    url: 'https://prestaplus.inam.tg/Control/exportExcel.php?type=actes',
  },
  {
    key: 'medicaments' as const,
    label: 'Médicaments',
    url: 'https://prestaplus.inam.tg/Control/exportExcel.php?type=medicaments',
  },
  {
    key: 'hospitalisation' as const,
    label: 'Hospitalisation',
    url: 'https://prestaplus.inam.tg/Control/exportExcel.php?type=hospitalisation',
  },
];

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function AdminUpdatesPage() {
  const { hasRole } = useAdminAuth();
  const isAdmin = hasRole('admin');

  const [status, setStatus] = useState<UpdateStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [messages, setMessages] = useState<
    { id: number; type: 'success' | 'error'; text: string }[]
  >([]);

  let msgId = 0;

  const addMessage = (type: 'success' | 'error', text: string) => {
    const id = ++msgId;
    setMessages((prev) => [...prev, { id, type, text }]);
    setTimeout(() => {
      setMessages((prev) => prev.filter((m) => m.id !== id));
    }, 8000);
  };

  const fetchStatus = useCallback(async () => {
    try {
      const data = await adminGetUpdateStatus();
      setStatus(data);
    } catch {
      // silently fail
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  const handleConsumerSync = async () => {
    try {
      const result = await adminTriggerConsumerSync();
      const parts: string[] = [];
      for (const [key, val] of Object.entries(result)) {
        const v = val as Record<string, unknown>;
        if (v.success) parts.push(`${key}: ${v.processed} traités`);
        else parts.push(`${key}: erreur`);
      }
      addMessage('success', `Synchronisation terminée — ${parts.join(', ')}`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors de la synchronisation');
    }
  };

  const handleImportSejours = async () => {
    try {
      const result = await adminImportSejours();
      addMessage('success', `Séjours: ${result.imported} importés (${result.deleted} supprimés)`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors de l\'import des séjours');
    }
  };

  const handleImportPrescripteurs = async () => {
    try {
      const result = await adminImportPrescripteurs();
      addMessage('success', `Prescripteurs: ${result.created} créés, ${result.updated} mis à jour`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors de l\'import des prescripteurs');
    }
  };

  const formatPrestaplusResult = (result: Record<string, unknown>) => {
    return Object.entries(result).map(([key, raw]) => {
      const value = raw as Record<string, unknown>;
      if (value.success === false) return `${key}: erreur`;
      const created = Number(value.created ?? 0);
      const updated = Number(value.updated ?? 0);
      const tariffsCreated = Number(value.tariffs_created ?? 0);
      const tariffsUpdated = Number(value.tariffs_updated ?? 0);
      const sejoursCreated = Number(value.sejours_created ?? 0);
      const sejoursUpdated = Number(value.sejours_updated ?? 0);
      const totalCreated = created + sejoursCreated;
      const totalUpdated = updated + sejoursUpdated;
      const tariffText = tariffsCreated || tariffsUpdated
        ? `, tarifs ${tariffsCreated}/${tariffsUpdated}`
        : '';
      return `${key}: ${totalCreated} créés, ${totalUpdated} mis à jour${tariffText}`;
    }).join(' — ');
  };

  const handleImportPrestaplusRamo = async (
    type: 'actes' | 'hospitalisation' | 'medicaments' | 'all',
    url?: string
  ) => {
    try {
      const result = await adminImportPrestaplusRamo(type, url);
      addMessage('success', `PRESTA+ RAMO: ${formatPrestaplusResult(result)}`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors de l\'import PRESTA+ RAMO');
    }
  };

  const handleImportTns = async (type: string, label: string) => {
    try {
      const result = await adminImportTns(type);
      const info = result[Object.keys(result)[0]] as Record<string, unknown> | undefined;
      if (info?.success === false) {
        addMessage('error', `TNS ${label}: ${info.error || 'erreur'}`);
      } else {
        addMessage('success', `TNS ${label}: import terminé`);
      }
      fetchStatus();
    } catch {
      addMessage('error', `Erreur lors de l'import TNS ${label}`);
    }
  };

  const handleImportTnsAll = async () => {
    try {
      const result = await adminImportTns('all');
      const parts: string[] = [];
      for (const [key, val] of Object.entries(result)) {
        const v = val as Record<string, unknown>;
        if (v.success) parts.push(`${key}: OK`);
        else parts.push(`${key}: erreur`);
      }
      addMessage('success', `TNS import terminé — ${parts.join(', ')}`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors de l\'import TNS');
    }
  };

  const handleBackfill = async () => {
    try {
      const result = await adminBackfillActesLibelle();
      addMessage('success', `Backfill: ${result.updated} libellé(s) remplis`);
    } catch {
      addMessage('error', 'Erreur lors du backfill');
    }
  };

  const handleCleanupTnsActesSansCode = async () => {
    try {
      const result = await adminCleanupTnsActesSansCode();
      addMessage('success', `Nettoyage: ${result.deleted} acte(s) TNS sans code supprimés`);
      fetchStatus();
    } catch {
      addMessage('error', 'Erreur lors du nettoyage des actes TNS sans code');
    }
  };

  const consumerActes = status?.consumer?.actes;
  const consumerMedicaments = status?.consumer?.medicaments;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Mise à jour</h1>
          <p className="text-sm text-gray-500 mt-1">
            Gérer les sources de données et lancer les mises à jour
          </p>
        </div>
        <button
          type="button"
          onClick={fetchStatus}
          className="inline-flex items-center gap-1.5 px-3 py-2 text-sm text-gray-600 hover:text-gray-800 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Actualiser
        </button>
      </div>

      {/* Messages */}
      {messages.map((msg) => (
        <div
          key={msg.id}
          className={`flex items-start gap-2 text-sm px-4 py-3 rounded-lg border ${
            msg.type === 'success'
              ? 'bg-green-50 text-green-700 border-green-200'
              : 'bg-red-50 text-red-700 border-red-200'
          }`}
        >
          {msg.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 mt-0.5 shrink-0" />
          ) : (
            <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" />
          )}
          {msg.text}
        </div>
      ))}

      {loading ? (
        <div className="text-center py-16 text-gray-400">Chargement...</div>
      ) : (
        <>
          {/* Section A: PrestaPlus / INAM Consumer */}
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-5 py-4 border-b border-gray-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Database className="w-5 h-5 text-blue-600" />
                <h2 className="font-semibold text-gray-900">
                  PrestaPlus / INAM
                </h2>
              </div>
              {isAdmin && (
                <ActionButton
                  label="Lancer une synchronisation"
                  loadingLabel="Synchronisation..."
                  icon={RefreshCw}
                  onClick={handleConsumerSync}
                />
              )}
            </div>
            <div className="p-5">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
                <StatCard label="Actes médicaux" value={status?.counts?.actes ?? 0} />
                <StatCard label="Produits pharma." value={status?.counts?.produits ?? 0} />
                <StatCard label="Tarifs" value={status?.counts?.tarifs ?? 0} />
                <StatCard label="Prestataires" value={status?.counts?.prestataires ?? 0} />
              </div>

              {(consumerActes || consumerMedicaments) && (
                <div className="border-t border-gray-100 pt-4">
                  <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">
                    État du crawler
                  </p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                    {consumerActes && (
                      <div className="bg-gray-50 rounded-lg px-4 py-3">
                        <p className="font-medium text-gray-900">Actes</p>
                        <p className="text-gray-500 mt-1">
                          Préfixe: <span className="font-mono">{consumerActes.current_prefix}</span>{' '}
                          — Offset: {consumerActes.current_offset}
                          — Cycles: {consumerActes.cycle_count}
                          — Total: {consumerActes.total_processed.toLocaleString('fr-FR')}
                        </p>
                        {consumerActes.last_run_at && (
                          <p className="text-xs text-gray-400 mt-1">
                            Dernier run: {new Date(consumerActes.last_run_at).toLocaleString('fr-FR')}
                          </p>
                        )}
                      </div>
                    )}
                    {consumerMedicaments && (
                      <div className="bg-gray-50 rounded-lg px-4 py-3">
                        <p className="font-medium text-gray-900">Médicaments</p>
                        <p className="text-gray-500 mt-1">
                          Préfixe: <span className="font-mono">{consumerMedicaments.current_prefix}</span>{' '}
                          — Offset: {consumerMedicaments.current_offset}
                          — Cycles: {consumerMedicaments.cycle_count}
                          — Total: {consumerMedicaments.total_processed.toLocaleString('fr-FR')}
                        </p>
                        {consumerMedicaments.last_run_at && (
                          <p className="text-xs text-gray-400 mt-1">
                            Dernier run: {new Date(consumerMedicaments.last_run_at).toLocaleString('fr-FR')}
                          </p>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Section B: PRESTA+ RAMO Excel exports */}
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-5 py-4 border-b border-gray-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-emerald-600" />
                <h2 className="font-semibold text-gray-900">PRESTA+ RAMO</h2>
              </div>
              {isAdmin && (
                <ActionButton
                  label="Tout importer"
                  loadingLabel="Import..."
                  icon={Play}
                  onClick={() => handleImportPrestaplusRamo('all')}
                  color="green"
                />
              )}
            </div>
            <div className="p-5">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {PRESTAPLUS_RAMO_IMPORTS.map((item) => (
                  <div key={item.key} className="border border-gray-200 rounded-lg p-4">
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="font-medium text-gray-900">{item.label}</h3>
                    </div>
                    <p className="text-xs text-gray-500 mb-3 break-all">{item.url}</p>
                    {isAdmin && (
                      <ActionButton
                        label="Importer"
                        loadingLabel="Import..."
                        icon={Play}
                        onClick={() => handleImportPrestaplusRamo(item.key, item.url)}
                        color="green"
                      />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Section B: Fichiers CNSS */}
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-5 py-4 border-b border-gray-200">
              <div className="flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-green-600" />
                <h2 className="font-semibold text-gray-900">Fichiers CNSS</h2>
              </div>
            </div>
            <div className="p-5 grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Séjours */}
              <div className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-medium text-gray-900">Séjours Hospitaliers</h3>
                  <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-medium">
                    {status?.counts?.sejours?.toLocaleString('fr-FR') ?? 0}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mb-3 break-all">
                  {status?.files?.sejours?.path || 'N/A'}
                </p>
                {status?.files?.sejours?.exists ? (
                  isAdmin && (
                    <ActionButton
                      label="Réimporter"
                      loadingLabel="Import..."
                      icon={Play}
                      onClick={handleImportSejours}
                      color="green"
                    />
                  )
                ) : (
                  <p className="text-xs text-amber-600">Fichier non trouvé</p>
                )}
              </div>

              {/* Prescripteurs */}
              <div className="border border-gray-200 rounded-lg p-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-medium text-gray-900">Prescripteurs</h3>
                  <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full font-medium">
                    {status?.counts?.prescripteurs?.toLocaleString('fr-FR') ?? 0}
                  </span>
                </div>
                <p className="text-xs text-gray-500 mb-3 break-all">
                  {status?.files?.prescripteurs?.path || 'N/A'}
                </p>
                {status?.files?.prescripteurs?.exists ? (
                  isAdmin && (
                    <ActionButton
                      label="Réimporter"
                      loadingLabel="Import..."
                      icon={Play}
                      onClick={handleImportPrescripteurs}
                      color="green"
                    />
                  )
                ) : (
                  <p className="text-xs text-amber-600">Fichier non trouvé</p>
                )}
              </div>
            </div>
          </div>

          {/* Section C: Fichiers TNS */}
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-5 py-4 border-b border-gray-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileSpreadsheet className="w-5 h-5 text-amber-600" />
                <h2 className="font-semibold text-gray-900">Fichiers TNS</h2>
              </div>
              {isAdmin && (
                <ActionButton
                  label="Tout importer"
                  loadingLabel="Import..."
                  icon={Play}
                  onClick={handleImportTnsAll}
                  color="amber"
                />
              )}
            </div>
            <div className="p-5">
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-5">
                <StatCard label="Catégories" value={status?.counts?.tns_categories ?? 0} />
                <StatCard label="Actes" value={status?.counts?.tns_actes ?? 0} />
                <StatCard label="Tarifs" value={status?.counts?.tns_tarifs ?? 0} />
                <StatCard label="Hosp." value={status?.counts?.tns_hospitalisation ?? 0} />
                <StatCard label="Produits" value={status?.counts?.tns_produits ?? 0} />
              </div>

              <div className="space-y-3">
                {TNS_IMPORTS.map((imp) => {
                  const fileInfo = status?.files?.[imp.fileKey];
                  return (
                    <div
                      key={imp.key}
                      className="flex items-center gap-3 border border-gray-200 rounded-lg px-4 py-3"
                    >
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900">{imp.label}</p>
                        <p className="text-xs text-gray-400 truncate">
                          {fileInfo?.path || 'N/A'}
                        </p>
                      </div>
                      {fileInfo?.exists ? (
                        <span className="text-xs text-green-600 shrink-0">Fichier OK</span>
                      ) : (
                        <span className="text-xs text-amber-600 shrink-0">Non trouvé</span>
                      )}
                      {isAdmin && fileInfo?.exists && (
                        <ActionButton
                          label="Importer"
                          loadingLabel="Import..."
                          icon={Play}
                          onClick={() => handleImportTns(imp.key, imp.label)}
                          color="amber"
                        />
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Section D: Maintenance */}
          {isAdmin && (
            <div className="bg-white rounded-xl border border-gray-200">
              <div className="px-5 py-4 border-b border-gray-200">
                <div className="flex items-center gap-2">
                  <Wrench className="w-5 h-5 text-gray-600" />
                  <h2 className="font-semibold text-gray-900">Maintenance</h2>
                </div>
              </div>
              <div className="p-5">
                <div className="space-y-3">
                  <div className="flex items-center justify-between border border-gray-200 rounded-lg px-4 py-3">
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        Remplir les libellés manquants
                      </p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        Extrait les libellés depuis extra_info pour les actes sans libellé
                      </p>
                    </div>
                    <ActionButton
                      label="Lancer"
                      loadingLabel="En cours..."
                      icon={Wrench}
                      onClick={handleBackfill}
                    />
                  </div>
                  <div className="flex items-center justify-between border border-gray-200 rounded-lg px-4 py-3">
                    <div>
                      <p className="text-sm font-medium text-gray-900">
                        Supprimer les actes TNS sans code
                      </p>
                      <p className="text-xs text-gray-500 mt-0.5">
                        Retire les en-têtes de section et lignes vides importées sans code
                      </p>
                    </div>
                    <ActionButton
                      label="Nettoyer"
                      loadingLabel="En cours..."
                      icon={Wrench}
                      onClick={handleCleanupTnsActesSansCode}
                      color="amber"
                    />
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
