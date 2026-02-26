'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import Link from 'next/link';
import {
  Search,
  Stethoscope,
  Pill,
  BedDouble,
  Building2,
  Loader2,
  X,
  ArrowRight,
} from 'lucide-react';
import { dbSearch } from '@/lib/api';
import { formatAmount } from './utils';
import type { Acte, Produit, Prestataire } from './types';

export default function HomePage() {
  const [spotlightOpen, setSpotlightOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState<{ actes: Acte[]; produits: Produit[]; prestataires: Prestataire[] } | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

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

  const search = useCallback(async (q: string) => {
    if (!q.trim()) { setResults(null); return; }
    setSearching(true);
    try {
      const data = await dbSearch(q, 10);
      setResults({
        actes: (data.actes || []) as Acte[],
        produits: (data.produits || []) as Produit[],
        prestataires: (data.prestataires || []) as Prestataire[],
      });
    } catch { setResults(null); }
    setSearching(false);
  }, []);

  useEffect(() => {
    const t = setTimeout(() => search(query), 300);
    return () => clearTimeout(t);
  }, [query, search]);

  const totalResults = results
    ? results.actes.length + results.produits.length + results.prestataires.length
    : 0;

  return (
    <div className="container mx-auto px-4 py-6">
      {/* Single unified card */}
      <div className="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden">

        {/* Hero Section with background image */}
        <div className="relative min-h-[340px] lg:min-h-[400px]">
          {/* Background image */}
          <div
            className="absolute inset-0 bg-cover bg-center"
            style={{ backgroundImage: "url('/assets/img/image-bg.jpg')" }}
          />
          {/* White blurred overlay */}
          <div className="absolute inset-0 bg-gradient-to-r from-white from-35% via-white/85 via-55% to-white/25 backdrop-blur-[1px]" />

          <div className="relative z-10 flex flex-col lg:flex-row items-stretch h-full p-8 lg:p-12">
            <div className="flex-1 lg:max-w-[58%] flex flex-col justify-center">
              <p className="text-sm font-semibold text-cnss-600 uppercase tracking-wide mb-2">
                Assurance Maladie Universelle — CNSS
              </p>
              <h2 className="text-2xl sm:text-3xl lg:text-4xl font-bold text-gray-900 mb-6">
                Actes, produits, tarifs : tout le référentiel AMU !
              </h2>

              <button
                type="button"
                onClick={() => setSpotlightOpen(true)}
                className="relative max-w-lg w-full text-left"
              >
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <div className="w-full pl-12 pr-4 py-3.5 bg-white/80 backdrop-blur-sm border border-gray-300 rounded-xl text-gray-400 text-base cursor-pointer hover:border-cnss-500 hover:bg-white transition-all shadow-sm">
                  Rechercher par code, libellé, nom...
                </div>
                <span className="absolute right-4 top-1/2 -translate-y-1/2 text-xs text-gray-400 bg-gray-200 px-2 py-0.5 rounded font-mono hidden sm:inline">
                  Ctrl+K
                </span>
              </button>

              <div className="flex flex-wrap gap-2 mt-4">
                <Link
                  href="/actes"
                  className="flex items-center gap-2 px-3.5 py-1.5 bg-cnss-50/80 hover:bg-cnss-100 border border-cnss-200 rounded-lg text-sm text-cnss-700 font-medium transition-colors backdrop-blur-sm"
                >
                  <Stethoscope className="w-3.5 h-3.5" />
                  Actes médicaux
                </Link>
                <Link
                  href="/sejours"
                  className="flex items-center gap-2 px-3.5 py-1.5 bg-cnss-50/80 hover:bg-cnss-100 border border-cnss-200 rounded-lg text-sm text-cnss-700 font-medium transition-colors backdrop-blur-sm"
                >
                  <BedDouble className="w-3.5 h-3.5" />
                  Séjours
                </Link>
                <Link
                  href="/produits"
                  className="flex items-center gap-2 px-3.5 py-1.5 bg-cnss-50/80 hover:bg-cnss-100 border border-cnss-200 rounded-lg text-sm text-cnss-700 font-medium transition-colors backdrop-blur-sm"
                >
                  <Pill className="w-3.5 h-3.5" />
                  Produits
                </Link>
                <Link
                  href="/prestataires"
                  className="flex items-center gap-2 px-3.5 py-1.5 bg-cnss-50/80 hover:bg-cnss-100 border border-cnss-200 rounded-lg text-sm text-cnss-700 font-medium transition-colors backdrop-blur-sm"
                >
                  <Building2 className="w-3.5 h-3.5" />
                  Prestataires
                </Link>
              </div>
            </div>

            {/* Right spacer for image */}
            <div className="hidden lg:block flex-1" />
          </div>
        </div>

        {/* Navigation cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 sm:divide-x divide-gray-200 border-t border-gray-200">
          <Link href="/actes" className="group flex items-center gap-4 p-6 hover:bg-cnss-50/50 transition-colors">
            <div className="w-11 h-11 bg-cnss-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-cnss-100 transition-colors">
              <Stethoscope className="w-5 h-5 text-cnss-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-cnss-700 transition-colors">Actes Médicaux</h3>
              <p className="text-xs text-gray-500 mt-0.5">Consultations, analyses, imagerie, chirurgie</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-cnss-500 transition-colors shrink-0" />
          </Link>
          <Link href="/sejours" className="group flex items-center gap-4 p-6 hover:bg-purple-50/50 transition-colors">
            <div className="w-11 h-11 bg-purple-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-purple-100 transition-colors">
              <BedDouble className="w-5 h-5 text-purple-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-purple-700 transition-colors">Séjours Hospitaliers</h3>
              <p className="text-xs text-gray-500 mt-0.5">Forfaits, chambres et tarifs par période</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-purple-500 transition-colors shrink-0" />
          </Link>
          <Link href="/produits" className="group flex items-center gap-4 p-6 hover:bg-green-50/50 transition-colors">
            <div className="w-11 h-11 bg-green-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-green-100 transition-colors">
              <Pill className="w-5 h-5 text-green-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-green-700 transition-colors">Produits Pharmaceutiques</h3>
              <p className="text-xs text-gray-500 mt-0.5">Médicaments, génériques et tarifs</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-green-500 transition-colors shrink-0" />
          </Link>
          <Link href="/prestataires" className="group flex items-center gap-4 p-6 hover:bg-amber-50/50 transition-colors">
            <div className="w-11 h-11 bg-amber-50 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-amber-100 transition-colors">
              <Building2 className="w-5 h-5 text-amber-600" />
            </div>
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 group-hover:text-amber-700 transition-colors">Prestataires</h3>
              <p className="text-xs text-gray-500 mt-0.5">Établissements conventionnés AMU</p>
            </div>
            <ArrowRight className="w-4 h-4 text-gray-300 group-hover:text-amber-500 transition-colors shrink-0" />
          </Link>
        </div>

        {/* Why consult section */}
        <div className="border-t border-gray-200 bg-gray-50/50 p-8">
          <h3 className="text-lg font-bold text-gray-900 mb-5">
            Pourquoi consulter le REFERAMU CNSS ?
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="flex gap-3">
              <div className="flex items-center justify-center w-10 h-10 bg-cnss-50 rounded-lg shrink-0">
                <Search className="w-5 h-5 text-cnss-600" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Connaître les tarifs de référence</h4>
                <p className="text-xs text-gray-500 mt-1">
                  Vérifiez les prix appliqués par la CNSS pour chaque acte, séjour ou produit.
                </p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="flex items-center justify-center w-10 h-10 bg-green-50 rounded-lg shrink-0">
                <Pill className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Anticiper votre reste à charge</h4>
                <p className="text-xs text-gray-500 mt-1">
                  Sachez à l&apos;avance le montant du ticket modérateur selon le taux de prise en charge.
                </p>
              </div>
            </div>
            <div className="flex gap-3">
              <div className="flex items-center justify-center w-10 h-10 bg-purple-50 rounded-lg shrink-0">
                <Building2 className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <h4 className="text-sm font-semibold text-gray-900">Choisir le bon prestataire</h4>
                <p className="text-xs text-gray-500 mt-1">
                  Comparez les tarifs selon le niveau de prestataire pour optimiser votre prise en charge.
                </p>
              </div>
            </div>
          </div>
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
                placeholder="Rechercher un acte, produit, séjour..."
                className="flex-1 text-lg text-gray-900 placeholder-gray-400 outline-none bg-transparent"
              />
              {searching && <Loader2 className="w-5 h-5 animate-spin text-cnss-600 shrink-0" />}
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
                      <div className="flex items-center gap-2 px-5 py-2.5 bg-cnss-50 border-b border-cnss-100">
                        <Stethoscope className="w-4 h-4 text-cnss-600" />
                        <span className="text-sm font-semibold text-cnss-700 uppercase">Actes médicaux</span>
                        <span className="text-xs bg-cnss-200 text-cnss-700 px-2 py-0.5 rounded-full font-medium">{results!.actes.length}</span>
                      </div>
                      <div className="divide-y divide-gray-100">
                        {results!.actes.map((a) => (
                          <Link key={a.code} href={`/actes?search=${a.code}`} onClick={() => setSpotlightOpen(false)} className="block px-5 py-2.5 hover:bg-cnss-50 transition-colors">
                            <div className="flex items-center justify-between">
                              <div>
                                <span className="font-mono text-sm text-cnss-600 mr-2">{a.code}</span>
                                <span className="text-base text-gray-900">{a.extra_info?.libellé || a.libelle || '—'}</span>
                              </div>
                              {a.tarifs?.[0] && (
                                <span className="ml-auto text-xs font-medium text-cnss-600 whitespace-nowrap">{formatAmount(a.tarifs[0].base_remboursement)}</span>
                              )}
                            </div>
                            {a.chapitre && <p className="text-xs text-gray-500 mt-0.5">{a.chapitre}</p>}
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
                          <Link key={p.code} href={`/produits?search=${p.code}`} onClick={() => setSpotlightOpen(false)} className="block px-5 py-2.5 hover:bg-green-50 transition-colors">
                            <div className="flex items-center justify-between">
                              <div>
                                <span className="font-mono text-sm text-cnss-600 mr-2">{p.code}</span>
                                <span className="text-base text-gray-900">{p.nom_commercial || '—'}</span>
                              </div>
                            </div>
                            {p.dci && <p className="text-xs text-gray-500 mt-0.5">{p.dci} · {p.forme}</p>}
                          </Link>
                        ))}
                      </div>
                    </div>
                  )}

                  {results!.prestataires.length > 0 && (
                    <div>
                      <div className="flex items-center gap-2 px-5 py-2.5 bg-amber-50 border-b border-amber-100">
                        <Building2 className="w-4 h-4 text-amber-600" />
                        <span className="text-sm font-semibold text-amber-700 uppercase">Prestataires</span>
                        <span className="text-xs bg-amber-200 text-amber-700 px-2 py-0.5 rounded-full font-medium">{results!.prestataires.length}</span>
                      </div>
                      <div className="divide-y divide-gray-100">
                        {results!.prestataires.map((p) => (
                          <Link key={p.code} href={`/prestataires?search=${p.code}`} onClick={() => setSpotlightOpen(false)} className="block px-5 py-2.5 hover:bg-amber-50 transition-colors">
                            <div className="flex items-center justify-between">
                              <div>
                                <span className="font-mono text-sm text-cnss-600 mr-2">{p.code}</span>
                                <span className="text-base text-gray-900">{p.nom}</span>
                              </div>
                              {p.type_prestataire && (
                                <span className="ml-auto text-xs font-medium text-amber-600 whitespace-nowrap">{p.type_prestataire}</span>
                              )}
                            </div>
                            {p.region && <p className="text-xs text-gray-500 mt-0.5">{p.region}</p>}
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
                  <p className="text-base text-gray-500">Tapez pour rechercher dans le référentiel</p>
                  <div className="flex justify-center gap-2 mt-4">
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Actes</span>
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Séjours</span>
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Produits</span>
                    <span className="text-xs bg-gray-100 text-gray-500 px-2 py-1 rounded">Prestataires</span>
                  </div>
                </div>
              )}
            </div>

            <div className="px-5 py-2.5 border-t border-gray-100 bg-gray-50 flex items-center justify-between text-xs text-gray-400">
              <span><kbd className="bg-gray-200 text-gray-500 px-1.5 py-0.5 rounded font-mono">Esc</kbd> pour fermer</span>
              <span>Recherche dans le REFERAMU CNSS</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
