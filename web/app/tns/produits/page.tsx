'use client';

import { useState, useEffect, useCallback, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  Pill,
  X,
  Clock,
} from 'lucide-react';
import {
  getTnsProduits,
  getTnsProduitsClasses,
  getTnsProduitsFormes,
  getTnsProduit,
  getTnsProduitHistoriquePrix,
} from '@/lib/tns-api';
import { formatAmount, statutColors, getStatutDisplay } from '../../utils';
import type { TnsProduit, PaginatedResponse } from '../../tns-types';

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

interface PrixHistorique {
  id: number;
  produit_id: number;
  prix_public: number | null;
  base_remboursement: number | null;
  taux_remboursement: number | null;
  date_debut: string | null;
  date_fin: string | null;
  motif_changement: string | null;
}

/* ------------------------------------------------------------------ */
/* Type Produit badge helper                                           */
/* ------------------------------------------------------------------ */

function TypeProduitBadge({ type }: { type: string | null }) {
  if (!type) return null;
  const upper = type.toUpperCase();
  let colorClasses = 'bg-gray-100 text-gray-800';
  if (upper === 'GENERIQUE') colorClasses = 'bg-green-100 text-green-800';
  else if (upper === 'SPECIALITE') colorClasses = 'bg-blue-100 text-blue-800';
  return (
    <span className={`inline-block px-2 py-0.5 text-xs rounded-full font-medium ${colorClasses}`}>
      {type}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Statut Remboursement badge helper                                   */
/* ------------------------------------------------------------------ */

function StatutBadge({ statut }: { statut: string | null }) {
  const display = getStatutDisplay(statut);
  if (!display) return <span className="text-gray-400">--</span>;
  return (
    <span className={`inline-block px-2 py-0.5 text-xs rounded-full font-medium ${display.bg}`}>
      {display.label}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Price History Modal                                                  */
/* ------------------------------------------------------------------ */

function PrixHistoriqueModal({
  produitId,
  produitName,
  onClose,
}: {
  produitId: number;
  produitName: string;
  onClose: () => void;
}) {
  const [historique, setHistorique] = useState<PrixHistorique[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    setLoading(true);
    setError(false);
    getTnsProduitHistoriquePrix(produitId)
      .then((data) => setHistorique(data as unknown as PrixHistorique[]))
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, [produitId]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const formatDate = (d: string | null) => {
    if (!d) return null;
    try {
      return new Date(d).toLocaleDateString('fr-FR');
    } catch {
      return d;
    }
  };

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b bg-green-50">
          <div className="flex items-center gap-3 min-w-0">
            <Clock className="w-5 h-5 text-green-600 shrink-0" />
            <div className="min-w-0">
              <h3 className="font-bold text-gray-900 truncate">Historique des prix</h3>
              <p className="text-xs text-gray-500 truncate">{produitName}</p>
            </div>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-green-100 text-gray-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-8 h-8 animate-spin text-green-600" />
            </div>
          ) : error ? (
            <p className="text-center text-red-500 py-8">
              Erreur lors du chargement de l&apos;historique des prix.
            </p>
          ) : historique.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <Clock className="w-10 h-10 mx-auto mb-3 text-gray-300" />
              <p className="font-medium">Aucun historique de prix disponible</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Date d&eacute;but
                    </th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                      Date fin
                    </th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                      Prix public
                    </th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                      Base remb.
                    </th>
                    <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                      Taux
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {historique.map((h) => {
                    const isCurrent = !h.date_fin;
                    return (
                      <tr
                        key={h.id}
                        className={isCurrent ? 'bg-green-50' : 'hover:bg-gray-50'}
                      >
                        <td className="px-4 py-3 text-sm text-gray-700">
                          {formatDate(h.date_debut) || '--'}
                        </td>
                        <td className="px-4 py-3 text-sm">
                          {isCurrent ? (
                            <span className="inline-block px-2 py-0.5 text-xs rounded-full font-medium bg-green-100 text-green-800">
                              En cours
                            </span>
                          ) : (
                            <span className="text-gray-700">{formatDate(h.date_fin)}</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-sm text-right font-medium text-amber-700 whitespace-nowrap">
                          {formatAmount(h.prix_public)}
                        </td>
                        <td className="px-4 py-3 text-sm text-right text-green-700 font-medium whitespace-nowrap">
                          {formatAmount(h.base_remboursement)}
                        </td>
                        <td className="px-4 py-3 text-sm text-right text-gray-600">
                          {h.taux_remboursement != null ? `${h.taux_remboursement}%` : '--'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t bg-gray-50 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200 rounded-lg transition-colors"
          >
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Product Detail Modal                                                */
/* ------------------------------------------------------------------ */

function TnsProduitDetailModal({
  produitId,
  initialProduit,
  onClose,
  onOpenHistorique,
}: {
  produitId: number;
  initialProduit?: TnsProduit;
  onClose: () => void;
  onOpenHistorique: (id: number, name: string) => void;
}) {
  const [produit, setProduit] = useState<TnsProduit | null>(initialProduit || null);
  const [loading, setLoading] = useState(!initialProduit);

  useEffect(() => {
    if (initialProduit) return;
    setLoading(true);
    getTnsProduit(produitId)
      .then((data) => setProduit(data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [produitId, initialProduit]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b bg-green-50">
          <div className="flex items-center gap-3 min-w-0">
            <Pill className="w-5 h-5 text-green-600 shrink-0" />
            <div className="min-w-0">
              <h3 className="font-bold text-gray-900 truncate">
                {produit
                  ? produit.nom_medicament || produit.code_produit
                  : 'Chargement\u2026'}
              </h3>
              {produit?.dci && (
                <p className="text-xs text-gray-500 truncate">{produit.dci}</p>
              )}
            </div>
          </div>
          <div className="flex items-center gap-1">
            {produit && (
              <button
                type="button"
                title="Historique des prix"
                onClick={() =>
                  onOpenHistorique(
                    produit.id,
                    produit.nom_medicament || produit.code_produit || `Produit #${produit.id}`,
                  )
                }
                className="p-2 rounded-lg hover:bg-green-100 text-gray-500"
              >
                <Clock className="w-5 h-5" />
              </button>
            )}
            <button
              type="button"
              title="Fermer"
              onClick={onClose}
              className="p-2 rounded-lg hover:bg-green-100 text-gray-500"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-8 h-8 animate-spin text-green-600" />
            </div>
          ) : produit ? (
            <div className="space-y-4">
              {/* Type produit badge */}
              {produit.type_produit && (
                <div className="flex items-center gap-2">
                  <TypeProduitBadge type={produit.type_produit} />
                  {produit.statut_remboursement && (
                    <StatutBadge statut={produit.statut_remboursement} />
                  )}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {produit.code_produit && (
                  <div>
                    <span className="text-sm text-gray-500">Code</span>
                    <p className="font-mono text-amber-600 font-medium">
                      {produit.code_produit}
                    </p>
                  </div>
                )}
                {produit.nom_medicament && (
                  <div>
                    <span className="text-sm text-gray-500">Nom commercial</span>
                    <p className="text-gray-900 font-medium">{produit.nom_medicament}</p>
                  </div>
                )}
                {produit.dci && (
                  <div>
                    <span className="text-sm text-gray-500">DCI</span>
                    <p className="text-gray-900">{produit.dci}</p>
                  </div>
                )}
                {produit.forme && (
                  <div>
                    <span className="text-sm text-gray-500">Forme</span>
                    <p className="text-gray-900">{produit.forme}</p>
                  </div>
                )}
                {produit.dosage && (
                  <div>
                    <span className="text-sm text-gray-500">Dosage</span>
                    <p className="text-gray-900">{produit.dosage}</p>
                  </div>
                )}
                {produit.classe_pharmacotherapeutique && (
                  <div className="sm:col-span-2">
                    <span className="text-sm text-gray-500">
                      Classe pharmacoth&eacute;rapeutique
                    </span>
                    <p className="text-gray-900">
                      {produit.classe_pharmacotherapeutique}
                    </p>
                  </div>
                )}
                {produit.type_produit && (
                  <div>
                    <span className="text-sm text-gray-500">Type</span>
                    <p className="text-gray-900">{produit.type_produit}</p>
                  </div>
                )}
                {produit.emballage && (
                  <div>
                    <span className="text-sm text-gray-500">Emballage</span>
                    <p className="text-gray-900">{produit.emballage}</p>
                  </div>
                )}
                {produit.quantite && (
                  <div>
                    <span className="text-sm text-gray-500">Quantit&eacute;</span>
                    <p className="text-gray-900">
                      {produit.quantite} {produit.unite || ''}
                    </p>
                  </div>
                )}
              </div>

              {/* Prix section */}
              <div className="border-t pt-4 mt-4">
                <h4 className="text-sm font-medium text-gray-500 mb-3">Tarification</h4>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-amber-50 rounded-lg p-3 text-center">
                    <p className="text-xs text-amber-600 mb-1">Prix public</p>
                    <p className="text-lg font-bold text-amber-700">
                      {formatAmount(produit.prix_public)}
                    </p>
                  </div>
                  <div className="bg-green-50 rounded-lg p-3 text-center">
                    <p className="text-xs text-green-600 mb-1">Base remboursement</p>
                    <p className="text-lg font-bold text-green-700">
                      {formatAmount(produit.base_remboursement)}
                    </p>
                  </div>
                  <div className="bg-blue-50 rounded-lg p-3 text-center">
                    <p className="text-xs text-blue-600 mb-1">Taux remboursement</p>
                    <p className="text-lg font-bold text-blue-700">
                      {produit.taux_remboursement
                        ? `${produit.taux_remboursement}%`
                        : '\u2014'}
                    </p>
                  </div>
                </div>
              </div>

              {produit.statut_remboursement && (
                <div>
                  <span className="text-sm text-gray-500">Statut</span>
                  <span className="ml-2">
                    <StatutBadge statut={produit.statut_remboursement} />
                  </span>
                </div>
              )}
            </div>
          ) : (
            <p className="text-center text-gray-500">Produit non trouv&eacute;</p>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3 border-t bg-gray-50 flex items-center justify-between">
          {produit ? (
            <button
              type="button"
              onClick={() =>
                onOpenHistorique(
                  produit.id,
                  produit.nom_medicament || produit.code_produit || `Produit #${produit.id}`,
                )
              }
              className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-green-700 hover:bg-green-100 rounded-lg transition-colors"
            >
              <Clock className="w-4 h-4" />
              Voir l&apos;historique des prix
            </button>
          ) : (
            <div />
          )}
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-200 rounded-lg transition-colors"
          >
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Main Page Content                                                   */
/* ------------------------------------------------------------------ */

function TnsProduitsPageContent() {
  const searchParams = useSearchParams();
  const initialSearch = searchParams.get('search') || '';

  const [data, setData] = useState<PaginatedResponse<TnsProduit> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(initialSearch);
  const [classe, setClasse] = useState('');
  const [forme, setForme] = useState('');
  const [typeProduit, setTypeProduit] = useState('');
  const [page, setPage] = useState(1);
  const [classes, setClasses] = useState<string[]>([]);
  const [formes, setFormes] = useState<string[]>([]);
  const [selectedProduit, setSelectedProduit] = useState<{
    id: number;
    produit?: TnsProduit;
  } | null>(null);
  const [historiqueTarget, setHistoriqueTarget] = useState<{
    id: number;
    name: string;
  } | null>(null);

  useEffect(() => {
    getTnsProduitsClasses().then(setClasses).catch(() => {});
    getTnsProduitsFormes().then(setFormes).catch(() => {});
  }, []);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20 };
      if (search) params.search = search;
      if (classe) params.classe = classe;
      if (forme) params.forme = forme;
      if (typeProduit) params.type_produit = typeProduit;
      const result = await getTnsProduits(params);
      setData(result);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, classe, forme, typeProduit]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const [searchInput, setSearchInput] = useState(initialSearch);
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || classe || forme || typeProduit;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setClasse('');
    setForme('');
    setTypeProduit('');
    setPage(1);
  };

  const handleOpenHistorique = (id: number, name: string) => {
    setHistoriqueTarget({ id, name });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Pill className="w-6 h-6 text-green-600" />
          Produits de Sant&eacute; TNS
        </h2>
        <p className="text-gray-600 mt-1">
          {data
            ? `${data.total.toLocaleString('fr-FR')} produits de sant\u00e9`
            : 'Chargement\u2026'}
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 mb-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="search"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Rechercher par nom, DCI, code..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-green-500"
            />
          </div>

          <select
            title="Filtrer par classe"
            value={classe}
            onChange={(e) => {
              setClasse(e.target.value);
              setPage(1);
            }}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500 bg-white max-w-[200px]"
          >
            <option value="">Toutes les classes</option>
            {classes.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>

          <select
            title="Filtrer par forme"
            value={forme}
            onChange={(e) => {
              setForme(e.target.value);
              setPage(1);
            }}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500 bg-white max-w-[200px]"
          >
            <option value="">Toutes les formes</option>
            {formes.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>

          <select
            title="Filtrer par type de produit"
            value={typeProduit}
            onChange={(e) => {
              setTypeProduit(e.target.value);
              setPage(1);
            }}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-green-500 bg-white max-w-[200px]"
          >
            <option value="">Tous les types</option>
            <option value="GENERIQUE">GENERIQUE</option>
            <option value="SPECIALITE">SPECIALITE</option>
          </select>

          {hasFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-800 border border-gray-300 rounded-lg hover:bg-gray-50"
            >
              <RotateCcw className="w-4 h-4" />
              R&eacute;initialiser
            </button>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-green-600" />
          </div>
        ) : data && data.items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                    Nom / DCI
                  </th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">
                    Forme / Dosage
                  </th>
                  <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase hidden sm:table-cell">
                    Statut
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                    Prix public
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">
                    Base remb.
                  </th>
                  <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">
                    Taux
                  </th>
                  <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase w-10">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {data.items.map((p) => (
                  <tr
                    key={p.id}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                  >
                    <td
                      className="px-4 py-3"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-gray-900">
                          {p.nom_medicament || '\u2014'}
                        </span>
                        <TypeProduitBadge type={p.type_produit} />
                      </div>
                      {p.dci && <div className="text-xs text-gray-500">{p.dci}</div>}
                    </td>
                    <td
                      className="px-4 py-3 text-sm text-gray-500 hidden md:table-cell"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      <div>{p.forme || '\u2014'}</div>
                      {p.dosage && <div className="text-xs">{p.dosage}</div>}
                    </td>
                    <td
                      className="px-4 py-3 text-center hidden sm:table-cell"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      <StatutBadge statut={p.statut_remboursement} />
                    </td>
                    <td
                      className="px-4 py-3 text-sm text-right font-medium text-amber-700 whitespace-nowrap"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      {formatAmount(p.prix_public)}
                    </td>
                    <td
                      className="px-4 py-3 text-sm text-right text-green-700 font-medium hidden lg:table-cell whitespace-nowrap"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      {formatAmount(p.base_remboursement)}
                    </td>
                    <td
                      className="px-4 py-3 text-sm text-right text-gray-600 hidden lg:table-cell"
                      onClick={() => setSelectedProduit({ id: p.id, produit: p })}
                    >
                      {p.taux_remboursement ? `${p.taux_remboursement}%` : '\u2014'}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <button
                        type="button"
                        title="Historique des prix"
                        onClick={(e) => {
                          e.stopPropagation();
                          handleOpenHistorique(
                            p.id,
                            p.nom_medicament || p.code_produit || `Produit #${p.id}`,
                          );
                        }}
                        className="p-1.5 rounded-lg hover:bg-green-100 text-gray-400 hover:text-green-600 transition-colors"
                      >
                        <Clock className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-16 text-gray-500">
            <Pill className="w-12 h-12 mx-auto mb-4 text-gray-300" />
            <p className="text-lg font-medium">Aucun produit trouv&eacute;</p>
            <p className="text-sm mt-1">Essayez de modifier vos filtres</p>
          </div>
        )}
      </div>

      {/* Pagination */}
      {data && data.total_pages > 1 && (
        <div className="mt-4 flex items-center justify-between">
          <p className="text-sm text-gray-700">
            Page {data.page} sur {data.total_pages} (
            {data.total.toLocaleString('fr-FR')} r&eacute;sultats)
          </p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <ChevronLeft className="w-4 h-4" />
              Pr&eacute;c&eacute;dent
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

      {/* Detail Modal */}
      {selectedProduit && (
        <TnsProduitDetailModal
          produitId={selectedProduit.id}
          initialProduit={selectedProduit.produit}
          onClose={() => setSelectedProduit(null)}
          onOpenHistorique={handleOpenHistorique}
        />
      )}

      {/* Price History Modal */}
      {historiqueTarget && (
        <PrixHistoriqueModal
          produitId={historiqueTarget.id}
          produitName={historiqueTarget.name}
          onClose={() => setHistoriqueTarget(null)}
        />
      )}
    </div>
  );
}

export default function TnsProduitsPage() {
  return (
    <Suspense
      fallback={
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-green-600" />
          </div>
        </div>
      }
    >
      <TnsProduitsPageContent />
    </Suspense>
  );
}
