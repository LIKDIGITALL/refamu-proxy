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
  Info,
  Clock,
  Code2,
  Layers,
} from 'lucide-react';
import {
  getTnsActes,
  getTnsGroupesTree,
  getTnsActesTypesPrestataires,
  getTnsActe,
  getTnsCategoriesTree,
  getTnsActeHistoriquePrix,
  getTnsGroupesSourceTypes,
} from '@/lib/tns-api';
import { formatAmount, tarifColors, getStatutDisplay } from '../../utils';
import type { TnsActe, TnsGroupe, TnsCategory, PaginatedResponse } from '../../tns-types';

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

type ViewMode = 'code' | 'groupes';

interface HistoriquePrixEntry {
  date_debut: string | null;
  date_fin: string | null;
  base_remboursement: number | null;
  taux_prise_en_charge: number | null;
  motif_changement: string | null;
}

/* ------------------------------------------------------------------ */
/* Section Header Row                                                   */
/* ------------------------------------------------------------------ */

function getSectionHeaderStyle(libelle: string | null): string | null {
  if (!libelle) return null;
  const trimmed = libelle.trim();
  if (trimmed.startsWith('TITRE')) return 'bg-amber-700 text-white font-bold text-base';
  if (trimmed.startsWith('CHAPITRE')) return 'bg-amber-500 text-white font-semibold';
  if (trimmed.length > 3 && trimmed === trimmed.toUpperCase() && /[A-Z]/.test(trimmed))
    return 'bg-indigo-600 text-white font-semibold text-sm';
  return 'bg-gray-200 text-gray-800 font-medium text-sm';
}

/* ------------------------------------------------------------------ */
/* Price History Modal                                                  */
/* ------------------------------------------------------------------ */

function PriceHistoryModal({
  acteId,
  acteCode,
  onClose,
}: {
  acteId: number;
  acteCode: string;
  onClose: () => void;
}) {
  const [data, setData] = useState<Record<string, HistoriquePrixEntry[]> | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    getTnsActeHistoriquePrix(acteId)
      .then((result) => setData(result as Record<string, HistoriquePrixEntry[]>))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [acteId]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const sections = data ? Object.entries(data) : [];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b bg-amber-50">
          <div className="flex items-center gap-3 min-w-0">
            <Clock className="w-5 h-5 text-amber-600 shrink-0" />
            <div className="min-w-0">
              <h3 className="font-bold text-gray-900 truncate">
                Historique des prix
              </h3>
              <p className="text-xs text-gray-500 truncate">Acte {acteCode}</p>
            </div>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-amber-100 text-gray-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-8 h-8 animate-spin text-amber-600" />
            </div>
          ) : sections.length > 0 ? (
            <div className="space-y-6">
              {sections.map(([typePrestataire, entries]) => (
                <div key={typePrestataire}>
                  <h4 className="text-sm font-semibold text-gray-700 mb-2 flex items-center gap-2">
                    <span className="inline-block px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
                      {typePrestataire}
                    </span>
                    <span className="text-xs text-gray-400">
                      {entries.length} enregistrement{entries.length > 1 ? 's' : ''}
                    </span>
                  </h4>
                  <div className="border border-gray-200 rounded-lg overflow-hidden">
                    <table className="w-full text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-3 py-2 text-left font-medium text-gray-600">
                            Date debut
                          </th>
                          <th className="px-3 py-2 text-left font-medium text-gray-600">
                            Date fin
                          </th>
                          <th className="px-3 py-2 text-right font-medium text-gray-600">
                            Base remb.
                          </th>
                          <th className="px-3 py-2 text-right font-medium text-gray-600">
                            Taux
                          </th>
                          <th className="px-3 py-2 text-left font-medium text-gray-600 hidden md:table-cell">
                            Motif
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {entries.map((entry, i) => (
                          <tr
                            key={i}
                            className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'}
                          >
                            <td className="px-3 py-2 text-gray-900">
                              {entry.date_debut || '-'}
                            </td>
                            <td className="px-3 py-2 text-gray-600">
                              {entry.date_fin || 'En cours'}
                            </td>
                            <td className="px-3 py-2 text-right font-medium text-amber-700">
                              {formatAmount(entry.base_remboursement)}
                            </td>
                            <td className="px-3 py-2 text-right text-gray-600">
                              {entry.taux_prise_en_charge
                                ? `${entry.taux_prise_en_charge}%`
                                : '-'}
                            </td>
                            <td className="px-3 py-2 text-gray-500 text-xs hidden md:table-cell">
                              {entry.motif_changement || '-'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8 text-gray-500">
              <Clock className="w-10 h-10 mx-auto mb-3 text-gray-300" />
              <p className="font-medium">Aucun historique disponible</p>
              <p className="text-sm mt-1">Cet acte n&apos;a pas d&apos;historique de prix enregistre.</p>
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
/* Groupe Sidebar (improved with source_type grouping)                 */
/* ------------------------------------------------------------------ */

function GroupeSidebar({
  selectedGroupe,
  onSelectGroupe,
}: {
  selectedGroupe: number | null;
  onSelectGroupe: (id: number | null) => void;
}) {
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [mobileExpanded, setMobileExpanded] = useState(false);
  const [expandedGroups, setExpandedGroups] = useState<Set<number>>(new Set());
  const [expandedSourceTypes, setExpandedSourceTypes] = useState<Set<string>>(new Set());

  // Data grouped by source_type
  const [sourceTypes, setSourceTypes] = useState<string[]>([]);
  const [groupesBySourceType, setGroupesBySourceType] = useState<Record<string, TnsGroupe[]>>({});
  const [loadingSourceTypes, setLoadingSourceTypes] = useState(true);
  const [loadingTrees, setLoadingTrees] = useState<Set<string>>(new Set());

  // Load source types, then trees per type (excluding HOSPITALISATION)
  useEffect(() => {
    setLoadingSourceTypes(true);
    getTnsGroupesSourceTypes()
      .then(async (types) => {
        const filtered = types.filter(
          (t) => t.toUpperCase() !== 'HOSPITALISATION'
        );
        setSourceTypes(filtered);
        // Expand all source types by default
        setExpandedSourceTypes(new Set(filtered));

        // Load trees for all source types in parallel
        setLoadingTrees(new Set(filtered));
        const results = await Promise.allSettled(
          filtered.map((st) =>
            getTnsGroupesTree({ source_type: st }).then((tree) => ({
              source_type: st,
              tree,
            }))
          )
        );

        const byType: Record<string, TnsGroupe[]> = {};
        for (const result of results) {
          if (result.status === 'fulfilled') {
            byType[result.value.source_type] = result.value.tree;
          }
        }
        setGroupesBySourceType(byType);
        setLoadingTrees(new Set());
      })
      .catch(() => {})
      .finally(() => setLoadingSourceTypes(false));
  }, []);

  const toggleExpand = (id: number) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleSourceType = (st: string) => {
    setExpandedSourceTypes((prev) => {
      const next = new Set(prev);
      if (next.has(st)) next.delete(st);
      else next.add(st);
      return next;
    });
  };

  const filterGroupes = (items: TnsGroupe[], term: string): TnsGroupe[] => {
    if (!term.trim()) return items;
    const lower = term.toLowerCase();
    return items.filter(
      (g) =>
        g.nom.toLowerCase().includes(lower) ||
        (g.children && filterGroupes(g.children, term).length > 0)
    );
  };

  const isLoading = loadingSourceTypes || loadingTrees.size > 0;

  // Find the name of the selected groupe across all source types
  const selectedGroupeName = (() => {
    const find = (items: TnsGroupe[]): string | null => {
      for (const g of items) {
        if (g.id === selectedGroupe) return g.nom;
        if (g.children) {
          const r = find(g.children);
          if (r) return r;
        }
      }
      return null;
    };
    if (!selectedGroupe) return null;
    for (const tree of Object.values(groupesBySourceType)) {
      const name = find(tree);
      if (name) return name;
    }
    return null;
  })();

  const sourceTypeLabels: Record<string, string> = {
    LABO: 'Laboratoire',
    NON_IONISANT: 'Non Ionisant',
    IONISANT: 'Ionisant',
    CONSULTATION: 'Consultation',
    SOINS_INFIRMIERS: 'Soins Infirmiers',
    KINESITHERAPIE: 'Kinesitherapie',
    OPTIQUE: 'Optique',
    DENTAIRE: 'Dentaire',
    HOSPITALISATION: 'Hospitalisation',
    OXYGENO_REA: 'Oxygeno / Rea',
  };

  const renderGroupe = (g: TnsGroupe, depth: number) => {
    const hasChildren = g.children && g.children.length > 0;
    const isExpanded = expandedGroups.has(g.id);
    const isSelected = selectedGroupe === g.id;

    return (
      <div key={g.id}>
        <div
          className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
            isSelected
              ? 'bg-amber-600 text-white'
              : 'hover:bg-gray-100 text-gray-700'
          }`}
          style={{ paddingLeft: `${8 + depth * 12}px` }}
          onClick={() => {
            onSelectGroupe(isSelected ? null : g.id);
            if (hasChildren) toggleExpand(g.id);
          }}
        >
          {hasChildren && (
            <ChevronDown
              className={`w-3 h-3 shrink-0 transition-transform ${
                isExpanded ? 'rotate-0' : '-rotate-90'
              }`}
            />
          )}
          <span className="truncate flex-1">{g.nom}</span>
          {g.actes_count !== undefined && g.actes_count > 0 && (
            <span
              className={`text-xs px-1.5 rounded-full ${
                isSelected
                  ? 'bg-amber-500 text-white'
                  : 'bg-gray-100 text-gray-500'
              }`}
            >
              {g.actes_count}
            </span>
          )}
        </div>
        {hasChildren && isExpanded && (
          <div>
            {g.children!.map((child) => renderGroupe(child, depth + 1))}
          </div>
        )}
      </div>
    );
  };

  const renderSourceTypeSection = (st: string) => {
    const tree = groupesBySourceType[st] || [];
    const filtered = filterGroupes(tree, sidebarSearch);
    const isExpanded = expandedSourceTypes.has(st);
    const label = sourceTypeLabels[st] || st;

    return (
      <div key={st} className="mb-1">
        <button
          type="button"
          onClick={() => toggleSourceType(st)}
          className="w-full flex items-center gap-2 px-2 py-2 text-xs font-bold uppercase tracking-wider text-amber-700 bg-amber-50 hover:bg-amber-100 rounded transition-colors"
        >
          <ChevronDown
            className={`w-3 h-3 shrink-0 transition-transform ${
              isExpanded ? 'rotate-0' : '-rotate-90'
            }`}
          />
          <span className="flex-1 text-left">{label}</span>
          {tree.length > 0 && (
            <span className="text-xs font-normal text-amber-500">
              {tree.length}
            </span>
          )}
        </button>
        {isExpanded && (
          <div className="mt-0.5">
            {filtered.length > 0 ? (
              filtered.map((g) => renderGroupe(g, 0))
            ) : (
              <p className="text-xs text-gray-400 px-3 py-1">Aucun groupe</p>
            )}
          </div>
        )}
      </div>
    );
  };

  const sidebarContent = (
    <>
      <div
        className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm font-semibold transition-colors mb-2 border-b pb-2 ${
          !selectedGroupe
            ? 'bg-amber-600 text-white'
            : 'hover:bg-gray-100 text-gray-700'
        }`}
        onClick={() => {
          onSelectGroupe(null);
          setMobileExpanded(false);
        }}
      >
        <List className="w-4 h-4" />
        Tous les actes
      </div>
      {sourceTypes.map((st) => renderSourceTypeSection(st))}
    </>
  );

  return (
    <div className="w-full md:w-72 shrink-0">
      {/* Mobile collapsible */}
      <div className="md:hidden bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <button
          type="button"
          onClick={() => setMobileExpanded(!mobileExpanded)}
          className="w-full p-4 flex items-center justify-between bg-gray-50"
        >
          <div className="flex items-center gap-2">
            <FolderTree className="w-4 h-4 text-amber-600" />
            <span className="font-bold text-gray-800">Groupes</span>
            {selectedGroupeName && (
              <span className="ml-2 px-2 py-0.5 bg-amber-50 text-amber-700 text-xs rounded-full truncate max-w-[150px]">
                {selectedGroupeName}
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
                className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 focus:border-transparent focus:outline-none"
              />
            </div>
            <div className="p-2 max-h-[50vh] overflow-y-auto">
              {isLoading ? (
                <div className="flex items-center justify-center py-4">
                  <Loader2 className="w-5 h-5 animate-spin text-amber-600" />
                </div>
              ) : (
                sidebarContent
              )}
            </div>
          </div>
        )}
      </div>

      {/* Desktop sidebar */}
      <div className="hidden md:block bg-white rounded-xl shadow-sm border border-gray-200 h-fit max-h-[80vh] overflow-y-auto">
        <div className="p-4 border-b bg-gray-50 rounded-t-xl">
          <h3 className="font-bold text-gray-800 flex items-center gap-2">
            <FolderTree className="w-4 h-4 text-amber-600" />
            Groupes
          </h3>
          <div className="mt-2">
            <input
              type="text"
              value={sidebarSearch}
              onChange={(e) => setSidebarSearch(e.target.value)}
              placeholder="Rechercher un groupe..."
              className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-amber-500 focus:border-transparent focus:outline-none"
            />
          </div>
        </div>
        <div className="p-2">
          {isLoading ? (
            <div className="flex items-center justify-center py-4">
              <Loader2 className="w-5 h-5 animate-spin text-amber-600" />
            </div>
          ) : (
            sidebarContent
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Acte Detail Modal                                                    */
/* ------------------------------------------------------------------ */

function TnsActeDetailModal({
  acteId,
  initialActe,
  onClose,
}: {
  acteId: number;
  initialActe?: TnsActe;
  onClose: () => void;
}) {
  const [acte, setActe] = useState<TnsActe | null>(initialActe || null);
  const [loading, setLoading] = useState(!initialActe);

  useEffect(() => {
    if (initialActe) return;
    setLoading(true);
    getTnsActe(acteId)
      .then((data) => setActe(data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [acteId, initialActe]);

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
        <div className="flex items-center justify-between px-6 py-4 border-b bg-amber-50">
          <div className="flex items-center gap-3 min-w-0">
            <Stethoscope className="w-5 h-5 text-amber-600 shrink-0" />
            <div className="min-w-0">
              <h3 className="font-bold text-gray-900 truncate">
                {acte ? acte.code : 'Chargement...'}
              </h3>
              {acte?.category_nom && (
                <p className="text-xs text-gray-500 truncate">
                  {acte.category_nom}
                </p>
              )}
            </div>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-amber-100 text-gray-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-8 h-8 animate-spin text-amber-600" />
            </div>
          ) : acte ? (
            <div className="space-y-6">
              {/* Libelle */}
              <div>
                <h4 className="text-sm font-medium text-gray-500 mb-1">
                  Libelle
                </h4>
                <p className="text-gray-900">{acte.libelle || '-'}</p>
              </div>

              {/* Description */}
              {acte.description && (
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-1">
                    Description
                  </h4>
                  <p className="text-gray-700 text-sm">{acte.description}</p>
                </div>
              )}

              {/* Conditions */}
              {acte.conditions && (
                <div className="flex items-start gap-2 bg-blue-50 rounded-lg p-3">
                  <Info className="w-4 h-4 text-blue-600 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="text-sm font-medium text-blue-800">
                      Conditions
                    </h4>
                    <p className="text-sm text-blue-700">{acte.conditions}</p>
                  </div>
                </div>
              )}

              {/* Tarifs par prestataire */}
              {acte.tarifs_prestataire && acte.tarifs_prestataire.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-2">
                    Tarifs par niveau de prestataire
                  </h4>
                  <div className="border border-gray-200 rounded-lg overflow-hidden">
                    <table className="w-full text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-4 py-2 text-left font-medium text-gray-600">
                            Prestataire
                          </th>
                          <th className="px-4 py-2 text-right font-medium text-gray-600">
                            Base remb.
                          </th>
                          <th className="px-4 py-2 text-right font-medium text-gray-600">
                            Taux
                          </th>
                          <th className="px-4 py-2 text-center font-medium text-gray-600">
                            Statut
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {acte.tarifs_prestataire.map((t, i) => {
                          const statutDisplay = getStatutDisplay(
                            t.statut_remboursement
                          );
                          return (
                            <tr
                              key={t.id}
                              className={
                                i % 2 === 0 ? 'bg-white' : 'bg-gray-50/50'
                              }
                            >
                              <td className="px-4 py-2 text-gray-900">
                                {t.type_prestataire}
                              </td>
                              <td className="px-4 py-2 text-right font-medium text-amber-700">
                                {formatAmount(t.base_remboursement)}
                              </td>
                              <td className="px-4 py-2 text-right text-gray-600">
                                {t.taux_prise_en_charge
                                  ? `${t.taux_prise_en_charge}%`
                                  : '-'}
                              </td>
                              <td className="px-4 py-2 text-center">
                                {statutDisplay ? (
                                  <span
                                    className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium ${statutDisplay.bg}`}
                                  >
                                    {statutDisplay.label}
                                  </span>
                                ) : (
                                  '-'
                                )}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Groupes */}
              {acte.groupes && acte.groupes.length > 0 && (
                <div>
                  <h4 className="text-sm font-medium text-gray-500 mb-1">
                    Groupes
                  </h4>
                  <div className="flex flex-wrap gap-1">
                    {acte.groupes.map((g) => (
                      <span
                        key={g.id}
                        className="inline-block px-2 py-0.5 bg-amber-50 text-amber-700 text-xs rounded-full"
                      >
                        {g.nom}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Info */}
              <div className="grid grid-cols-2 gap-4 text-sm">
                {acte.unite && (
                  <div>
                    <span className="text-gray-500">Unite :</span>
                    <span className="ml-1 text-gray-900">{acte.unite}</span>
                  </div>
                )}
                {acte.source_file && (
                  <div>
                    <span className="text-gray-500">Source :</span>
                    <span className="ml-1 text-gray-900">
                      {acte.source_file}
                    </span>
                  </div>
                )}
              </div>
            </div>
          ) : (
            <p className="text-center text-gray-500">Acte non trouve</p>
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
/* Category Tree Flattener (for select dropdown)                       */
/* ------------------------------------------------------------------ */

function flattenCategories(
  cats: TnsCategory[],
  depth = 0
): { id: number; label: string; depth: number }[] {
  const result: { id: number; label: string; depth: number }[] = [];
  for (const cat of cats) {
    result.push({ id: cat.id, label: cat.nom, depth });
    if (cat.children && cat.children.length > 0) {
      result.push(...flattenCategories(cat.children, depth + 1));
    }
  }
  return result;
}

/* ------------------------------------------------------------------ */
/* Main Page Content                                                   */
/* ------------------------------------------------------------------ */

function TnsActesPageContent() {
  const searchParams = useSearchParams();
  const initialSearch = searchParams.get('search') || '';

  const [data, setData] = useState<PaginatedResponse<TnsActe> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(initialSearch);
  const [selectedGroupe, setSelectedGroupe] = useState<number | null>(null);
  const [typePrestataire, setTypePrestataire] = useState('');
  const [categoryId, setCategoryId] = useState<number | null>(null);
  const [page, setPage] = useState(1);
  const [typesPrestataires, setTypesPrestataires] = useState<string[]>([]);
  const [categories, setCategories] = useState<TnsCategory[]>([]);
  const [selectedActe, setSelectedActe] = useState<{
    id: number;
    acte?: TnsActe;
  } | null>(null);
  const [priceHistoryActe, setPriceHistoryActe] = useState<{
    id: number;
    code: string;
  } | null>(null);

  // View mode: code (flat list) or groupes (with sidebar)
  const [viewMode, setViewMode] = useState<ViewMode>('code');

  // Load filter options once
  useEffect(() => {
    getTnsActesTypesPrestataires()
      .then(setTypesPrestataires)
      .catch(() => {});
    getTnsCategoriesTree()
      .then(setCategories)
      .catch(() => {});
  }, []);

  // Fetch data
  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = {
        page,
        page_size: 20,
      };
      if (search) params.search = search;
      if (selectedGroupe) params.groupe_id = selectedGroupe;
      if (typePrestataire) params.type_prestataire = typePrestataire;
      if (categoryId) params.category_id = categoryId;
      if (viewMode === 'groupes' && selectedGroupe) {
        params.view_mode = 'sections';
      } else {
        params.view_mode = 'code';
      }
      const result = await getTnsActes(params);
      setData(result);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, selectedGroupe, typePrestataire, categoryId, viewMode]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Debounced search
  const [searchInput, setSearchInput] = useState(initialSearch);
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || selectedGroupe || typePrestataire || categoryId;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setSelectedGroupe(null);
    setTypePrestataire('');
    setCategoryId(null);
    setPage(1);
  };

  const handleSelectGroupe = (id: number | null) => {
    setSelectedGroupe(id);
    setPage(1);
  };

  const flatCats = flattenCategories(categories);

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Stethoscope className="w-6 h-6 text-amber-600" />
          Actes Medicaux TNS
        </h2>
        <p className="text-gray-600 mt-1">
          {data
            ? `${data.total.toLocaleString('fr-FR')} actes medicaux`
            : 'Chargement...'}
        </p>
      </div>

      {/* View Mode Toggle + Filters */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 mb-6">
        {/* View mode toggle buttons */}
        <div className="flex items-center gap-2 mb-4">
          <span className="text-xs font-medium text-gray-500 uppercase tracking-wider mr-1">
            Vue :
          </span>
          <button
            type="button"
            onClick={() => {
              setViewMode('code');
              setSelectedGroupe(null);
              setPage(1);
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              viewMode === 'code'
                ? 'bg-amber-600 text-white shadow-sm'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            <Code2 className="w-4 h-4" />
            Code
          </button>
          <button
            type="button"
            onClick={() => {
              setViewMode('groupes');
              setPage(1);
            }}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              viewMode === 'groupes'
                ? 'bg-amber-600 text-white shadow-sm'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            <Layers className="w-4 h-4" />
            Groupes
          </button>
        </div>

        {/* Filters row */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="search"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Rechercher par code ou libelle..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500"
            />
          </div>

          <select
            title="Filtrer par type de prestataire"
            value={typePrestataire}
            onChange={(e) => {
              setTypePrestataire(e.target.value);
              setPage(1);
            }}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white"
          >
            <option value="">Tous les prestataires</option>
            {typesPrestataires.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <select
            title="Filtrer par categorie"
            value={categoryId ?? ''}
            onChange={(e) => {
              const val = e.target.value;
              setCategoryId(val ? Number(val) : null);
              setPage(1);
            }}
            className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white max-w-[220px]"
          >
            <option value="">Toutes les categories</option>
            {flatCats.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {'\u00A0'.repeat(cat.depth * 3)}
                {cat.depth > 0 ? '-- ' : ''}
                {cat.label}
              </option>
            ))}
          </select>

          {hasFilters && (
            <button
              type="button"
              onClick={resetFilters}
              className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-800 border border-gray-300 rounded-lg hover:bg-gray-50"
            >
              <RotateCcw className="w-4 h-4" />
              Reinitialiser
            </button>
          )}
        </div>

        {/* Active filter badges */}
        {(selectedGroupe || categoryId) && (
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {selectedGroupe && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700">
                <FolderTree className="w-3 h-3" />
                Groupe selectionne
                <button
                  type="button"
                  title="Retirer le filtre groupe"
                  onClick={() => setSelectedGroupe(null)}
                  className="ml-1 hover:bg-amber-100 rounded-full p-0.5"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
            {categoryId && (
              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700">
                <Layers className="w-3 h-3" />
                Categorie :{' '}
                {flatCats.find((c) => c.id === categoryId)?.label || categoryId}
                <button
                  type="button"
                  title="Retirer le filtre categorie"
                  onClick={() => {
                    setCategoryId(null);
                    setPage(1);
                  }}
                  className="ml-1 hover:bg-indigo-100 rounded-full p-0.5"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            )}
          </div>
        )}
      </div>

      {/* Two-column layout */}
      <div className="flex flex-col md:flex-row gap-6">
        {/* Sidebar only in groupes mode */}
        {viewMode === 'groupes' && (
          <GroupeSidebar
            selectedGroupe={selectedGroupe}
            onSelectGroupe={handleSelectGroupe}
          />
        )}

        <div className="flex-1 min-w-0">
          {/* Table */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
            {loading ? (
              <div className="flex items-center justify-center py-16">
                <Loader2 className="w-8 h-8 animate-spin text-amber-600" />
              </div>
            ) : data && data.items.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Code
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                        Libelle
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">
                        Categorie
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">
                        Tarifs prestataires
                      </th>
                      <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase w-10">
                        <span className="sr-only">Actions</span>
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {data.items.map((acte) => {
                      // Section header rendering
                      if (acte.is_section_header) {
                        const headerStyle = getSectionHeaderStyle(acte.libelle);
                        return (
                          <tr key={acte.id}>
                            <td
                              colSpan={5}
                              className={`px-4 py-2.5 ${headerStyle}`}
                            >
                              {acte.code && (
                                <span className="mr-2 opacity-80 font-mono text-xs">
                                  {acte.code}
                                </span>
                              )}
                              {acte.libelle || '-'}
                            </td>
                          </tr>
                        );
                      }

                      // Normal acte row
                      const activeTarifs =
                        acte.tarifs_prestataire?.filter((t) => t.actif) || [];
                      return (
                        <tr
                          key={acte.id}
                          onClick={() =>
                            setSelectedActe({ id: acte.id, acte })
                          }
                          className="hover:bg-gray-50 cursor-pointer transition-colors"
                        >
                          <td className="px-4 py-3 text-sm font-mono text-amber-600 font-medium whitespace-nowrap">
                            {acte.code}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-900 max-w-md">
                            <div className="line-clamp-2">
                              {acte.libelle || '-'}
                            </div>
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500 hidden md:table-cell max-w-[200px] truncate">
                            {acte.category_nom || '-'}
                          </td>
                          <td className="px-4 py-3 hidden lg:table-cell">
                            <div className="flex flex-wrap gap-1">
                              {activeTarifs.length > 0 ? (
                                activeTarifs.map((t, i) => (
                                  <span
                                    key={t.id}
                                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium ${
                                      tarifColors[i % tarifColors.length]
                                    }`}
                                  >
                                    {t.type_prestataire}:{' '}
                                    {formatAmount(t.base_remboursement)}
                                  </span>
                                ))
                              ) : (
                                <span className="text-xs text-gray-400">
                                  Aucun tarif
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-3 text-center">
                            <button
                              type="button"
                              title="Historique des prix"
                              onClick={(e) => {
                                e.stopPropagation();
                                setPriceHistoryActe({
                                  id: acte.id,
                                  code: acte.code,
                                });
                              }}
                              className="inline-flex items-center justify-center w-7 h-7 rounded-md text-gray-400 hover:text-amber-600 hover:bg-amber-50 transition-colors"
                            >
                              <Clock className="w-4 h-4" />
                            </button>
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
                <p className="text-lg font-medium">Aucun acte trouve</p>
                <p className="text-sm mt-1">
                  Essayez de modifier vos filtres
                </p>
              </div>
            )}
          </div>

          {/* Pagination */}
          {data && data.total_pages > 1 && (
            <div className="mt-4 flex items-center justify-between">
              <p className="text-sm text-gray-700">
                Page {data.page} sur {data.total_pages} (
                {data.total.toLocaleString('fr-FR')} resultats)
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                  className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Precedent
                </button>
                <button
                  type="button"
                  onClick={() =>
                    setPage((p) => Math.min(data.total_pages, p + 1))
                  }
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
        <TnsActeDetailModal
          acteId={selectedActe.id}
          initialActe={selectedActe.acte}
          onClose={() => setSelectedActe(null)}
        />
      )}

      {/* Price History Modal */}
      {priceHistoryActe && (
        <PriceHistoryModal
          acteId={priceHistoryActe.id}
          acteCode={priceHistoryActe.code}
          onClose={() => setPriceHistoryActe(null)}
        />
      )}
    </div>
  );
}

export default function TnsActesPage() {
  return (
    <Suspense
      fallback={
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-amber-600" />
          </div>
        </div>
      }
    >
      <TnsActesPageContent />
    </Suspense>
  );
}
