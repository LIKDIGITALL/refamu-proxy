'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import {
  Wrench,
  Stethoscope,
  Building2,
  Search,
  Loader2,
  Calculator,
  ChevronDown,
  Info,
  AlertTriangle,
} from 'lucide-react';
import { usePresta } from '../context';
import {
  dbSearch,
  getActe,
  getSejoursTypesPrestataire,
  getSejoursSalles,
  simulateSejour,
} from '@/lib/api';
import { formatAmount } from '../utils';
import type { Acte, Tarif } from '../types';

// ===== Helpers =====

// ===== Types for Séjour simulation =====

interface SejourTranche {
  label: string;
  jour_debut: number;
  jour_fin: number;
  tarif_unitaire: number;
  taux_prise_en_charge: number;
  nb_jours_appliques: number;
  sous_total: number;
  sous_total_sejour: number | null;
}

interface SejourDetailJour {
  jour: number;
  tranche: string;
  tarif_unitaire: number;
  tarif_jour_total: number;
  cumul: number;
  taux_prise_en_charge: number;
}

interface SejourResult {
  type_prestataire: string;
  salle: string;
  duree_sejour: number;
  tranches: SejourTranche[];
  detail_jours: SejourDetailJour[];
  total_sejour: number;
  total_pbr: number;
  base_calcul_remboursement: number;
  total_remboursable: number;
  part_patient: number;
  taux_moyen: number;
  message: string | null;
}

// ===== Simulateur d'Actes =====

interface SearchResult {
  code: string;
  label: string | null;
  category: string | null;
}

function SimulateurActes() {
  const { globalPrestataire } = usePresta();

  // Search
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const suggestionsRef = useRef<HTMLDivElement>(null);

  // Selected acte
  const [selectedActe, setSelectedActe] = useState<Acte | null>(null);
  const [loadingActe, setLoadingActe] = useState(false);

  // Inputs
  const [typePrestataire, setTypePrestataire] = useState('');
  const [prixPrestataire, setPrixPrestataire] = useState('');

  // Results
  const [result, setResult] = useState<{
    prixTotal: number;
    remboursement: number;
    partPatient: number;
    taux: number;
    pbr: number;
    message?: string;
  } | null>(null);

  // Close suggestions on outside click
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (suggestionsRef.current && !suggestionsRef.current.contains(e.target as Node)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  // Debounced search
  useEffect(() => {
    if (!searchQuery.trim() || searchQuery.length < 2) {
      setSearchResults([]);
      return;
    }
    const timeout = setTimeout(async () => {
      setSearching(true);
      try {
        const data = await dbSearch(searchQuery, 10) as { actes: SearchResult[] };
        if (data.actes) {
          setSearchResults(data.actes.map((a: SearchResult) => ({
            code: a.code,
            label: a.label,
            category: a.category,
          })));
          setShowSuggestions(true);
        }
      } catch (err) {
        console.error('Erreur recherche actes:', err);
      } finally {
        setSearching(false);
      }
    }, 300);
    return () => clearTimeout(timeout);
  }, [searchQuery]);

  // Helper: get tarif for a given prestataire type
  const getTarifForType = (acte: Acte, type: string): Tarif | null => {
    return acte.prices?.find((t) => {
      const providerType = t.provider_type || t.type_prestataire || t.level_reference;
      return providerType === type && t.active;
    }) || null;
  };

  // Select acte
  const selectActe = async (code: string) => {
    setShowSuggestions(false);
    setLoadingActe(true);
    setResult(null);
    try {
      const data = await getActe(code) as unknown as Acte;
      if (data && data.code) {
        setSelectedActe(data);
        setSearchQuery(data.label || data.code);
        const activeTarifs = data.prices?.filter((t) => t.active) || [];
        const types = activeTarifs
          .map((t) => t.provider_type || t.type_prestataire || t.level_reference)
          .filter((value): value is string => Boolean(value));
        let selectedType = '';
        if (globalPrestataire && types.includes(globalPrestataire)) {
          selectedType = globalPrestataire;
        } else if (types.length > 0) {
          selectedType = types[0]!;
        }
        setTypePrestataire(selectedType);
        if (selectedType) {
          const tarif = getTarifForType(data, selectedType);
          setPrixPrestataire(tarif?.base_price != null ? String(tarif.base_price) : '');
        }
      }
    } catch (err) {
      console.error('Erreur chargement acte:', err);
    } finally {
      setLoadingActe(false);
    }
  };

  // Calculate
  const calculate = useCallback(() => {
    if (!selectedActe || !typePrestataire) return;
    const tarif = getTarifForType(selectedActe, typePrestataire);
    if (!tarif) {
      setResult({
        prixTotal: 0,
        remboursement: 0,
        partPatient: 0,
        taux: 0,
        pbr: 0,
        message: 'Aucun tarif disponible pour ce type de prestataire',
      });
      return;
    }

    const pbr = tarif.base_price || 0;
    const tauxStr = tarif.rate || '80%';
    const taux = parseFloat(tauxStr.replace('%', '')) / 100;
    const prix = prixPrestataire ? parseFloat(prixPrestataire) : pbr;
    if (isNaN(prix) || prix <= 0) return;

    const baseCalcul = Math.min(prix, pbr);
    const remboursement = taux * baseCalcul;
    const partPatient = prix - remboursement;

    setResult({
      prixTotal: prix,
      remboursement: Math.round(remboursement),
      partPatient: Math.round(partPatient),
      taux: Math.round(taux * 100),
      pbr,
    });
  }, [selectedActe, typePrestataire, prixPrestataire]);

  // Auto-calculate
  useEffect(() => {
    if (!selectedActe || !typePrestataire) return;
    const timeout = setTimeout(() => calculate(), 300);
    return () => clearTimeout(timeout);
  }, [selectedActe, typePrestataire, prixPrestataire, calculate]);

  const activeTarifs = selectedActe?.prices?.filter((t) => t.active) || [];
  const availableTypes = activeTarifs
    .map((t) => t.provider_type || t.type_prestataire || t.level_reference)
    .filter((value): value is string => Boolean(value));

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* Left Panel: Input */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-5">
        <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2">
          <Search className="w-4 h-4 text-cnss-600" />
          Rechercher un acte
        </h3>

        {/* Search input */}
        <div className="relative" ref={suggestionsRef}>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setSelectedActe(null);
                setResult(null);
              }}
              placeholder="Ex: Radiographie, consultation..."
              className="w-full pl-10 pr-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
            />
            {(searching || loadingActe) && (
              <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 animate-spin text-gray-400" />
            )}
          </div>

          {/* Suggestions dropdown */}
          {showSuggestions && searchResults.length > 0 && (
            <div className="absolute z-10 mt-1 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-64 overflow-y-auto">
              {searchResults.map((a) => (
                <button
                  type="button"
                  key={a.code}
                  onClick={() => selectActe(a.code)}
                  className="w-full text-left px-4 py-2.5 hover:bg-gray-50 border-b border-gray-100 last:border-b-0"
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-mono text-xs text-cnss-600 mr-2">{a.code}</span>
                      <span className="text-sm text-gray-900">{a.label}</span>
                    </div>
                    {a.category && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 truncate max-w-[120px]">
                        {a.category}
                      </span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Selected acte display */}
        {selectedActe && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <Stethoscope className="w-4 h-4 text-cnss-600" />
                  <span className="font-semibold text-gray-900">{selectedActe.label}</span>
                </div>
                <span className="text-sm text-gray-500">Code: {selectedActe.code}</span>
              </div>
              {typePrestataire && (
                <span className="px-2.5 py-1 text-xs font-medium rounded-full bg-cnss-500 text-white">
                  {typePrestataire}
                </span>
              )}
            </div>
          </div>
        )}

        {/* Parameters */}
        {selectedActe && (
          <div className="bg-blue-50/50 border border-blue-100 rounded-lg p-4 space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Type d&apos;établissement
              </label>
              <select
                value={typePrestataire}
                onChange={(e) => {
                  const newType = e.target.value;
                  setTypePrestataire(newType);
                  setResult(null);
                  if (newType && selectedActe) {
                    const tarif = getTarifForType(selectedActe, newType);
                    setPrixPrestataire(tarif?.base_price != null ? String(tarif.base_price) : '');
                  } else {
                    setPrixPrestataire('');
                  }
                }}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Sélectionner...</option>
                {availableTypes.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Prix prestataire
              </label>
              <input
                type="number"
                value={prixPrestataire}
                onChange={(e) => {
                  setPrixPrestataire(e.target.value);
                  setResult(null);
                }}
                placeholder="Base de remboursement"
                min="0"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              />
              {typePrestataire && selectedActe && (() => {
                const tarif = getTarifForType(selectedActe, typePrestataire);
                return tarif?.base_price != null ? (
                  <p className="text-xs text-cnss-600 mt-1">
                    Base de remboursement (PBR) : {formatAmount(tarif.base_price)}
                  </p>
                ) : null;
              })()}
            </div>

            {typePrestataire && (
              <button
                type="button"
                onClick={calculate}
                className="w-full flex items-center justify-center gap-2 px-6 py-2.5 bg-cnss-500 text-white rounded-lg font-medium hover:bg-cnss-600 transition-colors"
              >
                <Calculator className="w-4 h-4" />
                Calculer le remboursement
              </button>
            )}
          </div>
        )}
      </div>

      {/* Right Panel: Result */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
        <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2 mb-5">
          <Calculator className="w-4 h-4 text-cnss-600" />
          Résultat
        </h3>

        {!result && !selectedActe && (
          <div className="flex flex-col items-center justify-center py-12 text-gray-400">
            <Stethoscope className="w-12 h-12 mb-3 text-gray-300" />
            <p className="text-sm">Recherchez et sélectionnez un acte pour simuler le remboursement</p>
          </div>
        )}

        {!result && selectedActe && (
          <div className="flex flex-col items-center justify-center py-12 text-gray-400">
            <Calculator className="w-12 h-12 mb-3 text-gray-300" />
            <p className="text-sm">Configurez les paramètres et cliquez sur Calculer</p>
          </div>
        )}

        {result && result.message && (
          <div className="flex items-center gap-3 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
            <AlertTriangle className="w-5 h-5 text-yellow-500 shrink-0" />
            <p className="text-sm text-yellow-800">{result.message}</p>
          </div>
        )}

        {result && !result.message && (
          <div className="space-y-4">
            {/* Acte info card */}
            <div className="bg-gray-50 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-semibold text-gray-900">{selectedActe?.label}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{selectedActe?.code}</p>
                </div>
                <span className="px-2.5 py-1 text-xs font-medium rounded-full bg-cnss-500 text-white">
                  {typePrestataire}
                </span>
              </div>
            </div>

            {/* Prix Prestataire */}
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-center justify-between">
              <span className="text-sm font-medium text-blue-700">Prix Prestataire</span>
              <span className="text-xl font-bold text-blue-800">{formatAmount(result.prixTotal)}</span>
            </div>

            {/* Prise en charge AMU */}
            <div className="bg-green-50 border border-green-200 rounded-lg p-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-green-700">Prise en charge AMU</span>
                <span className="text-xs px-1.5 py-0.5 rounded-full bg-green-200 text-green-800 font-medium">
                  {result.taux}%
                </span>
              </div>
              <span className="text-xl font-bold text-green-800">{formatAmount(result.remboursement)}</span>
            </div>

            {/* Montant à payer */}
            <div className="bg-orange-50 border border-orange-200 rounded-lg p-4 flex items-center justify-between">
              <span className="text-sm font-medium text-orange-700">Montant à payer</span>
              <span className="text-2xl font-bold text-orange-800">{formatAmount(result.partPatient)}</span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ===== Simulateur de Séjour Hospitalier =====

function SimulateurSejour() {
  const { globalPrestataire } = usePresta();

  // Options
  const [typesPrestataires, setTypesPrestataires] = useState<string[]>([]);
  const [salles, setSalles] = useState<string[]>([]);

  // Inputs
  const [typePrestataire, setTypePrestataire] = useState('');
  const [salle, setSalle] = useState('');
  const [dureeSejour, setDureeSejour] = useState(5);
  const [prixJournalier, setPrixJournalier] = useState('');

  // Loading & results
  const [calculating, setCalculating] = useState(false);
  const [resultSejour, setResultSejour] = useState<SejourResult | null>(null);
  const [showDayDetail, setShowDayDetail] = useState(false);

  // Load options
  useEffect(() => {
    getSejoursTypesPrestataire().then(setTypesPrestataires).catch(() => {});
    getSejoursSalles().then(setSalles).catch(() => {});
  }, []);

  // Pre-fill prestataire from global
  useEffect(() => {
    if (globalPrestataire && typesPrestataires.includes(globalPrestataire)) {
      setTypePrestataire(globalPrestataire);
    }
  }, [globalPrestataire, typesPrestataires]);

  // Calculate via API
  const calculate = useCallback(async () => {
    if (!typePrestataire || !salle || dureeSejour < 1) return;

    setCalculating(true);
    try {
      const params: Record<string, string | number> = {
        type_prestataire: typePrestataire,
        salle,
        duree_sejour: dureeSejour,
      };
      if (prixJournalier) params.prix_journalier = prixJournalier;

      const data = await simulateSejour(params) as unknown as SejourResult;
      setResultSejour(data);
    } catch (err) {
      console.error('Erreur simulation hospitalisation:', err);
    } finally {
      setCalculating(false);
    }
  }, [typePrestataire, salle, dureeSejour, prixJournalier]);

  // Debounced auto-calculation
  useEffect(() => {
    if (!typePrestataire || !salle) return;
    const timeout = setTimeout(() => calculate(), 500);
    return () => clearTimeout(timeout);
  }, [typePrestataire, salle, dureeSejour, prixJournalier, calculate]);

  return (
    <div className="space-y-6">
      {/* Three-column layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Panel: Parameters */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2 mb-5">
            <Calculator className="w-4 h-4 text-cnss-600" />
            Paramètres
          </h3>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Type d&apos;établissement
              </label>
              <select
                value={typePrestataire}
                onChange={(e) => {
                  setTypePrestataire(e.target.value);
                  setResultSejour(null);
                }}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Sélectionner...</option>
                {typesPrestataires.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Type de chambre
              </label>
              <select
                value={salle}
                onChange={(e) => {
                  setSalle(e.target.value);
                  setResultSejour(null);
                }}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Sélectionner...</option>
                {salles.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Durée du séjour (jours)
              </label>
              <input
                type="number"
                value={dureeSejour}
                onChange={(e) => {
                  setDureeSejour(Math.max(1, Math.min(365, parseInt(e.target.value) || 1)));
                  setResultSejour(null);
                }}
                min="1"
                max="365"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Prix journalier prestataire (optionnel)
              </label>
              <input
                type="number"
                value={prixJournalier}
                onChange={(e) => {
                  setPrixJournalier(e.target.value);
                  setResultSejour(null);
                }}
                placeholder="Laisser vide = PBR"
                min="0"
                step="100"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              />
              <p className="text-xs text-gray-500 mt-1">
                Prix/jour facturé par l&apos;établissement (si différent du PBR)
              </p>
            </div>

            {typePrestataire && salle && (
              <button
                type="button"
                onClick={calculate}
                disabled={calculating}
                className="w-full flex items-center justify-center gap-2 px-6 py-2.5 bg-cnss-500 text-white rounded-lg font-medium hover:bg-cnss-600 transition-colors disabled:opacity-50"
              >
                {calculating ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Calculator className="w-4 h-4" />
                )}
                Calculer
              </button>
            )}
          </div>
        </div>

        {/* Middle Panel: Summary */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2 mb-5">
            <Building2 className="w-4 h-4 text-cnss-600" />
            Résumé
          </h3>

          {!resultSejour ? (
            <div className="flex flex-col items-center justify-center py-12 text-gray-400">
              <Building2 className="w-12 h-12 mb-3 text-gray-300" />
              <p className="text-sm text-center">
                Configurez les paramètres pour voir le résumé du séjour
              </p>
            </div>
          ) : resultSejour.message ? (
            <div className="flex items-center gap-3 p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
              <AlertTriangle className="w-5 h-5 text-yellow-500 shrink-0" />
              <p className="text-sm text-yellow-800">{resultSejour.message}</p>
            </div>
          ) : (
            <div className="space-y-4">
              {/* Total cost header */}
              <div className="bg-gradient-to-r from-cnss-700 to-cnss-500 rounded-lg p-5 text-center text-white">
                <p className="text-xs uppercase tracking-wider opacity-80 mb-1">
                  Coût total du séjour
                </p>
                <p className="text-3xl font-bold">
                  {formatAmount(resultSejour.total_sejour)}
                </p>
                <p className="text-xs opacity-70 mt-1">
                  {dureeSejour} jour{dureeSejour > 1 ? 's' : ''}
                </p>
              </div>

              {/* Info boxes */}
              <div className="grid grid-cols-2 gap-3">
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-500">Établissement</p>
                  <p className="text-sm font-semibold text-cnss-600 mt-0.5">
                    {typePrestataire}
                  </p>
                </div>
                <div className="bg-gray-50 rounded-lg p-3">
                  <p className="text-xs text-gray-500">Chambre</p>
                  <p className="text-sm font-semibold text-gray-900 mt-0.5">
                    {salle}
                  </p>
                </div>
              </div>

              {/* Reimbursement box */}
              <div className="bg-green-50 border border-green-200 rounded-lg p-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-green-700">Prix Base Remboursement (PBR)</span>
                  <span className="font-medium text-green-800">
                    {formatAmount(resultSejour.total_pbr)}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-green-700">Base de calcul</span>
                  <span className="font-medium text-green-800">
                    {formatAmount(resultSejour.base_calcul_remboursement)}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-green-700">Taux moyen prise en charge</span>
                  <span className="font-bold text-green-800">
                    {(resultSejour.taux_moyen ?? 0).toFixed(2)}%
                  </span>
                </div>
                <div className="border-t border-green-300 pt-2 flex justify-between">
                  <span className="text-sm font-semibold text-green-800">Montant remboursé</span>
                  <span className="text-lg font-bold text-green-800">
                    {formatAmount(resultSejour.total_remboursable)}
                  </span>
                </div>
              </div>

              {/* Ticket moderateur */}
              <div className="bg-orange-50 border border-orange-200 rounded-lg p-4">
                <p className="text-xs text-orange-600 uppercase tracking-wider mb-1">
                  Ticket modérateur (part patient)
                </p>
                <p className="text-2xl font-bold text-orange-800">
                  {formatAmount(resultSejour.part_patient)}
                </p>
                <p className="text-xs text-orange-600 mt-1">
                  {formatAmount(resultSejour.total_sejour)} - {formatAmount(resultSejour.total_remboursable)} = {formatAmount(resultSejour.part_patient)}
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Right Panel: Tranche Detail */}
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6">
          <h3 className="text-base font-semibold text-gray-800 flex items-center gap-2 mb-5">
            <Info className="w-4 h-4 text-cnss-600" />
            Détail par tranche
          </h3>

          {!resultSejour ? (
            <div className="flex flex-col items-center justify-center py-12 text-gray-400">
              <Info className="w-12 h-12 mb-3 text-gray-300" />
              <p className="text-sm text-center">
                Les tranches tarifaires apparaîtront ici
              </p>
            </div>
          ) : !resultSejour.tranches || resultSejour.tranches.length === 0 ? (
            <p className="text-sm text-gray-500 text-center py-8">Aucune tranche tarifaire</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="py-2 text-left font-medium text-gray-600">Tranche</th>
                    <th className="py-2 text-right font-medium text-gray-600">PBR/jour</th>
                    <th className="py-2 text-right font-medium text-gray-600">Jours</th>
                    <th className="py-2 text-right font-medium text-gray-600">Sous-total</th>
                    {prixJournalier && (
                      <th className="py-2 text-right font-medium text-gray-600">Coût</th>
                    )}
                  </tr>
                </thead>
                <tbody>
                  {resultSejour.tranches.map((tr) => (
                    <tr key={tr.label} className="border-b border-gray-100">
                      <td className="py-2">
                        <span className="inline-block px-2 py-0.5 rounded text-xs font-medium bg-cnss-50 text-cnss-700">
                          {tr.label}
                        </span>
                      </td>
                      <td className="py-2 text-right text-gray-900">
                        {formatAmount(tr.tarif_unitaire)}
                      </td>
                      <td className="py-2 text-right text-gray-900">{tr.nb_jours_appliques}</td>
                      <td className="py-2 text-right font-medium text-gray-900">
                        {formatAmount(tr.sous_total)}
                      </td>
                      {prixJournalier && tr.sous_total_sejour !== null && (
                        <td className="py-2 text-right font-medium text-orange-700">
                          {formatAmount(tr.sous_total_sejour)}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="border-t-2 border-gray-300 bg-gray-50">
                    <td className="py-2 font-semibold text-gray-900">Total</td>
                    <td className="py-2"></td>
                    <td className="py-2 text-right font-semibold text-gray-900">{dureeSejour}</td>
                    <td className="py-2 text-right font-bold text-gray-900">
                      {formatAmount(resultSejour.total_pbr)}
                    </td>
                    {prixJournalier && (
                      <td className="py-2 text-right font-bold text-orange-700">
                        {formatAmount(resultSejour.total_sejour)}
                      </td>
                    )}
                  </tr>
                </tfoot>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Day-by-day detail (expandable) */}
      {resultSejour && resultSejour.detail_jours && resultSejour.detail_jours.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <button
            type="button"
            onClick={() => setShowDayDetail(!showDayDetail)}
            className="w-full flex items-center justify-between px-6 py-4 hover:bg-gray-50 transition-colors"
          >
            <span className="text-sm font-semibold text-gray-700">
              Détail jour par jour
            </span>
            <ChevronDown
              className={`w-5 h-5 text-gray-500 transition-transform duration-200 ${
                showDayDetail ? 'rotate-180' : ''
              }`}
            />
          </button>

          {showDayDetail && (
            <div className="border-t border-gray-200 overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Jour</th>
                    <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase">Tranche</th>
                    <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Tarif/jour</th>
                    <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Total jour</th>
                    <th className="px-4 py-2 text-right text-xs font-medium text-gray-500 uppercase">Cumul</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {resultSejour.detail_jours.map((j) => (
                    <tr key={j.jour} className={j.jour % 2 === 0 ? 'bg-gray-50' : ''}>
                      <td className="px-4 py-2 text-sm text-gray-900">Jour {j.jour}</td>
                      <td className="px-4 py-2 text-sm">
                        <span className="inline-block px-2 py-0.5 rounded text-xs font-medium bg-cnss-50 text-cnss-700">
                          {j.tranche}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-sm text-right text-gray-900">
                        {formatAmount(j.tarif_unitaire)}
                      </td>
                      <td className="px-4 py-2 text-sm text-right text-gray-900">
                        {formatAmount(j.tarif_jour_total)}
                      </td>
                      <td className="px-4 py-2 text-sm text-right font-bold text-cnss-600">
                        {formatAmount(j.cumul)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

// ===== Main Outils Page =====

export default function OutilsPage() {
  const [activeTab, setActiveTab] = useState<'actes' | 'sejour'>('actes');

  const tabs = [
    { id: 'actes' as const, label: "Simulateur d'actes", icon: Stethoscope },
    { id: 'sejour' as const, label: 'Simulateur de séjour hospitalier', icon: Building2 },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Wrench className="w-6 h-6 text-cnss-600" />
          Outils
        </h2>
        <p className="text-gray-600 mt-1">
          Simulateurs de remboursement pour actes médicaux et séjours hospitaliers
        </p>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-6 border-b border-gray-200">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          return (
            <button
              type="button"
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors -mb-px ${
                activeTab === tab.id
                  ? 'border-cnss-500 text-cnss-700'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <Icon className="w-4 h-4" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {activeTab === 'actes' ? <SimulateurActes /> : <SimulateurSejour />}
    </div>
  );
}
