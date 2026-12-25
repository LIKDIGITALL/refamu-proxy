'use client';

import { useState, useEffect, useMemo } from 'react';
import {
  Loader2,
  BedDouble,
  Snowflake,
  Fan,
  Users,
  Eye,
  HeartPulse,
  Building2,
  ChevronDown,
} from 'lucide-react';
import { getSejours, getSejoursSalles } from '@/lib/api';
import { formatAmount } from '../utils';
import { usePresta } from '../context';
import type { SejourHospitalier } from '../types';

/* ------------------------------------------------------------------ */
/* Room type config — icon, colors per salle_hospitalisation           */
/* ------------------------------------------------------------------ */

const salleConfig: Record<string, { label: string; icon: typeof BedDouble; color: string; tabColor: string }> = {
  'Cabine climatisée avec 1 lit': {
    label: 'Cabine climatisée · 1 lit',
    icon: Snowflake,
    color: 'bg-sky-50 border-sky-200',
    tabColor: 'border-sky-500 text-sky-700',
  },
  'Cabine Climatisée avec 2 lits': {
    label: 'Cabine climatisée · 2 lits',
    icon: Snowflake,
    color: 'bg-sky-50 border-sky-200',
    tabColor: 'border-sky-500 text-sky-700',
  },
  'Cabine ventillée avec 1 lit': {
    label: 'Cabine ventilée · 1 lit',
    icon: Fan,
    color: 'bg-blue-50 border-blue-200',
    tabColor: 'border-blue-500 text-blue-700',
  },
  'Cabine ventillée avec 2 lits': {
    label: 'Cabine ventilée · 2 lits',
    icon: Fan,
    color: 'bg-blue-50 border-blue-200',
    tabColor: 'border-blue-500 text-blue-700',
  },
  'Salle commune 3 à 6 lits': {
    label: 'Salle commune · 3 à 6 lits',
    icon: Users,
    color: 'bg-green-50 border-green-200',
    tabColor: 'border-green-500 text-green-700',
  },
  'Salle commune 7 à 9 lits': {
    label: 'Salle commune · 7 à 9 lits',
    icon: Users,
    color: 'bg-green-50 border-green-200',
    tabColor: 'border-green-500 text-green-700',
  },
  'Salle commune 10 à 12 lits': {
    label: 'Salle commune · 10 à 12 lits',
    icon: Users,
    color: 'bg-green-50 border-green-200',
    tabColor: 'border-green-500 text-green-700',
  },
  "Salle d'observation": {
    label: "Salle d'observation",
    icon: Eye,
    color: 'bg-orange-50 border-orange-200',
    tabColor: 'border-orange-500 text-orange-700',
  },
  'Réanimation': {
    label: 'Réanimation',
    icon: HeartPulse,
    color: 'bg-red-50 border-red-200',
    tabColor: 'border-red-500 text-red-700',
  },
  'LA REA POLYVALENTE DU CHU SO': {
    label: 'Réanimation polyvalente',
    icon: HeartPulse,
    color: 'bg-rose-50 border-rose-200',
    tabColor: 'border-rose-500 text-rose-700',
  },
};

/* ------------------------------------------------------------------ */
/* Data grouping: salle → periods × providers grid                     */
/* ------------------------------------------------------------------ */

interface PeriodRow {
  label: string;
  jourDebut: number;
  tarifs: Record<string, number | null>;
}

interface SalleGroup {
  salle: string;
  taux: number | null;
  periods: PeriodRow[];
  providers: string[];
}

function groupBySalle(
  sejours: SejourHospitalier[],
  activeSalle: string
): SalleGroup | null {
  const filtered = sejours.filter((s) => {
    const roomName = s.room_name || s.salle_hospitalisation || s.room_type;
    return roomName === activeSalle;
  });
  if (filtered.length === 0) return null;

  // Collect unique providers
  const providerSet = new Set<string>();
  for (const s of filtered) {
    const providerType = s.provider_type || '';
    const levelRef = s.level_reference || '';
    const providerLabel = providerType && levelRef && providerType !== levelRef
      ? `${providerType} · N${levelRef}`
      : providerType || levelRef || '-';
    providerSet.add(providerLabel);
  }
  const providers = [...providerSet].sort();

  // Get taux (should be consistent across all for this salle)
  let taux: number | null = null;
  for (const s of filtered) {
    if (s.rate > 0) {
      taux = s.rate;
      break;
    }
  }

  // Build period rows sorted by duration_min
  const periodMap = new Map<string, PeriodRow>();
  const sorted = [...filtered].sort((a, b) => a.duration_min - b.duration_min);

  for (const s of sorted) {
    const key = s.duration_name;
    if (!periodMap.has(key)) {
      periodMap.set(key, {
        label: s.duration_name,
        jourDebut: s.duration_min,
        tarifs: {},
      });
    }
    const providerType = s.provider_type || '';
    const levelRef = s.level_reference || '';
    const providerLabel = providerType && levelRef && providerType !== levelRef
      ? `${providerType} · N${levelRef}`
      : providerType || levelRef || '-';
    periodMap.get(key)!.tarifs[providerLabel] = s.base_price;
  }

  const periods = [...periodMap.values()].sort((a, b) => a.jourDebut - b.jourDebut);

  return {
    salle: activeSalle,
    taux,
    periods,
    providers,
  };
}

/* ------------------------------------------------------------------ */
/* Page Component                                                      */
/* ------------------------------------------------------------------ */

export default function SejoursPage() {
  const { globalPrestataire } = usePresta();
  const [allSejours, setAllSejours] = useState<SejourHospitalier[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('');
  const [salles, setSalles] = useState<string[]>([]);

  // Load all sejours at once (78 rows fits in one page)
  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [sejoursRes, sallesRes] = await Promise.all([
          getSejours({ page_size: 100 }),
          getSejoursSalles(),
        ]);
        const items = (sejoursRes.items || []) as unknown as SejourHospitalier[];
        setAllSejours(items);
        setSalles(sallesRes);
        if (sallesRes.length > 0) setActiveTab(sallesRes[0]);
      } catch (err) {
        console.error('Erreur chargement séjours:', err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  // Filter by global prestataire if set
  const filteredSejours = useMemo(
    () => globalPrestataire
      ? allSejours.filter((s) => s.provider_type === globalPrestataire)
      : allSejours,
    [allSejours, globalPrestataire]
  );

  // Group data for current tab
  const group = useMemo(
    () => groupBySalle(filteredSejours, activeTab),
    [filteredSejours, activeTab]
  );

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
            <BedDouble className="w-5 h-5 text-purple-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Séjours Hospitaliers</h1>
            <p className="text-sm text-gray-500">
              Grille tarifaire des séjours hospitaliers
            </p>
          </div>
        </div>
      </div>

      {/* Main Card */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        {/* Card Header */}
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50">
          <div className="flex items-center gap-2">
            <BedDouble className="w-5 h-5 text-gray-600" />
            <div>
              <h3 className="font-semibold text-gray-800">
                Grille tarifaire par type de chambre
              </h3>
              <p className="text-sm text-gray-500">
                Sélectionnez un type de chambre pour voir les tarifs par période et établissement
              </p>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-16">
            <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
          </div>
        ) : salles.length === 0 ? (
          <div className="text-center py-16 text-gray-500">
            <Building2 className="w-12 h-12 mx-auto mb-4 text-gray-300" />
            <p className="text-lg font-medium">Aucun séjour trouvé</p>
          </div>
        ) : (
          <>
            {/* Mobile: Dropdown selector */}
            <div className="md:hidden border-b bg-white p-3">
              <div className="relative">
                <select
                  title="Sélectionner un type de chambre"
                  value={activeTab}
                  onChange={(e) => setActiveTab(e.target.value)}
                  className="w-full appearance-none bg-gray-50 border border-gray-300 rounded-lg px-4 py-3 pr-10 text-sm font-medium focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-transparent"
                >
                  {salles.map((s) => {
                    const config = salleConfig[s];
                    return (
                      <option key={s} value={s}>
                        {config?.label || s}
                      </option>
                    );
                  })}
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500 pointer-events-none" />
              </div>
              {activeTab && (() => {
                const config = salleConfig[activeTab];
                const Icon = config?.icon || BedDouble;
                return (
                  <div className="mt-2 flex items-center gap-2 text-sm text-gray-600">
                    <Icon className="w-4 h-4" />
                    <span>Type de chambre sélectionné</span>
                  </div>
                );
              })()}
            </div>

            {/* Desktop: Tab bar */}
            <div className="hidden md:flex border-b overflow-x-auto bg-white">
              {salles.map((s) => {
                const config = salleConfig[s];
                const isActive = activeTab === s;
                const Icon = config?.icon || BedDouble;
                const label = config?.label || s;
                const tabColorClass = config?.tabColor || 'border-gray-500 text-gray-700';

                return (
                  <button
                    type="button"
                    key={s}
                    onClick={() => setActiveTab(s)}
                    className={`flex items-center gap-2 px-4 py-3 text-sm font-medium whitespace-nowrap border-b-2 transition-colors ${
                      isActive
                        ? tabColorClass
                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                    {label}
                  </button>
                );
              })}
            </div>

            {/* Tab Content */}
            <div className="p-6">
              {!group || group.periods.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <p className="text-sm">Aucune donnée pour ce type de chambre</p>
                </div>
              ) : (() => {
                const tabConfig = salleConfig[activeTab];
                const bgColor = tabConfig?.color || 'bg-gray-50 border-gray-200';

                return (
                  <div className={`rounded-lg border ${bgColor} overflow-hidden`}>
                    {/* Group Header */}
                    <div className="px-5 py-3 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <BedDouble className="w-5 h-5 text-gray-600" />
                        <span className="font-semibold text-gray-800">
                          {tabConfig?.label || activeTab}
                        </span>
                      </div>
                      {group.taux !== null && (
                        <span className="text-sm text-gray-600">
                          Taux de prise en charge :{' '}
                          <span className="font-bold">{group.taux}%</span>
                        </span>
                      )}
                    </div>

                    {/* Tariff Table */}
                    <div className="bg-white">
                      <div className="overflow-x-auto">
                        <table className="w-full text-sm">
                          <thead>
                            <tr className="border-t border-b border-gray-200">
                              <th className="px-5 py-2.5 text-left font-medium text-gray-600">
                                Période
                              </th>
                              {group.providers.map((provider) => (
                                <th
                                  key={provider}
                                  className="px-5 py-2.5 text-right font-medium text-gray-600"
                                >
                                  {provider}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            {group.periods.map((period, idx) => (
                              <tr
                                key={idx}
                                className="border-b border-gray-100 last:border-b-0"
                              >
                                <td className="px-5 py-3 text-gray-700">
                                  {period.label}
                                </td>
                                {group.providers.map((provider) => (
                                  <td key={provider} className="px-5 py-3 text-right">
                                    {period.tarifs[provider] != null && period.tarifs[provider]! > 0 ? (
                                      <span className="font-medium text-cnss-700">
                                        {formatAmount(period.tarifs[provider]!)}
                                      </span>
                                    ) : (
                                      <span className="text-gray-300">—</span>
                                    )}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                );
              })()}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
