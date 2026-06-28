'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  HeartPulse,
  X,
  ShieldCheck,
  AlertTriangle,
} from 'lucide-react';
import { getDiseases, getAlds } from '@/lib/api';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface Disease {
  id: number;
  code: string;
  name: string;
  description: string | null;
  is_longterm: boolean;
  active: boolean;
  icd_version: string | null;
  symptoms: string | null;
  treatment: string | null;
  prevention: string | null;
  complications: string | null;
}

interface Ald {
  id: number;
  code: string;
  name: string;
  disease_code: string | null;
  is_longterm: boolean;
  active: boolean;
}

interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ---------------------------------------------------------------------------
// Detail Modal
// ---------------------------------------------------------------------------

function DiseaseDetailModal({
  disease,
  onClose,
}: {
  disease: Disease;
  onClose: () => void;
}) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />
      <div
        className="relative bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b bg-rose-50 flex items-center justify-between sticky top-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-rose-100 rounded-full flex items-center justify-center">
              <HeartPulse className="w-5 h-5 text-rose-600" />
            </div>
            <div>
              <h3 className="font-bold text-gray-900">{disease.name}</h3>
              <p className="text-xs text-gray-500 font-mono">{disease.code}</p>
            </div>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-400"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-4">
          <div className="flex flex-wrap gap-2">
            {disease.is_longterm && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-700">
                Longue durée
              </span>
            )}
            <span
              className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                disease.active
                  ? 'bg-green-100 text-green-800'
                  : 'bg-red-100 text-red-800'
              }`}
            >
              {disease.active ? 'Actif' : 'Inactif'}
            </span>
            {disease.icd_version && (
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-700">
                CIM {disease.icd_version}
              </span>
            )}
          </div>

          {disease.description && (
            <div>
              <p className="text-xs text-gray-500 mb-1">Description</p>
              <p className="text-sm text-gray-700">{disease.description}</p>
            </div>
          )}

          {disease.symptoms && (
            <div>
              <p className="text-xs text-gray-500 mb-1">Symptômes</p>
              <p className="text-sm text-gray-700">{disease.symptoms}</p>
            </div>
          )}

          {disease.treatment && (
            <div>
              <p className="text-xs text-gray-500 mb-1">Traitement</p>
              <p className="text-sm text-gray-700">{disease.treatment}</p>
            </div>
          )}

          {disease.prevention && (
            <div>
              <p className="text-xs text-gray-500 mb-1">Prévention</p>
              <p className="text-sm text-gray-700">{disease.prevention}</p>
            </div>
          )}

          {disease.complications && (
            <div>
              <p className="text-xs text-gray-500 mb-1">Complications</p>
              <p className="text-sm text-gray-700">{disease.complications}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

type Tab = 'diseases' | 'ald';

export default function PathologiesPage() {
  const [tab, setTab] = useState<Tab>('diseases');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 20;

  // Disease data
  const [diseases, setDiseases] = useState<PaginatedResponse<Disease> | null>(null);
  const [loadingDiseases, setLoadingDiseases] = useState(false);

  // ALD data
  const [alds, setAlds] = useState<PaginatedResponse<Ald> | null>(null);
  const [loadingAlds, setLoadingAlds] = useState(false);

  // Modal
  const [selectedDisease, setSelectedDisease] = useState<Disease | null>(null);

  const loading = tab === 'diseases' ? loadingDiseases : loadingAlds;

  // Load diseases
  const loadDiseases = useCallback(async () => {
    setLoadingDiseases(true);
    try {
      const params: Record<string, string | number> = { page, page_size: pageSize };
      if (search) params.search = search;
      const result = await getDiseases(params);
      setDiseases(result as unknown as PaginatedResponse<Disease>);
    } catch {
      setDiseases(null);
    } finally {
      setLoadingDiseases(false);
    }
  }, [page, search]);

  // Load ALDs
  const loadAlds = useCallback(async () => {
    setLoadingAlds(true);
    try {
      const params: Record<string, string | number> = { page, page_size: pageSize };
      if (search) params.search = search;
      const result = await getAlds(params);
      setAlds(result as unknown as PaginatedResponse<Ald>);
    } catch {
      setAlds(null);
    } finally {
      setLoadingAlds(false);
    }
  }, [page, search]);

  useEffect(() => {
    if (tab === 'diseases') loadDiseases();
    else loadAlds();
  }, [tab, loadDiseases, loadAlds]);

  // Reset page on filter change
  useEffect(() => {
    setPage(1);
  }, [search, tab]);

  const handleReset = () => {
    setSearch('');
    setPage(1);
  };

  const data = tab === 'diseases' ? diseases : alds;

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 bg-rose-50 rounded-xl flex items-center justify-center">
            <HeartPulse className="w-5 h-5 text-rose-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Pathologies & ALD</h1>
            <p className="text-sm text-gray-500">
              Référentiel des pathologies et affections longue durée
            </p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 bg-gray-100 rounded-lg p-1 mb-4 w-fit">
        <button
          type="button"
          onClick={() => setTab('diseases')}
          className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            tab === 'diseases'
              ? 'bg-white text-rose-700 shadow-sm'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          <HeartPulse className="w-4 h-4" />
          Pathologies
        </button>
        <button
          type="button"
          onClick={() => setTab('ald')}
          className={`flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors ${
            tab === 'ald'
              ? 'bg-white text-rose-700 shadow-sm'
              : 'text-gray-600 hover:text-gray-800'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          ALD
        </button>
      </div>

      {/* Search bar */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 mb-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={
                tab === 'diseases'
                  ? 'Rechercher par code ou libellé de pathologie...'
                  : 'Rechercher par code ou libellé ALD...'
              }
              className="w-full pl-10 pr-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-rose-400"
            />
          </div>
          {search && (
            <button
              type="button"
              onClick={handleReset}
              className="flex items-center gap-2 px-4 py-2.5 border border-gray-300 rounded-lg text-sm text-gray-600 hover:bg-gray-50 transition-colors"
            >
              <RotateCcw className="w-4 h-4" />
              Réinitialiser
            </button>
          )}
        </div>
        {data && (
          <div className="mt-3">
            <p className="text-sm text-gray-500">
              {data.total.toLocaleString('fr-FR')}{' '}
              {tab === 'diseases' ? 'pathologie' : 'ALD'}
              {data.total > 1 ? 's' : ''}
              {search ? ' (filtré)' : ''}
            </p>
          </div>
        )}
      </div>

      {/* Loading */}
      {loading && (
        <div className="flex items-center justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-rose-600" />
        </div>
      )}

      {/* Diseases table */}
      {!loading && tab === 'diseases' && diseases && diseases.items.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 bg-gray-50">
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Code</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Libellé</th>
                  <th className="px-4 py-3 text-center font-medium text-gray-600 hidden sm:table-cell">Longue durée</th>
                  <th className="px-4 py-3 text-center font-medium text-gray-600">Statut</th>
                </tr>
              </thead>
              <tbody>
                {diseases.items.map((d) => (
                  <tr
                    key={d.id}
                    onClick={() => setSelectedDisease(d)}
                    className="border-b border-gray-100 last:border-b-0 hover:bg-rose-50/50 cursor-pointer transition-colors"
                  >
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-rose-600 bg-rose-50 px-2 py-0.5 rounded">
                        {d.code}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{d.name}</p>
                      {d.description && (
                        <p className="text-xs text-gray-500 mt-0.5 line-clamp-1">{d.description}</p>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center hidden sm:table-cell">
                      {d.is_longterm ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium bg-amber-100 text-amber-700">
                          <AlertTriangle className="w-3 h-3" />
                          Oui
                        </span>
                      ) : (
                        <span className="text-xs text-gray-400">Non</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                          d.active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {d.active ? 'Actif' : 'Inactif'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {diseases.total_pages > 1 && (
            <div className="px-4 py-3 border-t border-gray-200 flex items-center justify-between">
              <p className="text-sm text-gray-500">
                Page {diseases.page} / {diseases.total_pages}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage(Math.max(1, page - 1))}
                  disabled={page <= 1}
                  className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={() => setPage(Math.min(diseases.total_pages, page + 1))}
                  disabled={page >= diseases.total_pages}
                  className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ALD table */}
      {!loading && tab === 'ald' && alds && alds.items.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 bg-gray-50">
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Code</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-600">Libellé</th>
                  <th className="px-4 py-3 text-left font-medium text-gray-600 hidden sm:table-cell">Code pathologie</th>
                  <th className="px-4 py-3 text-center font-medium text-gray-600">Statut</th>
                </tr>
              </thead>
              <tbody>
                {alds.items.map((a) => (
                  <tr
                    key={a.id}
                    className="border-b border-gray-100 last:border-b-0 hover:bg-rose-50/50 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-rose-600 bg-rose-50 px-2 py-0.5 rounded">
                        {a.code}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-gray-900">{a.name}</p>
                    </td>
                    <td className="px-4 py-3 hidden sm:table-cell">
                      {a.disease_code ? (
                        <span className="font-mono text-xs text-gray-600 bg-gray-100 px-2 py-0.5 rounded">
                          {a.disease_code}
                        </span>
                      ) : (
                        <span className="text-xs text-gray-400">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span
                        className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                          a.active ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                        }`}
                      >
                        {a.active ? 'Actif' : 'Inactif'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          {alds.total_pages > 1 && (
            <div className="px-4 py-3 border-t border-gray-200 flex items-center justify-between">
              <p className="text-sm text-gray-500">
                Page {alds.page} / {alds.total_pages}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage(Math.max(1, page - 1))}
                  disabled={page <= 1}
                  className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={() => setPage(Math.min(alds.total_pages, page + 1))}
                  disabled={page >= alds.total_pages}
                  className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Empty state */}
      {!loading && data && data.items.length === 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
          {tab === 'diseases' ? (
            <HeartPulse className="w-12 h-12 mx-auto mb-4 text-gray-300" />
          ) : (
            <ShieldCheck className="w-12 h-12 mx-auto mb-4 text-gray-300" />
          )}
          <p className="text-lg font-medium text-gray-500">
            {tab === 'diseases' ? 'Aucune pathologie trouvée' : 'Aucune ALD trouvée'}
          </p>
          <p className="text-sm text-gray-400 mt-1">
            Essayez de modifier vos critères de recherche
          </p>
          {search && (
            <button
              type="button"
              onClick={handleReset}
              className="mt-4 text-sm text-rose-600 hover:text-rose-800 font-medium"
            >
              Réinitialiser les filtres
            </button>
          )}
        </div>
      )}

      {/* Detail Modal */}
      {selectedDisease && (
        <DiseaseDetailModal
          disease={selectedDisease}
          onClose={() => setSelectedDisease(null)}
        />
      )}
    </div>
  );
}
