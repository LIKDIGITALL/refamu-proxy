'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import Link from 'next/link';
import {
  Search,
  Stethoscope,
  Pill,
  BedDouble,
  Loader2,
  X,
  ArrowRight,
  BarChart3,
  FileSpreadsheet,
  Wrench,
  FolderOpen,
} from 'lucide-react';
import { getTnsStats, getTnsCategoriesTree, tnsSearch } from '@/lib/tns-api';
import { formatAmount } from '../utils';
import type { TnsStats, TnsActe, TnsProduit, TnsCategory } from '../tns-types';

const CATEGORY_TYPE_STYLES: Record<string, { bg: string; border: string; iconColor: string }> = {
  HOSPITALISATION: { bg: 'bg-blue-50', border: 'border-blue-200', iconColor: 'text-blue-600' },
  LABO: { bg: 'bg-green-50', border: 'border-green-200', iconColor: 'text-green-600' },
  IMAGERIE: { bg: 'bg-purple-50', border: 'border-purple-200', iconColor: 'text-purple-600' },
  CONSULTATION: { bg: 'bg-orange-50', border: 'border-orange-200', iconColor: 'text-orange-600' },
  NON_IONISANT: { bg: 'bg-teal-50', border: 'border-teal-200', iconColor: 'text-teal-600' },
};

function getCategoryStyle(type: string | null) {
  return CATEGORY_TYPE_STYLES[type || ''] || { bg: 'bg-gray-50', border: 'border-gray-200', iconColor: 'text-gray-600' };
}

export default function TnsDashboardPage() {
  const [stats, setStats] = useState<TnsStats | null>(null);
  const [categories, setCategories] = useState<TnsCategory[]>([]);
  const [spotlightOpen, setSpotlightOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState<{ actes: TnsActe[]; produits: TnsProduit[] } | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    getTnsStats().then(setStats).catch(() => {});
    getTnsCategoriesTree().then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setSpotlightOpen(true);
      }
      if (e.key === 'Escape') setSpotlightOpen(false);
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, []);

  useEffect(() => {
    if (spotlightOpen) setTimeout(() => inputRef.current?.focus(), 100);
  }, [spotlightOpen]);

  const doSearch = useCallback(async (q: string) => {
    if (!q.trim()) { setResults(null); return; }
    setSearching(true);
    try {
      const data = await tnsSearch(q, { page_size: 10 });
      setResults({ actes: data.actes || [], produits: data.produits || [] });
    } catch { setResults(null); }
    setSearching(false);
  }, []);

  useEffect(() => {
    const t = setTimeout(() => doSearch(query), 300);
    return () => clearTimeout(t);
  }, [query, doSearch]);

  const totalResults = results ? results.actes.length + results.produits.length : 0;

  return (
    <div className="container mx-auto px-4 py-6">
      <div className="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden">

        {/* Hero Section */}
        <div className="relative min-h-[300px] lg:min-h-[360px] bg-gradient-to-br from-amber-50 via-orange-50 to-amber-100">
          <div className="relative z-10 flex flex-col justify-center h-full p-8 lg:p-12">
            <div className="flex items-center gap-2 mb-3">
              <FileSpreadsheet className="w-5 h-5 text-amber-600" />
              <p className="text-sm font-semibold text-amber-700 uppercase tracking-wide">
                Référentiel AMU — Travailleurs Non Salariés
              </p>
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-gray-900 mb-4">
              Référentiel TNS : actes, produits et hospitalisation
            </h2>
            <p className="text-gray-600 max-w-2xl mb-6">
              Consultez les actes médicaux, produits de santé et tarifs d&apos;hospitalisation
              du régime des Travailleurs Non Salariés (TNS) de l&apos;AMU-CNSS.
            </p>

            <button
              type="button"
              onClick={() => setSpotlightOpen(true)}
              className="relative max-w-lg w-full text-left"
            >
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <div className="w-full pl-12 pr-4 py-3.5 bg-white/80 backdrop-blur-sm border border-gray-300 rounded-xl text-gray-400 text-base cursor-pointer hover:border-amber-500 hover:bg-white transition-all shadow-sm">
                Rechercher un acte, produit de santé...
              </div>
              <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs text-gray-400 bg-gray-200 px-2 py-0.5 rounded font-mono hidden sm:inline">
                Ctrl+K
              </span>
            </button>

            <div className="flex flex-wrap gap-2 mt-4">
              <Link
                href="/tns/actes"
                className="flex items-center gap-2 px-3.5 py-1.5 bg-amber-50/80 hover:bg-amber-100 border border-amber-200 rounded-lg text-sm text-amber-700 font-medium transition-colors backdrop-blur-sm"
              >
                <Stethoscope className="w-3.5 h-3.5" />
                Actes TNS
              </Link>
              <Link
                href="/tns/produits"
                className="flex items-center gap-2 px-3.5 py-1.5 bg-amber-50/80 hover:bg-amber-100 border border-amber-200 rounded-lg text-sm text-amber-700 font-medium transition-colors backdrop-blur-sm"
              >
                <Pill className="w-3.5 h-3.5" />
                Produits de santé
              </Link>
              <Link
                href="/tns/hospitalisation"
                className="flex items-center gap-2 px-3.5 py-1.5 bg-amber-50/80 hover:bg-amber-100 border border-amber-200 rounded-lg text-sm text-amber-700 font-medium transition-colors backdrop-blur-sm"
              >
                <BedDouble className="w-3.5 h-3.5" />
                Hospitalisation
              </Link>
              <Link
                href="/tns/outils"
                className="flex items-center gap-2 px-3.5 py-1.5 bg-amber-50/80 hover:bg-amber-100 border border-amber-200 rounded-lg text-sm text-amber-700 font-medium transition-colors backdrop-blur-sm"
              >
                <Wrench className="w-3.5 h-3.5" />
                Outils / Simulateurs
              </Link>
            </div>
          </div>
        </div>

        {/* Stats */}
        {stats && (
          <div className="border-t border-gray-200 bg-amber-50/30 p-6">
            <div className="flex items-center gap-2 mb-4">
              <BarChart3 className="w-5 h-5 text-amber-600" />
              <h3 className="text-lg font-bold text-gray-900">Statistiques du référentiel</h3>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="bg-white rounded-xl p-4 border border-gray-200">
                <p className="text-2xl font-bold text-amber-600">{stats.actes.toLocaleString('fr-FR')}</p>
                <p className="text-sm text-gray-500">Actes médicaux</p>
              </div>
              <div className="bg-white rounded-xl p-4 border border-gray-200">
                <p className="text-2xl font-bold text-green-600">{stats.produits_sante.toLocaleString('fr-FR')}</p>
                <p className="text-sm text-gray-500">Produits de santé</p>
              </div>
              <div className="bg-white rounded-xl p-4 border border-gray-200">
                <p className="text-2xl font-bold text-blue-600">{stats.categories.toLocaleString('fr-FR')}</p>
                <p className="text-sm text-gray-500">Catégories</p>
              </div>
              <div className="bg-white rounded-xl p-4 border border-gray-200">
                <p className="text-2xl font-bold text-purple-600">
                  {(stats.historique_prix_actes + stats.historique_prix_produits).toLocaleString('fr-FR')}
                </p>
                <p className="text-sm text-gray-500">Historique prix</p>
              </div>
            </div>
          </div>
        )}

        {/* Category Grid */}
        {categories.length > 0 && (
          <div className="border-t border-gray-200 p-6">
            <div className="flex items-center gap-2 mb-4">
              <FolderOpen className="w-5 h-5 text-amber-600" />
              <h3 className="text-lg font-bold text-gray-900">Catégories d&apos;actes</h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {categories.map((cat) => {
                const style = getCategoryStyle(cat.type);
                return (
                  <Link
                    key={cat.id}
                    href={`/tns/actes?category_id=${cat.id}`}
                    className={`${style.bg} ${style.border} border rounded-xl p-5 hover:shadow-md transition-shadow`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <div className="p-2 bg-white rounded-lg shadow-sm">
                          <Stethoscope className={`w-5 h-5 ${style.iconColor}`} />
                        </div>
                        <div>
                          <h4 className="font-semibold text-gray-800">{cat.nom}</h4>
                          {cat.type && <p className="text-sm text-gray-500">{cat.type}</p>}
                        </div>
                      </div>
                      {cat.actes_count !== undefined && (
                        <span className={`bg-white px-3 py-1 rounded-full text-sm font-medium ${style.iconColor}`}>
                          {cat.actes_count} actes
                        </span>
                      )}
                    </div>
                    {cat.description && (
                      <p className="mt-3 text-sm text-gray-600 line-clamp-2">{cat.description}</p>
                    )}
                  </Link>
                );
              })}
            </div>
          </div>
        )}

        {/* Navigation cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-gray-200 border-t border-gray-200">
          <Link href="/tns/actes" className="group flex items-center gap-4 p-6 hover:bg-amber-50/50 transition-colors">
            <div className="w-11 h-11 bg-amber-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-amber-100 transition-colors">
              <Stethoscope className="w-5 h-5 text-amber-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-amber-700 transition-colors">Actes Médicaux</h3>
              <p className="text-xs text-gray-500 mt-0.5">Labo, imagerie, consultations</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-amber-500 transition-colors shrink-0" />
          </Link>
          <Link href="/tns/produits" className="group flex items-center gap-4 p-6 hover:bg-green-50/50 transition-colors">
            <div className="w-11 h-11 bg-green-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-green-100 transition-colors">
              <Pill className="w-5 h-5 text-green-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-green-700 transition-colors">Produits de Santé</h3>
              <p className="text-xs text-gray-500 mt-0.5">Médicaments, DCI, dosages</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-green-500 transition-colors shrink-0" />
          </Link>
          <Link href="/tns/hospitalisation" className="group flex items-center gap-4 p-6 hover:bg-purple-50/50 transition-colors">
            <div className="w-11 h-11 bg-purple-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-purple-100 transition-colors">
              <BedDouble className="w-5 h-5 text-purple-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-purple-700 transition-colors">Hospitalisation</h3>
              <p className="text-xs text-gray-500 mt-0.5">Tarifs séjours, simulation</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-purple-500 transition-colors shrink-0" />
          </Link>
          <Link href="/tns/outils" className="group flex items-center gap-4 p-6 hover:bg-orange-50/50 transition-colors">
            <div className="w-11 h-11 bg-orange-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-orange-100 transition-colors">
              <Wrench className="w-5 h-5 text-orange-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-orange-700 transition-colors">Outils</h3>
              <p className="text-xs text-gray-500 mt-0.5">Simulateurs actes & séjours</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-orange-500 transition-colors shrink-0" />
          </Link>
        </div>
      </div>

      {/* Spotlight Search Modal */}
      {spotlightOpen && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center pt-[12vh]"
          onClick={() => setSpotlightOpen(false)}
        >
          <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />

          <div
            className="relative w-full max-w-2xl bg-white rounded-2xl shadow-2xl border border-gray-200 overflow-hidden mx-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3 px-5 py-4 border-b border-gray-200">
              <Search className="w-5 h-5 text-gray-400 shrink-0" />
              <input
                ref={inputRef}
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Rechercher un acte ou produit TNS..."
                className="flex-1 text-lg text-gray-900 placeholder-gray-400 outline-none bg-transparent"
              />
              {searching && <Loader2 className="w-5 h-5 animate-spin text-amber-600 shrink-0" />}
              <button
                type="button"
                title="Fermer"
                onClick={() => setSpotlightOpen(false)}
                className="p-1 rounded-lg hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="max-h-[60vh] overflow-y-auto">
              {query.trim() && totalResults > 0 && (
                <>
                  <div className="px-5 py-3 bg-gray-50 border-b border-gray-100">
                    <span className="text-sm font-medium text-gray-500">
                      {totalResults} résultat{totalResults > 1 ? 's' : ''} pour « {query} »
                    </span>
                  </div>

                  {results!.actes.length > 0 && (
                    <div>
                      <div className="flex items-center gap-2 px-5 py-2.5 bg-amber-50 border-b border-amber-100">
                        <Stethoscope className="w-4 h-4 text-amber-600" />
                        <span className="text-sm font-semibold text-amber-700 uppercase">Actes TNS</span>
                        <span className="text-xs bg-amber-200 text-amber-700 px-2 py-0.5 rounded-full font-medium">{results!.actes.length}</span>
                      </div>
                      <div className="divide-y divide-gray-100">
                        {results!.actes.map((a) => (
                          <Link
                            key={a.id}
                            href={`/tns/actes?search=${encodeURIComponent(a.code)}`}
                            onClick={() => setSpotlightOpen(false)}
                            className="block px-5 py-2.5 hover:bg-amber-50 transition-colors"
                          >
                            <div className="flex items-center justify-between">
                              <div>
                                <span className="font-mono text-sm text-amber-600 mr-2">{a.code}</span>
                                <span className="text-base text-gray-900">{a.libelle || '—'}</span>
                              </div>
                              {a.tarifs_prestataire?.[0] && (
                                <span className="ml-auto text-xs font-medium text-amber-600 whitespace-nowrap">
                                  {formatAmount(a.tarifs_prestataire[0].base_remboursement)}
                                </span>
                              )}
                            </div>
                            {a.category_nom && <p className="text-xs text-gray-500 mt-0.5">{a.category_nom}</p>}
                          </Link>
                        ))}
                      </div>
                    </div>
                  )}

                  {results!.produits.length > 0 && (
                    <div>
                      <div className="flex items-center gap-2 px-5 py-2.5 bg-green-50 border-b border-green-100">
                        <Pill className="w-4 h-4 text-green-600" />
                        <span className="text-sm font-semibold text-green-700 uppercase">Produits de santé</span>
                        <span className="text-xs bg-green-200 text-green-700 px-2 py-0.5 rounded-full font-medium">{results!.produits.length}</span>
                      </div>
                      <div className="divide-y divide-gray-100">
                        {results!.produits.map((p) => (
                          <Link
                            key={p.id}
                            href={`/tns/produits?search=${encodeURIComponent(p.code_produit || '')}`}
                            onClick={() => setSpotlightOpen(false)}
                            className="block px-5 py-2.5 hover:bg-green-50 transition-colors"
                          >
                            <div className="flex items-center justify-between">
                              <div>
                                {p.code_produit && <span className="font-mono text-sm text-amber-600 mr-2">{p.code_produit}</span>}
                                <span className="text-base text-gray-900">{p.nom_medicament || '—'}</span>
                              </div>
                              {p.base_remboursement && (
                                <span className="ml-auto text-xs font-medium text-green-600 whitespace-nowrap">
                                  {formatAmount(p.base_remboursement)}
                                </span>
                              )}
                            </div>
                            {p.dci && <p className="text-xs text-gray-500 mt-0.5">{p.dci} · {p.forme}</p>}
                          </Link>
                        ))}
                      </div>
                    </div>
                  )}
                  <div className="h-3" />
                </>
              )}

              {query.trim() && !searching && results && totalResults === 0 && (
                <div className="px-5 py-10 text-center">
                  <Search className="w-10 h-10 text-gray-300 mx-auto mb-3" />
                  <p className="text-base text-gray-500">Aucun résultat pour « {query} »</p>
                  <p className="text-sm text-gray-400 mt-1">Essayez un autre code, libellé ou nom</p>
                </div>
              )}

              {!query.trim() && (
                <div className="px-5 py-10 text-center">
                  <Search className="w-10 h-10 text-gray-300 mx-auto mb-3" />
                  <p className="text-base text-gray-500">Tapez pour rechercher dans le référentiel TNS</p>
                  <div className="flex justify-center gap-2 mt-4">
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Actes</span>
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Produits</span>
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Hospitalisation</span>
                  </div>
                </div>
              )}
            </div>

            <div className="px-5 py-2.5 border-t border-gray-100 bg-gray-50 flex items-center justify-between text-xs text-gray-400">
              <span><kbd className="bg-gray-200 text-gray-500 px-1.5 py-0.5 rounded font-mono">Esc</kbd> pour fermer</span>
              <span>Recherche dans le REFERAMU TNS</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
