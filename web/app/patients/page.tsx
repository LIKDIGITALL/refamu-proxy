'use client';

import { useState, useEffect, useCallback, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  Users,
  X,
  CheckCircle2,
  XCircle,
  User,
  Phone,
  Mail,
  MapPin,
  BarChart3,
} from 'lucide-react';
import { getPatients, getPatientsCardTypes, getPatientsStats } from '@/lib/api';
import { useMode } from '../context';
import type { PaginatedResponse } from '../types';

/* ------------------------------------------------------------------ */
/* Types                                                               */
/* ------------------------------------------------------------------ */

interface Patient {
  id: number;
  amu_number: string;
  first_name: string;
  last_name: string;
  full_name: string | null;
  birth_date: string | null;
  birth_place: string | null;
  sex: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  region: string | null;
  prefecture: string | null;
  commune: string | null;
  ville: string | null;
  quartier: string | null;
  regime: string;
  is_tns: boolean;
  card_number: string | null;
  card_type: string | null;
  insurance_number: string | null;
  employer_number: string | null;
  employer_name: string | null;
  main_insured_name: string | null;
  main_insured_card_number: string | null;
  relation: string | null;
  active: boolean;
  is_deceased: boolean;
  is_compliant: boolean;
  eligibility_state: string | null;
  eligibility_block_reason: string | null;
  eligibility_reason: string | null;
  eligibility_checked_at: string | null;
  deactivation_reason: string | null;
  subscription_status: string | null;
  subscription_end_date: string | null;
  supplementary_status: string | null;
  main_insured_subscription_status: string | null;
  main_insured_subscription_end_date: string | null;
  main_insured_supplementary_status: string | null;
}

/* ------------------------------------------------------------------ */
/* Card Type Badge                                                     */
/* ------------------------------------------------------------------ */

function CardTypeBadge({ type }: { type: string | null }) {
  if (!type) return <span className="text-gray-400">-</span>;
  const map: Record<string, { label: string; cls: string }> = {
    P: { label: 'Principal', cls: 'bg-blue-50 text-blue-700' },
    A: { label: 'Ayant droit', cls: 'bg-purple-50 text-purple-700' },
    O: { label: 'Autre', cls: 'bg-gray-100 text-gray-600' },
  };
  const info = map[type] || { label: type, cls: 'bg-gray-100 text-gray-600' };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${info.cls}`}>
      {info.label}
    </span>
  );
}

/* ------------------------------------------------------------------ */
/* Detail Modal                                                        */
/* ------------------------------------------------------------------ */

function PatientDetailModal({
  patient,
  onClose,
}: {
  patient: Patient;
  onClose: () => void;
}) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const isTns = patient.regime === 'tns';
  const geoParts = [
    patient.region,
    patient.prefecture,
    patient.commune,
    patient.ville,
    patient.quartier,
  ].filter(Boolean);
  const eligibilityRows = [
    ['Eligibilite', patient.eligibility_state],
    ['Cotisation', patient.subscription_status],
    ['Fin droits', patient.subscription_end_date],
    ['Complementaire', patient.supplementary_status],
    ['Motif', patient.eligibility_block_reason || patient.eligibility_reason || patient.deactivation_reason],
  ].filter(([, value]) => Boolean(value));

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" onClick={onClose}>
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" />
      <div
        className="relative bg-white rounded-2xl shadow-2xl max-w-xl w-full max-h-[90vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header with colored banner */}
        <div className={`${isTns ? 'bg-gradient-to-r from-tns-600 to-tns-500' : 'bg-gradient-to-r from-cnss-600 to-cnss-500'} px-6 py-5 rounded-t-2xl relative flex items-center gap-5`}>
          {/* Left: infos */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2">
              <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${isTns ? 'bg-tns-700/50 text-white' : 'bg-cnss-700/50 text-white'}`}>
                {patient.regime.toUpperCase()}
              </span>
              <CardTypeBadge type={patient.card_type} />
              {patient.active ? (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-white/20 text-white">
                  <CheckCircle2 className="w-3 h-3" /> Actif
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-red-500/30 text-white">
                  <XCircle className="w-3 h-3" /> Inactif
                </span>
              )}
            </div>
            <h3 className="text-xl font-bold text-white truncate">{patient.last_name} {patient.first_name}</h3>
            <p className="text-white/50 text-xs font-mono mt-1">{patient.amu_number}</p>
          </div>

          {/* Right: photo */}
          <div className={`w-20 h-24 rounded-xl border-2 border-white/30 shadow-lg flex items-center justify-center shrink-0 ${patient.sex === 'F' ? 'bg-pink-50' : 'bg-blue-50'}`}>
            {patient.sex === 'F' ? (
              <svg className="w-10 h-10 text-pink-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="12" cy="8" r="5" />
                <path d="M12 13v7" />
                <path d="M9 18h6" />
              </svg>
            ) : (
              <svg className="w-10 h-10 text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <circle cx="10" cy="14" r="5" />
                <path d="M19 5l-5.4 5.4" />
                <path d="M15 5h4v4" />
              </svg>
            )}
          </div>

          {/* Close button */}
          <button type="button" title="Fermer" onClick={onClose} className="absolute top-3 right-3 p-1.5 hover:bg-white/20 rounded-lg text-white/80 hover:text-white transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Details sections */}
        <div className="px-6 pb-6 space-y-4">
          {/* Etat civil */}
          <div className="bg-gray-50 rounded-xl p-4">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">&Eacute;tat civil</p>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <p className="text-[10px] text-gray-400 uppercase">Sexe</p>
                <p className="text-sm font-medium text-gray-900">{patient.sex === 'F' ? 'Femme' : patient.sex === 'M' ? 'Homme' : '-'}</p>
              </div>
              <div>
                <p className="text-[10px] text-gray-400 uppercase">N&eacute;(e) le</p>
                <p className="text-sm font-medium text-gray-900">{patient.birth_date || '-'}</p>
              </div>
              <div>
                <p className="text-[10px] text-gray-400 uppercase">Lieu</p>
                <p className="text-sm font-medium text-gray-900">{patient.birth_place || '-'}</p>
              </div>
            </div>
          </div>

          {/* Contact */}
          {(patient.phone || patient.email || patient.address) && (
            <div className="bg-gray-50 rounded-xl p-4">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Contact</p>
              <div className="space-y-2">
                {patient.phone && (
                  <div className="flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-green-100 flex items-center justify-center shrink-0">
                      <Phone className="w-3.5 h-3.5 text-green-600" />
                    </div>
                    <a href={`tel:${patient.phone}`} className="text-sm text-gray-900 hover:underline">{patient.phone}</a>
                  </div>
                )}
                {patient.email && (
                  <div className="flex items-center gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-blue-100 flex items-center justify-center shrink-0">
                      <Mail className="w-3.5 h-3.5 text-blue-600" />
                    </div>
                    <a href={`mailto:${patient.email}`} className="text-sm text-gray-900 hover:underline">{patient.email}</a>
                  </div>
                )}
                {patient.address && (
                  <div className="flex items-start gap-2.5">
                    <div className="w-7 h-7 rounded-lg bg-gray-200 flex items-center justify-center shrink-0 mt-0.5">
                      <User className="w-3.5 h-3.5 text-gray-500" />
                    </div>
                    <p className="text-sm text-gray-900">{patient.address}</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {geoParts.length > 0 && (
            <div className="bg-gray-50 rounded-xl p-4">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Localisation</p>
              <div className="flex items-start gap-2.5">
                <div className="w-7 h-7 rounded-lg bg-emerald-100 flex items-center justify-center shrink-0 mt-0.5">
                  <MapPin className="w-3.5 h-3.5 text-emerald-600" />
                </div>
                <p className="text-sm text-gray-900">{geoParts.join(' / ')}</p>
              </div>
            </div>
          )}

          {isTns && eligibilityRows.length > 0 && (
            <div className="bg-gray-50 rounded-xl p-4">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Eligibilite TNS</p>
              <div className="grid grid-cols-2 gap-3">
                {eligibilityRows.map(([label, value]) => (
                  <div key={label || ''}>
                    <p className="text-[10px] text-gray-400 uppercase">{label}</p>
                    <p className="text-sm font-medium text-gray-900">{value}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Assurance */}
          <div className="bg-gray-50 rounded-xl p-4">
            <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Assurance</p>
            <div className="grid grid-cols-2 gap-3">
              {patient.insurance_number && (
                <div>
                  <p className="text-[10px] text-gray-400 uppercase">N&deg; Assurance</p>
                  <p className="text-sm font-mono font-medium text-gray-900">{patient.insurance_number}</p>
                </div>
              )}
              {patient.card_number && (
                <div>
                  <p className="text-[10px] text-gray-400 uppercase">N&deg; Carte</p>
                  <p className="text-sm font-mono font-medium text-gray-900">{patient.card_number}</p>
                </div>
              )}
            </div>
          </div>

          {/* Assure principal */}
          {patient.main_insured_name && (
            <div className="bg-gray-50 rounded-xl p-4">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Assur&eacute; principal</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <p className="text-[10px] text-gray-400 uppercase">Nom</p>
                  <p className="text-sm font-medium text-gray-900">{patient.main_insured_name}</p>
                </div>
                {patient.main_insured_card_number && (
                  <div>
                    <p className="text-[10px] text-gray-400 uppercase">N&deg; Carte</p>
                    <p className="text-sm font-mono font-medium text-gray-900">{patient.main_insured_card_number}</p>
                  </div>
                )}
                {patient.relation && (
                  <div>
                    <p className="text-[10px] text-gray-400 uppercase">Lien</p>
                    <p className="text-sm font-medium text-gray-900">{patient.relation}</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Employeur (CNSS) */}
          {!isTns && (patient.employer_name || patient.employer_number) && (
            <div className="bg-gray-50 rounded-xl p-4">
              <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Employeur</p>
              <div className="grid grid-cols-2 gap-3">
                {patient.employer_name && (
                  <div>
                    <p className="text-[10px] text-gray-400 uppercase">Nom</p>
                    <p className="text-sm font-medium text-gray-900">{patient.employer_name}</p>
                  </div>
                )}
                {patient.employer_number && (
                  <div>
                    <p className="text-[10px] text-gray-400 uppercase">N&deg; Employeur</p>
                    <p className="text-sm font-mono font-medium text-gray-900">{patient.employer_number}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Stats Cards — loads async, never blocks the table                   */
/* ------------------------------------------------------------------ */

interface PatientStats {
  total: number;
  principaux: number;
  ayants_droit: number;
  by_sex: Record<string, number>;
  by_age: Record<string, number>;
}

function StatCard({
  label,
  value,
  sub,
  accentClass,
}: {
  label: string;
  value: number | null;
  sub?: string;
  accentClass: string;
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
      <p className="text-xs text-gray-500 uppercase font-medium mb-1">{label}</p>
      {value === null ? (
        <div className="flex items-center gap-2">
          <Loader2 className={`w-4 h-4 animate-spin ${accentClass}`} />
          <span className="text-sm text-gray-400">Chargement...</span>
        </div>
      ) : (
        <>
          <p className={`text-2xl font-bold tabular-nums ${accentClass}`}>
            {value.toLocaleString('fr-FR')}
          </p>
          {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
        </>
      )}
    </div>
  );
}

function StatsSection({ regime }: { regime: 'cnss' | 'tns' }) {
  const [stats, setStats] = useState<PatientStats | null>(null);
  const isTns = regime === 'tns';
  const accent = isTns ? 'text-tns-600' : 'text-cnss-600';
  const borderColor = isTns ? 'border-tns-600' : 'border-cnss-600';
  const bgLight = isTns ? 'bg-tns-50' : 'bg-cnss-50';

  useEffect(() => {
    getPatientsStats(regime)
      .then((d) => setStats(d as PatientStats))
      .catch(() => {});
  }, [regime]);

  const cards = [
    { label: 'Total assures', value: stats?.total ?? null },
    { label: 'Principaux', value: stats?.principaux ?? null },
    { label: 'Ayants droit', value: stats?.ayants_droit ?? null },
    { label: 'Hommes', value: stats ? (stats.by_sex['M'] || 0) : null },
    { label: 'Femmes', value: stats ? (stats.by_sex['F'] || 0) : null },
    { label: '0 - 6 mois', value: stats?.by_age['0-6mois'] ?? null },
    { label: '6 mois - 21 ans', value: stats?.by_age['6mois-21ans'] ?? null },
    { label: '21 - 26 ans', value: stats?.by_age['21-26ans'] ?? null },
    { label: '26 ans et +', value: stats?.by_age['26ans+'] ?? null },
  ];

  return (
    <div className={`rounded-xl border ${borderColor} overflow-hidden`}>
      <div className={`flex items-center gap-2 px-4 py-2.5 ${bgLight}`}>
        <BarChart3 className={`w-4 h-4 ${accent}`} />
        <h3 className={`text-sm font-bold ${isTns ? 'text-tns-700' : 'text-cnss-700'}`}>
          Statistiques {isTns ? 'TNS' : 'CNSS'}
        </h3>
        {!stats && <Loader2 className={`w-3.5 h-3.5 animate-spin ${accent} ml-auto`} />}
      </div>
      <div className="overflow-x-auto scrollbar-thin">
        <div className="flex gap-3 p-4 min-w-max">
          {cards.map((c) => (
            <div key={c.label} className="w-40 shrink-0">
              <StatCard label={c.label} value={c.value} sub={c.sub} accentClass={accent} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Regime Section — one independent list per regime                    */
/* ------------------------------------------------------------------ */

function RegimeSection({
  regime,
  cardTypes,
  onSelectPatient,
  standalone = false,
}: {
  regime: 'cnss' | 'tns';
  cardTypes: string[];
  onSelectPatient: (p: Patient) => void;
  standalone?: boolean;
}) {
  const isTns = regime === 'tns';
  const label = isTns ? 'TNS' : 'CNSS';
  const borderColor = isTns ? 'border-tns-600' : 'border-cnss-600';
  const textColor = isTns ? 'text-tns-600' : 'text-cnss-600';
  const bgLight = isTns ? 'bg-tns-50' : 'bg-cnss-50';
  const ringColor = isTns ? 'focus:ring-tns-500' : 'focus:ring-cnss-500';

  const [data, setData] = useState<PaginatedResponse<Patient> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [cardType, setCardType] = useState('');
  const [activeFilter, setActiveFilter] = useState('');
  const [page, setPage] = useState(1);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20, regime };
      if (search) params.search = search;
      if (cardType) params.card_type = cardType;
      if (activeFilter) params.active = activeFilter;
      const result = await getPatients(params);
      setData(result as unknown as PaginatedResponse<Patient>);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, regime, cardType, activeFilter]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Debounced search
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || cardType || activeFilter;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setCardType('');
    setActiveFilter('');
    setPage(1);
  };

  return (
    <div>
      {/* Section Header — hidden when standalone (page title already shows it) */}
      {!standalone && (
        <div className={`flex items-center gap-3 px-4 py-3 ${bgLight} rounded-t-xl border-l-4 ${borderColor}`}>
          <Users className={`w-5 h-5 ${textColor}`} />
          <div>
            <h3 className={`text-lg font-bold ${isTns ? 'text-tns-700' : 'text-cnss-700'}`}>
              Patients {label}
            </h3>
            <p className="text-sm text-gray-500">
              {data ? `${data.total.toLocaleString('fr-FR')} patients` : 'Chargement...'}
            </p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className={`bg-white border border-gray-200 p-4 ${standalone ? 'rounded-t-xl' : 'border-t-0'}`}>
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="search"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Rechercher par N AMU, nom ou prenom..."
              className={`w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 ${ringColor}`}
            />
          </div>

          <select
            title="Filtrer par type de carte"
            value={cardType}
            onChange={(e) => { setCardType(e.target.value); setPage(1); }}
            className={`border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 ${ringColor} bg-white`}
          >
            <option value="">Tous les types</option>
            {cardTypes.map((t) => (
              <option key={t} value={t}>
                {t === 'P' ? 'Principal' : t === 'A' ? 'Ayant droit' : t}
              </option>
            ))}
          </select>

          <select
            title="Filtrer par statut"
            value={activeFilter}
            onChange={(e) => { setActiveFilter(e.target.value); setPage(1); }}
            className={`border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 ${ringColor} bg-white`}
          >
            <option value="">Tous</option>
            <option value="true">Actifs</option>
            <option value="false">Inactifs</option>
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
      </div>

      {/* Table */}
      <div className="bg-white rounded-b-xl border border-t-0 border-gray-200 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className={`w-7 h-7 animate-spin ${textColor}`} />
          </div>
        ) : data && data.items.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">N AMU</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Nom</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Prenom</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">Type carte</th>
                  <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Assure principal</th>
                  {!isTns && <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden xl:table-cell">Employeur</th>}
                  <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Actif</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {data.items.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => onSelectPatient(p)}
                    className="hover:bg-gray-50 cursor-pointer transition-colors"
                  >
                    <td className={`px-4 py-3 text-sm font-mono ${textColor} font-medium whitespace-nowrap`}>
                      {p.amu_number}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-900 font-medium">{p.last_name}</td>
                    <td className="px-4 py-3 text-sm text-gray-900">{p.first_name}</td>
                    <td className="px-4 py-3 hidden md:table-cell">
                      <CardTypeBadge type={p.card_type} />
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-500 hidden lg:table-cell">
                      {p.main_insured_name
                        ? <>{p.main_insured_name}{p.main_insured_card_number && <span className="block text-xs font-mono text-gray-400">{p.main_insured_card_number}</span>}</>
                        : '-'}
                    </td>
                    {!isTns && (
                      <td className="px-4 py-3 text-sm text-gray-500 hidden xl:table-cell">
                        {p.employer_name || '-'}
                      </td>
                    )}
                    <td className="px-4 py-3 text-center">
                      {p.active ? (
                        <CheckCircle2 className="w-4 h-4 text-green-500 mx-auto" />
                      ) : (
                        <XCircle className="w-4 h-4 text-red-400 mx-auto" />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-center py-12 text-gray-500">
            <Users className="w-10 h-10 mx-auto mb-3 text-gray-300" />
            <p className="text-sm font-medium">Aucun patient trouve</p>
          </div>
        )}

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-200">
            <p className="text-sm text-gray-500">
              Page {data.page} sur {data.total_pages} ({data.total.toLocaleString('fr-FR')} resultats)
            </p>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page <= 1}
                className="flex items-center gap-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <ChevronLeft className="w-4 h-4" />
                Prec.
              </button>
              <button
                type="button"
                onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                disabled={page >= data.total_pages}
                className="flex items-center gap-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Suiv.
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Main Page                                                           */
/* ------------------------------------------------------------------ */

function PatientsPageContent() {
  const searchParams = useSearchParams();
  const { mode } = useMode();
  const regimeParam = searchParams.get('regime') || mode; // fallback to current app mode
  const showCnss = regimeParam === 'cnss';
  const showTns = regimeParam === 'tns';
  const isTnsOnly = regimeParam === 'tns';

  const [cardTypes, setCardTypes] = useState<string[]>([]);
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);

  useEffect(() => {
    getPatientsCardTypes().then(setCardTypes).catch(() => {});
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-8">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Users className={`w-6 h-6 ${isTnsOnly ? 'text-tns-600' : 'text-cnss-600'}`} />
          {isTnsOnly ? 'Patients TNS' : showCnss && !showTns ? 'Patients CNSS' : 'Patients AMU'}
        </h2>
        <p className="text-gray-600 mt-1">
          {isTnsOnly
            ? 'Repertoire des patients Travailleurs Non Salaries'
            : showCnss && !showTns
              ? 'Repertoire des patients CNSS'
              : 'Repertoire des patients par regime'}
        </p>
      </div>

      {/* Statistiques — top section, loads async */}
      <div className="mb-8 space-y-4">
        {showCnss && <StatsSection regime="cnss" />}
        {showTns && <StatsSection regime="tns" />}
      </div>

      {/* Patient lists */}
      <div className="space-y-10">
        {showCnss && <RegimeSection regime="cnss" cardTypes={cardTypes} onSelectPatient={setSelectedPatient} standalone={showCnss !== showTns} />}
        {showTns && <RegimeSection regime="tns" cardTypes={cardTypes} onSelectPatient={setSelectedPatient} standalone={showCnss !== showTns} />}
      </div>

      {/* Detail Modal */}
      {selectedPatient && (
        <PatientDetailModal
          patient={selectedPatient}
          onClose={() => setSelectedPatient(null)}
        />
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Export with Suspense boundary                                        */
/* ------------------------------------------------------------------ */

export default function PatientsPage() {
  return (
    <Suspense fallback={
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex items-center justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
        </div>
      </div>
    }>
      <PatientsPageContent />
    </Suspense>
  );
}
