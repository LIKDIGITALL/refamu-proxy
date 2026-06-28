'use client';

import { useState, useEffect, useCallback, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Stethoscope,
  List,
  FolderTree,
  X,
} from 'lucide-react';
import { getActes, getActesChapitres, getActesStatuts } from '@/lib/api';
import { formatAmount, getStatutDisplay, tarifColors } from '../utils';
import { usePresta } from '../context';
import ActeDetailModal from '../components/ActeDetailModal';
import type { Acte, PaginatedResponse } from '../types';

/* ------------------------------------------------------------------ */
/* Chapitre Sidebar                                                    */
/* ------------------------------------------------------------------ */

function ChapitreSidebar({
  chapitres,
  loading,
  selectedChapitre,
  onSelectChapitre,
}: {
  chapitres: string[];
  loading: boolean;
  selectedChapitre: string;
  onSelectChapitre: (c: string) => void;
}) {
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [mobileExpanded, setMobileExpanded] = useState(false);

  const filtered = sidebarSearch.trim()
    ? chapitres.filter((c) => c.toLowerCase().includes(sidebarSearch.toLowerCase()))
    : chapitres;

  return (
    <div className="w-full md:w-72 shrink-0">
      {/* Mobile collapsible header */}
      <div className="md:hidden bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <button
          type="button"
          onClick={() => setMobileExpanded(!mobileExpanded)}
          className="w-full p-4 flex items-center justify-between bg-gray-50"
        >
          <div className="flex items-center gap-2">
            <FolderTree className="w-4 h-4 text-cnss-600" />
            <span className="font-bold text-gray-800">Chapitres</span>
            {selectedChapitre && (
              <span className="ml-2 px-2 py-0.5 bg-cnss-50 text-cnss-700 text-xs rounded-full truncate max-w-[150px]">
                {selectedChapitre}
              </span>
            )}
          </div>
          <ChevronDown
            className={`w-5 h-5 text-gray-500 transition-transform ${
              mobileExpanded ? 'rotate-180' : ''
            }`}
          />
        </button>

        {mobileExpanded && (
          <div className="border-t border-gray-200">
            <div className="p-3 border-b bg-gray-50">
              <input
                type="text"
                value={sidebarSearch}
                onChange={(e) => setSidebarSearch(e.target.value)}
                placeholder="Rechercher un chapitre..."
                className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-cnss-500 focus:border-transparent focus:outline-none"
              />
            </div>
            <div className="p-2 max-h-[50vh] overflow-y-auto">
              {loading ? (
                <div className="flex items-center justify-center py-4">
                  <Loader2 className="w-5 h-5 animate-spin text-cnss-600" />
                </div>
              ) : (
                <>
                  <div
                    className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm font-semibold transition-colors mb-2 border-b pb-2 ${
                      !selectedChapitre
                        ? 'bg-cnss-600 text-white'
                        : 'hover:bg-gray-100 text-gray-700'
                    }`}
                    onClick={() => { onSelectChapitre(''); setMobileExpanded(false); }}
                  >
                    <List className="w-4 h-4" />
                    Tous les chapitres
                  </div>
                  {filtered.map((c) => (
                    <div
                      key={c}
                      className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                        selectedChapitre === c
                          ? 'bg-cnss-600 text-white'
                          : 'hover:bg-gray-100 text-gray-700'
                      }`}
                      onClick={() => { onSelectChapitre(c); setMobileExpanded(false); }}
                    >
                      <span className="truncate flex-1">{c}</span>
                    </div>
                  ))}
                </>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Desktop sidebar */}
      <div className="hidden md:block bg-white rounded-xl shadow-sm border border-gray-200 h-fit max-h-[80vh] overflow-y-auto">
        <div className="p-4 border-b bg-gray-50 rounded-t-xl">
          <h3 className="font-bold text-gray-800 flex items-center gap-2">
            <FolderTree className="w-4 h-4 text-cnss-600" />
            Chapitres
          </h3>
          <div className="mt-2">
            <input
              type="text"
              value={sidebarSearch}
              onChange={(e) => setSidebarSearch(e.target.value)}
              placeholder="Rechercher un chapitre..."
              className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-cnss-500 focus:border-transparent focus:outline-none"
            />
          </div>
        </div>

        <div className="p-2">
          {loading ? (
            <div className="flex items-center justify-center py-4">
              <Loader2 className="w-5 h-5 animate-spin text-cnss-600" />
            </div>
          ) : (
            <>
              <div className="mb-2 border-b pb-2">
                <div
                  className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm font-semibold transition-colors ${
                    !selectedChapitre
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectChapitre('')}
                >
                  <List className="w-4 h-4" />
                  Tous les chapitres
                </div>
              </div>
              {filtered.map((c) => (
                <div
                  key={c}
                  className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                    selectedChapitre === c
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectChapitre(c)}
                >
                  <span className="truncate flex-1">{c}</span>
                </div>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Main Page Content                                                   */
/* ------------------------------------------------------------------ */

function ActesPageContent() {
  const searchParams = useSearchParams();
  const initialSearch = searchParams.get('search') || '';
  const { globalPrestataire } = usePresta();

  const [data, setData] = useState<PaginatedResponse<Acte> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(initialSearch);
  const [chapitre, setChapitre] = useState('');
  const [statut, setStatut] = useState('');
  const [page, setPage] = useState(1);
  const [chapitres, setChapitres] = useState<string[]>([]);
  const [chapitresLoading, setChapitresLoading] = useState(true);
  const [statuts, setStatuts] = useState<string[]>([]);
  const [selectedActe, setSelectedActe] = useState<{ code: string; acte?: Acte } | null>(null);

  // Load filter options once
  useEffect(() => {
    getActesChapitres()
      .then(setChapitres)
      .catch(() => {})
      .finally(() => setChapitresLoading(false));
    getActesStatuts().then(setStatuts).catch(() => {});
  }, []);

  // Fetch data
  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20 };
      if (search) params.search = search;
      if (chapitre) params.chapitre = chapitre;
      if (statut) params.statut = statut;
      if (globalPrestataire) params.type_prestataire = globalPrestataire;
      const result = await getActes(params);
      setData(result as unknown as PaginatedResponse<Acte>);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, chapitre, statut, globalPrestataire]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Reset page when global prestataire changes
  useEffect(() => {
    setPage(1);
  }, [globalPrestataire]);

  // Debounced search
  const [searchInput, setSearchInput] = useState(initialSearch);
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || chapitre || statut;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setChapitre('');
    setStatut('');
    setPage(1);
  };

  const handleSelectChapitre = (c: string) => {
    setChapitre(c);
    setPage(1);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Stethoscope className="w-6 h-6 text-cnss-600" />
          Actes Médicaux
        </h2>
        <p className="text-gray-600 mt-1">
          {data ? `${data.total.toLocaleString('fr-FR')} actes médicaux` : 'Chargement…'}
        </p>
      </div>

      {/* Two-column layout: Sidebar + Main */}
      <div className="flex flex-col md:flex-row gap-6">
        {/* Chapitre Sidebar */}
        <ChapitreSidebar
          chapitres={chapitres}
          loading={chapitresLoading}
          selectedChapitre={chapitre}
          onSelectChapitre={handleSelectChapitre}
        />

        {/* Main Content */}
        <div className="flex-1 min-w-0">
          {/* Filters */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="search"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Rechercher par code ou libellé..."
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
                />
              </div>

              <select
                title="Filtrer par statut"
                value={statut}
                onChange={(e) => { setStatut(e.target.value); setPage(1); }}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Tous les statuts</option>
                {statuts.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>

              {hasFilters && (
                <button
                  type="button"
                  onClick={resetFilters}
                  className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-800 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  <RotateCcw className="w-4 h-4" />
                  Réinitialiser
                </button>
              )}
            </div>

            {/* Active chapitre indicator */}
            {chapitre && (
              <div className="mt-3 flex items-center gap-2">
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-cnss-50 text-cnss-700">
                  <FolderTree className="w-3 h-3" />
                  {chapitre}
                  <button
                    type="button"
                    title="Retirer le filtre chapitre"
                    onClick={() => setChapitre('')}
                    className="ml-1 hover:bg-cnss-100 rounded-full p-0.5"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              </div>
            )}
          </div>

          {/* Table */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
            {loading ? (
              <div className="flex items-center justify-center py-16">
                <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
              </div>
            ) : data && data.items.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Code</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Libellé</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">Chapitre</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Tarifs prestataires</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Statut</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {data.items.map((acte) => {
                      const s = getStatutDisplay(acte.status);
                      const activeTarifs = acte.prices?.filter((t) => t.active) || [];
                      return (
                        <tr
                          key={acte.code}
                          onClick={() => setSelectedActe({ code: acte.code, acte })}
                          className="hover:bg-gray-50 cursor-pointer transition-colors"
                        >
                          <td className="px-4 py-3 text-sm font-mono text-cnss-600 font-medium whitespace-nowrap">
                            {acte.code}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 max-w-md">
                            <div className="line-clamp-2">{acte.label || '—'}</div>
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500 hidden md:table-cell max-w-[200px] truncate">
                            {acte.category || '—'}
                          </td>
                          <td className="px-4 py-3 hidden lg:table-cell">
                            <div className="flex flex-wrap gap-1">
                              {activeTarifs.length > 0 ? activeTarifs.map((t, i) => (
                                <span
                                  key={t.id}
                                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${tarifColors[i % tarifColors.length]}`}
                                >
                                  {(t.provider_type || t.type_prestataire || t.level_reference)
                                    ? `${t.provider_type || t.type_prestataire || t.level_reference}: ${formatAmount(t.base_price)}`
                                    : formatAmount(t.base_price)}
                                </span>
                              )) : <span className="text-xs text-gray-400">Aucun tarif</span>}
                            </div>
                          </td>
                          <td className="px-4 py-3 whitespace-nowrap">
                            {s ? (
                              <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${s.bg}`}>{s.label}</span>
                            ) : <span className="text-xs text-gray-400">—</span>}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-16 text-gray-500">
                <Stethoscope className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                <p className="text-lg font-medium">Aucun acte trouvé</p>
                <p className="text-sm mt-1">Essayez de modifier vos filtres</p>
              </div>
            )}
          </div>

          {/* Pagination — outside the table card */}
          {data && data.total_pages > 1 && (
            <div className="mt-4 flex items-center justify-between">
              <p className="text-sm text-gray-700">
                Page {data.page} sur {data.total_pages} ({data.total.toLocaleString('fr-FR')} résultats)
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                  className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Précédent
                </button>
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                  disabled={page >= data.total_pages}
                  className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Suivant
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Detail Modal */}
      {selectedActe && (
        <ActeDetailModal
          code={selectedActe.code}
          acte={selectedActe.acte}
          onClose={() => setSelectedActe(null)}
        />
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Export with Suspense boundary for useSearchParams                    */
/* ------------------------------------------------------------------ */

export default function ActesPage() {
  return (
    <Suspense fallback={
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex items-center justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
        </div>
      </div>
    }>
      <ActesPageContent />
    </Suspense>
  );
}
