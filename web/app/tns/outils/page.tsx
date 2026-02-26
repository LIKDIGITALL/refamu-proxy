'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import {
  Wrench,
  Stethoscope,
  BedDouble,
  Search,
  Calculator,
  X,
  Loader2,
} from 'lucide-react';
import {
  tnsSearch,
  getTnsActe,
  getTnsHospitalisationOptions,
  getTnsHospitalisationTarifs,
  tnsSimulerActe,
} from '@/lib/tns-api';
import type { TnsActe } from '@/app/tns-types';
import { formatAmount } from '../../utils';

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

interface ActeSimulationResult {
  acte_id: number;
  acte_code: string;
  acte_libelle: string;
  type_prestataire: string;
  quantite: number;
  prix_unitaire_prestataire: number | null;
  prix_total_prestataire: number | null;
  base_remboursement_unitaire: number;
  base_remboursement_totale: number;
  taux_prise_en_charge: number;
  montant_rembourse: number;
  part_patient: number;
  depassement: number | null;
}

interface HospSimulationResult {
  details_jour_par_jour: {
    jour: number;
    base_remboursement_jour: number;
    taux_prise_en_charge: number;
    part_amu: number;
    part_assure: number;
  }[];
  total: {
    duree_sejour: number;
    total_base_remboursement: number;
    total_part_amu: number;
    total_part_assure: number;
    prix_journalier_prestataire: number | null;
    total_prestataire: number | null;
    depassement: number | null;
  };
}

/* ------------------------------------------------------------------ */
/* Tab type                                                            */
/* ------------------------------------------------------------------ */

type Tab = 'acte' | 'hospitalisation';

/* ------------------------------------------------------------------ */
/* Acte Simulator Tab                                                  */
/* ------------------------------------------------------------------ */

function ActeSimulator() {
  // Search / autocomplete
  const [searchInput, setSearchInput] = useState('');
  const [searchResults, setSearchResults] = useState<TnsActe[]>([]);
  const [searching, setSearching] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const searchTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Selected acte
  const [selectedActe, setSelectedActe] = useState<TnsActe | null>(null);
  const [loadingActe, setLoadingActe] = useState(false);

  // Form fields
  const [typePrestataire, setTypePrestataire] = useState('');
  const [prixPrestataire, setPrixPrestataire] = useState('');
  const [quantite, setQuantite] = useState(1);
  const [date, setDate] = useState(() => {
    const d = new Date();
    return d.toISOString().split('T')[0];
  });

  // Simulation result
  const [simulating, setSimulating] = useState(false);
  const [result, setResult] = useState<ActeSimulationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Close dropdown on outside click
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  // Debounced search
  useEffect(() => {
    if (searchTimerRef.current) clearTimeout(searchTimerRef.current);

    if (!searchInput.trim() || searchInput.trim().length < 2) {
      setSearchResults([]);
      setShowDropdown(false);
      return;
    }

    searchTimerRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const data = await tnsSearch(searchInput.trim(), { page_size: 10 });
        setSearchResults(data.actes || []);
        setShowDropdown(true);
      } catch {
        setSearchResults([]);
      } finally {
        setSearching(false);
      }
    }, 300);

    return () => {
      if (searchTimerRef.current) clearTimeout(searchTimerRef.current);
    };
  }, [searchInput]);

  // Load full acte detail when selected
  const handleSelectActe = useCallback(async (acte: TnsActe) => {
    setShowDropdown(false);
    setSearchInput('');
    setSearchResults([]);
    setResult(null);
    setError(null);
    setLoadingActe(true);

    try {
      const fullActe = await getTnsActe(acte.id);
      setSelectedActe(fullActe);
      // Default to first tarif prestataire type
      if (fullActe.tarifs_prestataire && fullActe.tarifs_prestataire.length > 0) {
        setTypePrestataire(fullActe.tarifs_prestataire[0].type_prestataire);
      } else {
        setTypePrestataire('');
      }
    } catch {
      setSelectedActe(acte);
      setTypePrestataire('');
    } finally {
      setLoadingActe(false);
    }
  }, []);

  const handleClearActe = () => {
    setSelectedActe(null);
    setTypePrestataire('');
    setPrixPrestataire('');
    setQuantite(1);
    setResult(null);
    setError(null);
  };

  const handleSimulate = async () => {
    if (!selectedActe || !typePrestataire) return;
    setSimulating(true);
    setError(null);
    setResult(null);

    try {
      const params: Record<string, string | number> = {
        acte_id: selectedActe.id,
        type_prestataire: typePrestataire,
        quantite,
        date,
      };
      if (prixPrestataire) params.prix_prestataire = prixPrestataire;
      const data = await tnsSimulerActe(params);
      setResult(data as unknown as ActeSimulationResult);
    } catch {
      setError('Erreur lors de la simulation. Verifiez vos parametres.');
    } finally {
      setSimulating(false);
    }
  };

  // Get unique prestataire types from the selected acte tarifs
  const prestatairTypes = selectedActe?.tarifs_prestataire
    ?.filter((t) => t.actif)
    .map((t) => t.type_prestataire)
    .filter((v, i, a) => a.indexOf(v) === i) || [];

  return (
    <div className="space-y-6">
      {/* Search Field */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h3 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
          <Search className="w-4 h-4 text-amber-600" />
          Rechercher un acte medical
        </h3>

        {!selectedActe ? (
          <div className="relative" ref={dropdownRef}>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
              <input
                type="text"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Tapez un code ou un libelle d'acte..."
                className="w-full pl-10 pr-10 py-3 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 focus:border-amber-500"
              />
              {searching && (
                <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 animate-spin text-amber-500" />
              )}
            </div>

            {/* Autocomplete dropdown */}
            {showDropdown && searchResults.length > 0 && (
              <div className="absolute z-20 top-full left-0 right-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg max-h-72 overflow-y-auto">
                {searchResults.map((acte) => (
                  <button
                    key={acte.id}
                    type="button"
                    onClick={() => handleSelectActe(acte)}
                    className="w-full text-left px-4 py-3 hover:bg-amber-50 border-b border-gray-100 last:border-b-0 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <span className="text-xs font-mono font-semibold text-amber-600 bg-amber-50 px-2 py-0.5 rounded shrink-0">
                        {acte.code}
                      </span>
                      <span className="text-sm text-gray-800 line-clamp-1">
                        {acte.libelle || 'Sans libelle'}
                      </span>
                    </div>
                    {acte.category_nom && (
                      <p className="text-xs text-gray-400 mt-0.5 ml-0.5">{acte.category_nom}</p>
                    )}
                  </button>
                ))}
              </div>
            )}

            {showDropdown && searchResults.length === 0 && !searching && searchInput.trim().length >= 2 && (
              <div className="absolute z-20 top-full left-0 right-0 mt-1 bg-white border border-gray-200 rounded-lg shadow-lg p-4 text-center text-sm text-gray-500">
                Aucun acte trouve pour &laquo; {searchInput} &raquo;
              </div>
            )}
          </div>
        ) : (
          <div className="flex items-center gap-3">
            {loadingActe ? (
              <div className="flex-1 flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-lg p-4">
                <Loader2 className="w-4 h-4 animate-spin text-amber-600" />
                <span className="text-sm text-amber-700">Chargement des details...</span>
              </div>
            ) : (
              <div className="flex-1 bg-amber-50 border border-amber-200 rounded-lg p-4">
                <div className="flex items-center gap-3">
                  <Stethoscope className="w-5 h-5 text-amber-600 shrink-0" />
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono font-bold text-amber-700 bg-amber-100 px-2 py-0.5 rounded">
                        {selectedActe.code}
                      </span>
                      {selectedActe.category_nom && (
                        <span className="text-xs text-gray-500">{selectedActe.category_nom}</span>
                      )}
                    </div>
                    <p className="text-sm font-medium text-gray-900 mt-1 line-clamp-2">
                      {selectedActe.libelle || 'Sans libelle'}
                    </p>
                  </div>
                </div>
              </div>
            )}
            <button
              type="button"
              onClick={handleClearActe}
              title="Retirer l'acte selectionne"
              className="p-2 rounded-lg hover:bg-gray-100 text-gray-400 hover:text-gray-600 transition-colors shrink-0"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        )}
      </div>

      {/* Simulation Form */}
      {selectedActe && !loadingActe && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-6 py-4 border-b bg-amber-50">
            <div className="flex items-center gap-2">
              <Calculator className="w-5 h-5 text-amber-600" />
              <h3 className="font-semibold text-gray-800">Parametres de simulation</h3>
            </div>
          </div>

          <div className="p-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Type de prestataire
                </label>
                <select
                  value={typePrestataire}
                  onChange={(e) => setTypePrestataire(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white"
                >
                  {prestatairTypes.length === 0 && (
                    <option value="">Aucun tarif disponible</option>
                  )}
                  {prestatairTypes.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Prix prestataire <span className="text-gray-400">(optionnel)</span>
                </label>
                <input
                  type="number"
                  min={0}
                  value={prixPrestataire}
                  onChange={(e) => setPrixPrestataire(e.target.value)}
                  placeholder="Prix reel pratique"
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Quantite
                </label>
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={quantite}
                  onChange={(e) => setQuantite(Math.max(1, parseInt(e.target.value) || 1))}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Date
                </label>
                <input
                  type="date"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
                />
              </div>
            </div>

            <div className="mt-5">
              <button
                type="button"
                onClick={handleSimulate}
                disabled={simulating || !typePrestataire}
                className="flex items-center justify-center gap-2 px-6 py-3 bg-amber-600 text-white rounded-lg font-medium hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {simulating ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Calculator className="w-4 h-4" />
                )}
                Simuler
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
          <X className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {/* Simulation Results */}
      {result && (
        <div className="space-y-4">
          <h3 className="text-sm font-semibold text-gray-700">Resultat de la simulation</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {/* Prix Prestataire */}
            <div className="bg-blue-50 rounded-xl border border-blue-200 p-5">
              <p className="text-xs font-medium text-blue-600 mb-1">Prix Prestataire</p>
              <p className="text-2xl font-bold text-blue-800">
                {formatAmount(result.prix_total_prestataire)}
              </p>
              {result.quantite > 1 && (
                <p className="text-xs text-blue-500 mt-1">
                  {result.quantite} x {formatAmount(result.prix_unitaire_prestataire)}
                </p>
              )}
            </div>

            {/* Prise en charge AMU */}
            <div className="bg-green-50 rounded-xl border border-green-200 p-5">
              <p className="text-xs font-medium text-green-600 mb-1">Prise en charge AMU</p>
              <p className="text-2xl font-bold text-green-800">
                {formatAmount(result.montant_rembourse)}
              </p>
              <p className="text-xs text-green-500 mt-1">
                Taux : {result.taux_prise_en_charge}%
              </p>
            </div>

            {/* Montant a payer */}
            <div className="bg-orange-50 rounded-xl border border-orange-200 p-5">
              <p className="text-xs font-medium text-orange-600 mb-1">Montant a payer</p>
              <p className="text-3xl font-bold text-orange-800">
                {formatAmount(result.part_patient)}
              </p>
            </div>
          </div>

          {/* Depassement warning */}
          {result.depassement !== null && result.depassement > 0 && (
            <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
              <X className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-red-800">Depassement detecte</p>
                <p className="text-sm text-red-700">
                  Le prix du prestataire depasse la base de remboursement de{' '}
                  <span className="font-bold">{formatAmount(result.depassement)}</span>
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Empty state */}
      {!selectedActe && !result && !error && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
          <Stethoscope className="w-12 h-12 mx-auto mb-4 text-gray-300" />
          <p className="text-lg font-medium text-gray-500">Recherchez un acte medical</p>
          <p className="text-sm text-gray-400 mt-1">
            Utilisez la barre de recherche ci-dessus pour trouver un acte et simuler sa prise en charge
          </p>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Hospitalisation Simulator Tab                                       */
/* ------------------------------------------------------------------ */

function HospitalisationSimulator() {
  const [options, setOptions] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  // Form state
  const [typePrestataire, setTypePrestataire] = useState('');
  const [typeCommodite, setTypeCommodite] = useState('');
  const [nombreLits, setNombreLits] = useState(1);
  const [dureeSejour, setDureeSejour] = useState(5);
  const [prixJournalier, setPrixJournalier] = useState('');

  // Derived lists (support both old and new API format)
  const prestataireList: string[] = (options as Record<string, unknown>)?.types_prestataires as string[]
    ?? (options as Record<string, unknown>)?.types_prestataire as string[]
    ?? [];
  const commoditeList: { code: string; label: string }[] =
    ((options as Record<string, unknown>)?.commodites as { code: string; label: string }[]) ?? [];
  const legacyCommoditeList: string[] =
    ((options as Record<string, unknown>)?.types_commodite as string[]) ?? [];

  // Results
  const [simulating, setSimulating] = useState(false);
  const [result, setResult] = useState<HospSimulationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getTnsHospitalisationOptions()
      .then((data) => {
        const raw = data as unknown as Record<string, unknown>;
        setOptions(raw);
        const prestaList = (raw.types_prestataires as string[]) ?? (raw.types_prestataire as string[]) ?? [];
        if (prestaList.length > 0) setTypePrestataire(prestaList[0]);
        const comms = raw.commodites as { code: string }[] | undefined;
        if (comms && comms.length > 0) {
          setTypeCommodite(comms[0].code);
        } else {
          const legacy = raw.types_commodite as string[] | undefined;
          if (legacy && legacy.length > 0) setTypeCommodite(legacy[0]);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSimulate = async () => {
    if (!typePrestataire || !typeCommodite) return;
    setSimulating(true);
    setError(null);
    setResult(null);
    try {
      const params: Record<string, string | number> = {
        type_prestataire: typePrestataire,
        type_commodite: typeCommodite,
        nombre_lits: nombreLits,
        duree_sejour: dureeSejour,
      };
      if (prixJournalier) params.prix_journalier_prestataire = prixJournalier;
      const data = await getTnsHospitalisationTarifs(params);
      setResult(data as unknown as HospSimulationResult);
    } catch {
      setError('Erreur lors de la simulation. Verifiez vos parametres.');
    } finally {
      setSimulating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-16">
        <Loader2 className="w-8 h-8 animate-spin text-amber-600" />
      </div>
    );
  }

  if (!options) {
    return (
      <div className="text-center py-16 text-gray-500">
        <BedDouble className="w-12 h-12 mx-auto mb-4 text-gray-300" />
        <p className="text-lg font-medium">Donnees d&apos;hospitalisation non disponibles</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Simulation Form */}
      <div className="lg:col-span-1">
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden sticky top-20">
          <div className="px-6 py-4 border-b bg-amber-50">
            <div className="flex items-center gap-2">
              <Calculator className="w-5 h-5 text-amber-600" />
              <h3 className="font-semibold text-gray-800">Parametres de simulation</h3>
            </div>
          </div>

          <div className="p-6 space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Type de prestataire</label>
              <select
                value={typePrestataire}
                onChange={(e) => setTypePrestataire(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white"
              >
                {prestataireList.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Type de commodite</label>
              <select
                value={typeCommodite}
                onChange={(e) => setTypeCommodite(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white"
              >
                {commoditeList.length > 0
                  ? commoditeList.map((c) => (
                      <option key={c.code} value={c.code}>{c.label}</option>
                    ))
                  : legacyCommoditeList.map((t) => (
                      <option key={t} value={t}>{t}</option>
                    ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Nombre de lits</label>
              <select
                value={nombreLits}
                onChange={(e) => setNombreLits(Number(e.target.value))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 bg-white"
              >
                {((options as Record<string, unknown>)?.nombre_lits_options as number[] || [1, 2, 3, 4, 5, 6]).map((n) => (
                  <option key={n} value={n}>{n} lit{n > 1 ? 's' : ''}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Duree du sejour (jours)</label>
              <input
                type="number"
                min={1}
                max={365}
                value={dureeSejour}
                onChange={(e) => setDureeSejour(Math.max(1, parseInt(e.target.value) || 1))}
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Prix journalier prestataire <span className="text-gray-400">(optionnel)</span>
              </label>
              <input
                type="number"
                min={0}
                value={prixJournalier}
                onChange={(e) => setPrixJournalier(e.target.value)}
                placeholder="Ex: 25000"
                className="w-full border border-gray-300 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-amber-500"
              />
              <p className="text-xs text-gray-400 mt-1">Pour calculer le depassement eventuel</p>
            </div>

            <button
              type="button"
              onClick={handleSimulate}
              disabled={simulating || !typePrestataire || !typeCommodite}
              className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-amber-600 text-white rounded-lg font-medium hover:bg-amber-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {simulating ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Calculator className="w-4 h-4" />
              )}
              Simuler
            </button>
          </div>
        </div>
      </div>

      {/* Results */}
      <div className="lg:col-span-2 space-y-6">
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
            <X className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        {result && (
          <>
            {/* Summary Cards */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
                <p className="text-xs text-gray-500 mb-1">Duree</p>
                <p className="text-xl font-bold text-gray-900">
                  {result.total.duree_sejour} jour{result.total.duree_sejour > 1 ? 's' : ''}
                </p>
              </div>
              <div className="bg-white rounded-xl border border-gray-200 p-4 text-center">
                <p className="text-xs text-gray-500 mb-1">Total base remb.</p>
                <p className="text-xl font-bold text-amber-600">
                  {formatAmount(result.total.total_base_remboursement)}
                </p>
              </div>
              <div className="bg-white rounded-xl border border-green-200 p-4 text-center">
                <p className="text-xs text-green-600 mb-1">Part AMU</p>
                <p className="text-xl font-bold text-green-700">
                  {formatAmount(result.total.total_part_amu)}
                </p>
              </div>
              <div className="bg-white rounded-xl border border-amber-200 p-4 text-center">
                <p className="text-xs text-amber-600 mb-1">Part assure</p>
                <p className="text-xl font-bold text-amber-700">
                  {formatAmount(result.total.total_part_assure)}
                </p>
              </div>
            </div>

            {result.total.depassement !== null && result.total.depassement > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-4 flex items-start gap-3">
                <X className="w-5 h-5 text-red-500 shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-red-800">Depassement detecte</p>
                  <p className="text-sm text-red-700">
                    Le prix du prestataire ({formatAmount(result.total.total_prestataire)})
                    depasse la base de remboursement de{' '}
                    <span className="font-bold">{formatAmount(result.total.depassement)}</span>
                  </p>
                </div>
              </div>
            )}

            {/* Day-by-day table */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
              <div className="px-6 py-3 border-b bg-gray-50">
                <h3 className="font-semibold text-gray-800">Detail jour par jour</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 bg-gray-50">
                      <th className="px-4 py-2.5 text-left font-medium text-gray-600">Jour</th>
                      <th className="px-4 py-2.5 text-right font-medium text-gray-600">Base remb./jour</th>
                      <th className="px-4 py-2.5 text-right font-medium text-gray-600">Taux</th>
                      <th className="px-4 py-2.5 text-right font-medium text-gray-600">Part AMU</th>
                      <th className="px-4 py-2.5 text-right font-medium text-gray-600">Part assure</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.details_jour_par_jour.map((d) => (
                      <tr key={d.jour} className="border-b border-gray-100 last:border-b-0">
                        <td className="px-4 py-2.5 text-gray-900 font-medium">Jour {d.jour}</td>
                        <td className="px-4 py-2.5 text-right text-gray-700">{formatAmount(d.base_remboursement_jour)}</td>
                        <td className="px-4 py-2.5 text-right text-gray-600">{d.taux_prise_en_charge}%</td>
                        <td className="px-4 py-2.5 text-right font-medium text-green-700">{formatAmount(d.part_amu)}</td>
                        <td className="px-4 py-2.5 text-right font-medium text-amber-700">{formatAmount(d.part_assure)}</td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr className="border-t-2 border-gray-300 bg-gray-50 font-bold">
                      <td className="px-4 py-3 text-gray-900">Total</td>
                      <td className="px-4 py-3 text-right text-amber-700">{formatAmount(result.total.total_base_remboursement)}</td>
                      <td className="px-4 py-3"></td>
                      <td className="px-4 py-3 text-right text-green-700">{formatAmount(result.total.total_part_amu)}</td>
                      <td className="px-4 py-3 text-right text-amber-700">{formatAmount(result.total.total_part_assure)}</td>
                    </tr>
                  </tfoot>
                </table>
              </div>
            </div>
          </>
        )}

        {!result && !error && !simulating && (
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
            <BedDouble className="w-12 h-12 mx-auto mb-4 text-gray-300" />
            <p className="text-lg font-medium text-gray-500">Configurez vos parametres</p>
            <p className="text-sm text-gray-400 mt-1">
              Selectionnez un type de prestataire, le type de commodite et la duree pour simuler les couts
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Main Page                                                           */
/* ------------------------------------------------------------------ */

export default function TnsOutilsPage() {
  const [activeTab, setActiveTab] = useState<Tab>('acte');

  const tabs: { key: Tab; label: string; icon: React.ReactNode }[] = [
    {
      key: 'acte',
      label: 'Simuler un Acte',
      icon: <Stethoscope className="w-4 h-4" />,
    },
    {
      key: 'hospitalisation',
      label: 'Simuler une Hospitalisation',
      icon: <BedDouble className="w-4 h-4" />,
    },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 bg-amber-100 rounded-xl flex items-center justify-center">
            <Wrench className="w-5 h-5 text-amber-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Outils TNS</h1>
            <p className="text-sm text-gray-500">
              Simulateurs de prise en charge pour les actes medicaux et l&apos;hospitalisation
            </p>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="flex gap-6" aria-label="Tabs">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 pb-3 px-1 text-sm transition-colors ${
                activeTab === tab.key
                  ? 'border-b-2 border-amber-600 text-amber-600 font-semibold'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'acte' && <ActeSimulator />}
      {activeTab === 'hospitalisation' && <HospitalisationSimulator />}
    </div>
  );
}
