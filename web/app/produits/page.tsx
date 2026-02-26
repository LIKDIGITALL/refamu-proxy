'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Pill,
  List,
  FolderTree,
  X,
} from 'lucide-react';
import { getProduits, getProduitsFormes, getProduitsStatuts, getProduitsGroupesTherapeutiques } from '@/lib/api';
import { getStatutDisplay } from '../utils';
import ProduitDetailModal from '../components/ProduitDetailModal';
import type { Produit, PaginatedResponse } from '../types';

/* ------------------------------------------------------------------ */
/* Groupe Thérapeutique Sidebar                                        */
/* ------------------------------------------------------------------ */

function GroupeSidebar({
  groupes,
  loading,
  selectedGroupe,
  onSelectGroupe,
}: {
  groupes: string[];
  loading: boolean;
  selectedGroupe: string;
  onSelectGroupe: (g: string) => void;
}) {
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [mobileExpanded, setMobileExpanded] = useState(false);

  const filtered = sidebarSearch.trim()
    ? groupes.filter((g) => g.toLowerCase().includes(sidebarSearch.toLowerCase()))
    : groupes;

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
            <span className="font-bold text-gray-800">Groupes Thérapeutiques</span>
            {selectedGroupe && (
              <span className="ml-2 px-2 py-0.5 bg-cnss-50 text-cnss-700 text-xs rounded-full truncate max-w-[150px]">
                {selectedGroupe}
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
                placeholder="Rechercher un groupe..."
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
                      !selectedGroupe
                        ? 'bg-cnss-600 text-white'
                        : 'hover:bg-gray-100 text-gray-700'
                    }`}
                    onClick={() => { onSelectGroupe(''); setMobileExpanded(false); }}
                  >
                    <List className="w-4 h-4" />
                    Tous les groupes
                  </div>
                  {filtered.map((g) => (
                    <div
                      key={g}
                      className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                        selectedGroupe === g
                          ? 'bg-cnss-600 text-white'
                          : 'hover:bg-gray-100 text-gray-700'
                      }`}
                      onClick={() => { onSelectGroupe(g); setMobileExpanded(false); }}
                    >
                      <span className="truncate flex-1">{g}</span>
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
            Groupes Thérapeutiques
          </h3>
          <div className="mt-2">
            <input
              type="text"
              value={sidebarSearch}
              onChange={(e) => setSidebarSearch(e.target.value)}
              placeholder="Rechercher un groupe..."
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
                    !selectedGroupe
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectGroupe('')}
                >
                  <List className="w-4 h-4" />
                  Tous les groupes
                </div>
              </div>
              {filtered.map((g) => (
                <div
                  key={g}
                  className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                    selectedGroupe === g
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectGroupe(g)}
                >
                  <span className="truncate flex-1">{g}</span>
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
/* Main Page                                                           */
/* ------------------------------------------------------------------ */

export default function ProduitsPage() {
  const [data, setData] = useState<PaginatedResponse<Produit> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [forme, setForme] = useState('');
  const [statut, setStatut] = useState('');
  const [groupeTherapeutique, setGroupeTherapeutique] = useState('');
  const [page, setPage] = useState(1);
  const [formes, setFormes] = useState<string[]>([]);
  const [statuts, setStatuts] = useState<string[]>([]);
  const [groupes, setGroupes] = useState<string[]>([]);
  const [groupesLoading, setGroupesLoading] = useState(true);
  const [selectedProduit, setSelectedProduit] = useState<{ code: string; produit?: Produit } | null>(null);

  // Load filter options once
  useEffect(() => {
    getProduitsFormes().then(setFormes).catch(() => {});
    getProduitsStatuts().then(setStatuts).catch(() => {});
    getProduitsGroupesTherapeutiques()
      .then(setGroupes)
      .catch(() => {})
      .finally(() => setGroupesLoading(false));
  }, []);

  // Fetch data
  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20 };
      if (search) params.search = search;
      if (forme) params.forme = forme;
      if (statut) params.statut = statut;
      if (groupeTherapeutique) params.groupe_therapeutique = groupeTherapeutique;
      const result = await getProduits(params);
      setData(result as unknown as PaginatedResponse<Produit>);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, forme, statut, groupeTherapeutique]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Debounced search
  const [searchInput, setSearchInput] = useState('');
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || forme || statut;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setForme('');
    setStatut('');
    setPage(1);
  };

  const handleSelectGroupe = (g: string) => {
    setGroupeTherapeutique(g);
    setPage(1);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Pill className="w-6 h-6 text-cnss-600" />
          Produits Pharmaceutiques
        </h2>
        <p className="text-gray-600 mt-1">
          {data ? `${data.total.toLocaleString('fr-FR')} produits pharmaceutiques` : 'Chargement…'}
        </p>
      </div>

      {/* Two-column layout: Sidebar + Main */}
      <div className="flex flex-col md:flex-row gap-6">
        {/* Groupe Thérapeutique Sidebar */}
        <GroupeSidebar
          groupes={groupes}
          loading={groupesLoading}
          selectedGroupe={groupeTherapeutique}
          onSelectGroupe={handleSelectGroupe}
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
                  placeholder="Rechercher par code, nom ou DCI…"
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
                />
              </div>

              {/* Forme filter */}
              <select
                title="Filtrer par forme"
                value={forme}
                onChange={(e) => { setForme(e.target.value); setPage(1); }}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Toutes les formes</option>
                {formes.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>

              {/* Statut filter */}
              <select
                title="Filtrer par statut"
                value={statut}
                onChange={(e) => { setStatut(e.target.value); setPage(1); }}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Tous les statuts</option>
                {statuts.map((s) => {
                  const display = getStatutDisplay(s);
                  return (
                    <option key={s} value={s}>{display?.label || s}</option>
                  );
                })}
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

            {/* Active groupe indicator */}
            {groupeTherapeutique && (
              <div className="mt-3 flex items-center gap-2">
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-cnss-50 text-cnss-700">
                  <FolderTree className="w-3 h-3" />
                  {groupeTherapeutique}
                  <button
                    type="button"
                    title="Retirer le filtre groupe thérapeutique"
                    onClick={() => setGroupeTherapeutique('')}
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
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Nom Commercial</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">DCI</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Forme</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Dosage</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Statut</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {data.items.map((produit) => {
                      const s = getStatutDisplay(produit.statut);
                      return (
                        <tr
                          key={produit.code}
                          onClick={() => setSelectedProduit({ code: produit.code, produit })}
                          className="hover:bg-gray-50 cursor-pointer transition-colors"
                        >
                          <td className="px-4 py-3 text-sm font-mono text-cnss-600 font-medium whitespace-nowrap">
                            {produit.code}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 max-w-[200px]">
                            <div className="line-clamp-2">{produit.nom_commercial || '—'}</div>
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500 hidden md:table-cell max-w-[150px] truncate">
                            {produit.dci || '—'}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500 hidden lg:table-cell">
                            {produit.forme || '—'}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500 hidden lg:table-cell">
                            {produit.dosage || '—'}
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
                <Pill className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                <p className="text-lg font-medium">Aucun produit trouvé</p>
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
      {selectedProduit && (
        <ProduitDetailModal
          code={selectedProduit.code}
          produit={selectedProduit.produit}
          onClose={() => setSelectedProduit(null)}
        />
      )}
    </div>
  );
}
