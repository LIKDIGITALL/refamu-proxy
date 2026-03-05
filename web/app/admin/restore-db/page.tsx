'use client';

import { useState, useRef } from 'react';
import { Database, Upload, ShieldCheck, AlertTriangle, CheckCircle2, Loader2, Info } from 'lucide-react';
import axios from 'axios';

interface DbInfo {
  tables: Record<string, number>;
  total_records: number;
  database_size: string;
}

interface RestoreResult {
  manifest: {
    timestamp: string;
    total_records: number;
    tables: Record<string, number>;
  } | null;
  post_restore_counts: Record<string, number>;
  total_records: number;
}

export default function RestoreDbPage() {
  const [masterPassword, setMasterPassword] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [dbInfo, setDbInfo] = useState<DbInfo | null>(null);
  const [restoreResult, setRestoreResult] = useState<RestoreResult | null>(null);
  const [confirming, setConfirming] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const reset = () => {
    setError('');
    setSuccess('');
    setRestoreResult(null);
  };

  const handleCheckDb = async () => {
    reset();
    if (!masterPassword) {
      setError('Veuillez saisir le mot de passe ma\u00eetre');
      return;
    }
    setLoading(true);
    try {
      const res = await axios.get('/api/v2/backup/info', {
        headers: { 'X-Master-Password': masterPassword },
      });
      setDbInfo(res.data.data);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Erreur de connexion';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleRestore = async () => {
    reset();
    if (!masterPassword) {
      setError('Veuillez saisir le mot de passe ma\u00eetre');
      return;
    }
    if (!file) {
      setError('Veuillez s\u00e9lectionner un fichier de sauvegarde (.zip)');
      return;
    }

    if (!confirming) {
      setConfirming(true);
      return;
    }
    setConfirming(false);

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('master_password', masterPassword);

      const res = await axios.post('/api/v2/backup/restore', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 600000,
      });
      setSuccess(res.data.message || 'Restauration r\u00e9ussie');
      setRestoreResult(res.data.data);
      setDbInfo(null);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Erreur de restauration';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-8">
      <div className="w-full max-w-lg">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-full bg-amber-100 mb-4">
            <Database className="w-7 h-7 text-amber-600" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900">Restauration de la base</h1>
          <p className="text-sm text-gray-500 mt-1">
            REFERAMU &mdash; Restaurer une sauvegarde
          </p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-5">
          {/* Error */}
          {error && (
            <div className="flex items-start gap-2 bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
              <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {/* Success */}
          {success && (
            <div className="flex items-start gap-2 bg-green-50 text-green-700 text-sm px-4 py-3 rounded-lg border border-green-200">
              <CheckCircle2 className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <span>{success}</span>
            </div>
          )}

          {/* Master password */}
          <div>
            <label htmlFor="master-pw" className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1">
              <ShieldCheck className="w-4 h-4" />
              Mot de passe ma&icirc;tre
            </label>
            <input
              id="master-pw"
              type="password"
              value={masterPassword}
              onChange={(e) => { setMasterPassword(e.target.value); setConfirming(false); }}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500"
              placeholder="Saisir le mot de passe ma\u00eetre"
            />
          </div>

          {/* Check DB button */}
          <button
            type="button"
            onClick={handleCheckDb}
            disabled={loading || !masterPassword}
            className="w-full flex items-center justify-center gap-2 bg-gray-100 text-gray-700 py-2 rounded-lg text-sm font-medium hover:bg-gray-200 disabled:opacity-50 transition-colors"
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Info className="w-4 h-4" />}
            V&eacute;rifier la base actuelle
          </button>

          {/* DB Info */}
          {dbInfo && (
            <div className="bg-gray-50 rounded-lg p-4 text-sm space-y-2">
              <div className="flex justify-between">
                <span className="text-gray-500">Taille</span>
                <span className="font-medium">{dbInfo.database_size}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Total enregistrements</span>
                <span className="font-medium">{dbInfo.total_records.toLocaleString()}</span>
              </div>
              <div className="h-px bg-gray-200 my-1" />
              <div className="max-h-48 overflow-y-auto space-y-1">
                {Object.entries(dbInfo.tables)
                  .filter(([, count]) => count > 0)
                  .sort(([, a], [, b]) => b - a)
                  .map(([table, count]) => (
                    <div key={table} className="flex justify-between text-xs">
                      <span className="text-gray-500">{table}</span>
                      <span className="font-mono">{count.toLocaleString()}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Separator */}
          <div className="h-px bg-gray-200" />

          {/* File upload */}
          <div>
            <label htmlFor="backup-file" className="flex items-center gap-1.5 text-sm font-medium text-gray-700 mb-1">
              <Upload className="w-4 h-4" />
              Fichier de sauvegarde (.zip)
            </label>
            <input
              ref={fileRef}
              id="backup-file"
              type="file"
              accept=".zip"
              onChange={(e) => { setFile(e.target.files?.[0] || null); setConfirming(false); reset(); }}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm file:mr-3 file:py-1 file:px-3 file:rounded file:border-0 file:text-sm file:font-medium file:bg-amber-50 file:text-amber-700 hover:file:bg-amber-100"
            />
            {file && (
              <p className="text-xs text-gray-500 mt-1">
                {file.name} ({(file.size / 1024 / 1024).toFixed(1)} MB)
              </p>
            )}
          </div>

          {/* Confirm warning */}
          {confirming && (
            <div className="flex items-start gap-2 bg-amber-50 text-amber-800 text-sm px-4 py-3 rounded-lg border border-amber-200">
              <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <div>
                <p className="font-semibold">Attention !</p>
                <p>Cette action va remplacer toutes les donn&eacute;es actuelles de la base. Cliquez &agrave; nouveau pour confirmer.</p>
              </div>
            </div>
          )}

          {/* Restore button */}
          <button
            type="button"
            onClick={handleRestore}
            disabled={loading || !masterPassword || !file}
            className={`w-full flex items-center justify-center gap-2 py-2.5 rounded-lg text-sm font-semibold transition-colors disabled:opacity-50 ${
              confirming
                ? 'bg-red-600 text-white hover:bg-red-700'
                : 'bg-amber-600 text-white hover:bg-amber-700'
            }`}
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Restauration en cours...
              </>
            ) : confirming ? (
              'Confirmer la restauration'
            ) : (
              'Restaurer la base'
            )}
          </button>

          {/* Restore result */}
          {restoreResult && (
            <div className="bg-green-50 rounded-lg p-4 text-sm space-y-2">
              <p className="font-semibold text-green-800">Restauration termin&eacute;e</p>
              {restoreResult.manifest && (
                <div className="flex justify-between text-xs">
                  <span className="text-gray-500">Sauvegarde du</span>
                  <span>{new Date(restoreResult.manifest.timestamp).toLocaleString('fr-FR')}</span>
                </div>
              )}
              <div className="flex justify-between">
                <span className="text-gray-500">Total enregistrements</span>
                <span className="font-medium">{restoreResult.total_records.toLocaleString()}</span>
              </div>
              <div className="h-px bg-gray-200 my-1" />
              <div className="max-h-48 overflow-y-auto space-y-1">
                {Object.entries(restoreResult.post_restore_counts)
                  .filter(([, count]) => count > 0)
                  .sort(([, a], [, b]) => b - a)
                  .map(([table, count]) => (
                    <div key={table} className="flex justify-between text-xs">
                      <span className="text-gray-500">{table}</span>
                      <span className="font-mono">{count.toLocaleString()}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer link */}
        <div className="text-center mt-4">
          <a href="/admin/login" className="text-sm text-gray-500 hover:text-gray-700 transition-colors">
            &larr; Retour &agrave; la connexion
          </a>
        </div>
      </div>
    </div>
  );
}
