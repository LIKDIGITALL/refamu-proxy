'use client';

import { useState, useEffect, useMemo } from 'react';
import {
  Loader2,
  BedDouble,
  AlertCircle,
  Snowflake,
  Fan,
  Users,
  Eye,
  Heart,
} from 'lucide-react';
import { getTnsHospitalisationListe } from '@/lib/tns-api';
import { formatAmount } from '../../utils';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface TarifItem {
  id: number;
  acte_id: number;
  salle_hospitalisation: string;
  type_commodite: string;
  type_prestataire: string;
  bed_min: number | null;
  bed_max: number | null;
  duree_sejour: string | null;
  jour_debut: number;
  jour_fin: number | null;
  base_remboursement: number;
  taux_prise_en_charge: number;
  libelle?: string | null;
}

// ---------------------------------------------------------------------------
// Commodity config
// ---------------------------------------------------------------------------

const COMMODITE_ORDER = ['ac', 'fan', 'common', 'observation', 'reanimation', 'rea'] as const;

const COMMODITE_CONFIG: Record<
  string,
  {
    label: string;
    Icon: typeof Snowflake;
    textColor: string;
    bgColor: string;
    borderColor: string;
    activeBorder: string;
    badgeBg: string;
  }
> = {
  ac: {
    label: 'Cabine climatisee',
    Icon: Snowflake,
    textColor: 'text-blue-600',
    bgColor: 'bg-blue-50',
    borderColor: 'border-blue-200',
    activeBorder: 'border-blue-600',
    badgeBg: 'bg-blue-100 text-blue-800',
  },
  fan: {
    label: 'Chambre ventilee',
    Icon: Fan,
    textColor: 'text-green-600',
    bgColor: 'bg-green-50',
    borderColor: 'border-green-200',
    activeBorder: 'border-green-600',
    badgeBg: 'bg-green-100 text-green-800',
  },
  common: {
    label: 'Salle commune',
    Icon: Users,
    textColor: 'text-amber-600',
    bgColor: 'bg-amber-50',
    borderColor: 'border-amber-200',
    activeBorder: 'border-amber-600',
    badgeBg: 'bg-amber-100 text-amber-800',
  },
  observation: {
    label: "Salle d'observation",
    Icon: Eye,
    textColor: 'text-purple-600',
    bgColor: 'bg-purple-50',
    borderColor: 'border-purple-200',
    activeBorder: 'border-purple-600',
    badgeBg: 'bg-purple-100 text-purple-800',
  },
  reanimation: {
    label: 'Reanimation',
    Icon: Heart,
    textColor: 'text-red-600',
    bgColor: 'bg-red-50',
    borderColor: 'border-red-200',
    activeBorder: 'border-red-600',
    badgeBg: 'bg-red-100 text-red-800',
  },
  rea: {
    label: 'Reanimation polyvalente',
    Icon: Heart,
    textColor: 'text-rose-600',
    bgColor: 'bg-rose-50',
    borderColor: 'border-rose-200',
    activeBorder: 'border-rose-600',
    badgeBg: 'bg-rose-100 text-rose-800',
  },
};

function commoditeSortIndex(code: string): number {
  const index = COMMODITE_ORDER.indexOf(code as (typeof COMMODITE_ORDER)[number]);
  return index === -1 ? COMMODITE_ORDER.length : index;
}

function getCommoditeLabel(code: string): string {
  return COMMODITE_CONFIG[code]?.label || code || '-';
}

function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined) return '-';
  return `${value}%`;
}

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export default function TnsHospitalisationPage() {
  const [loading, setLoading] = useState(true);
  const [tarifs, setTarifs] = useState<{ items: TarifItem[]; total: number } | null>(null);
  const [activeCommoditeTab, setActiveCommoditeTab] = useState<string>('');

  // ---- On mount: load tarifs
  useEffect(() => {
    getTnsHospitalisationListe({ page_size: 100 })
      .then((data) => {
        const d = data as unknown as { items: TarifItem[]; total: number };
        setTarifs(d);
        if (d.items.length > 0) {
          const codes = [...new Set(d.items.map((i) => i.type_commodite))];
          const sorted = codes.sort(
            (a, b) => commoditeSortIndex(a) - commoditeSortIndex(b),
          );
          setActiveCommoditeTab(sorted[0] || '');
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  // ---- Tarif data grouped for active tab
  const tarifTabData = useMemo(() => {
    if (!tarifs || !activeCommoditeTab) return null;

    const items = tarifs.items.filter((i) => i.type_commodite === activeCommoditeTab);

    // Sub-group by bed config
    const bedGroups: Record<
      string,
      { bed_min: number | null; bed_max: number | null; tarifs: TarifItem[] }
    > = {};
    for (const item of items) {
      const key = `${item.bed_min}|${item.bed_max}`;
      if (!bedGroups[key]) {
        bedGroups[key] = { bed_min: item.bed_min, bed_max: item.bed_max, tarifs: [] };
      }
      bedGroups[key].tarifs.push(item);
    }

    return Object.values(bedGroups).sort((a, b) => (a.bed_min ?? 0) - (b.bed_min ?? 0));
  }, [tarifs, activeCommoditeTab]);

  // ---- Available commodite codes in tarifs
  const tarifCommoditeCodes = useMemo(() => {
    if (!tarifs) return [];
    const codes = [...new Set(tarifs.items.map((i) => i.type_commodite))];
    return codes.sort(
      (a, b) => commoditeSortIndex(a) - commoditeSortIndex(b),
    );
  }, [tarifs]);

  // ---- Render
  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
            <BedDouble className="w-5 h-5 text-purple-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Hospitalisation TNS</h1>
            <p className="text-sm text-gray-500">
              Grille tarifaire d&apos;hospitalisation selon le bareme TNS
            </p>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-purple-600" />
        </div>
      ) : !tarifs || tarifs.items.length === 0 ? (
        <div className="text-center py-16 text-gray-500">
          <AlertCircle className="w-12 h-12 mx-auto mb-4 text-gray-300" />
          <p className="text-lg font-medium">Donnees d&apos;hospitalisation non disponibles</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          <div className="px-6 py-3 border-b bg-gray-50">
            <h3 className="font-semibold text-gray-800">
              Grille tarifaire par type de chambre
            </h3>
            <p className="text-xs text-gray-500 mt-0.5">
              Selectionnez un type de chambre pour voir les tarifs par periode et
              etablissement ({tarifs.total} tarifs)
            </p>
          </div>

          {/* Tabs */}
          <div className="flex border-b overflow-x-auto bg-white">
            {tarifCommoditeCodes.map((code) => {
              const cfg = COMMODITE_CONFIG[code];
              const isActive = code === activeCommoditeTab;
              const IconComp = cfg?.Icon ?? BedDouble;
              return (
                <button
                  key={code}
                  type="button"
                  onClick={() => setActiveCommoditeTab(code)}
                  className={`flex items-center gap-2 px-5 py-3 text-sm font-medium whitespace-nowrap border-b-2 transition ${
                    isActive
                      ? `${cfg?.activeBorder ?? 'border-purple-600'} ${cfg?.textColor ?? 'text-purple-600'}`
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <IconComp className="w-4 h-4" />
                  {cfg?.label ?? getCommoditeLabel(code)}
                </button>
              );
            })}
          </div>

          {/* Tab content */}
          <div className="p-4">
            {tarifTabData && tarifTabData.length > 0 ? (
              tarifTabData.map((bedGroup, bgIdx) => {
                const cfg = COMMODITE_CONFIG[activeCommoditeTab];
                const litsLabel =
                  bedGroup.bed_min != null
                    ? bedGroup.bed_min === bedGroup.bed_max
                      ? `${bedGroup.bed_min} lit${bedGroup.bed_min! > 1 ? 's' : ''}`
                      : `${bedGroup.bed_min} a ${bedGroup.bed_max} lits`
                    : null;

                // Group tarifs by period
                const byPeriod: Record<
                  string,
                  {
                    jour_debut: number;
                    jour_fin: number | null;
                    duree_sejour: string | null;
                    etablissements: {
                      type_prestataire: string;
                      base_remboursement: number;
                      taux_prise_en_charge: number;
                    }[];
                  }
                > = {};

                for (const t of bedGroup.tarifs) {
                  const pKey = `${t.jour_debut}-${t.jour_fin}`;
                  if (!byPeriod[pKey]) {
                    byPeriod[pKey] = {
                      jour_debut: t.jour_debut,
                      jour_fin: t.jour_fin,
                      duree_sejour: t.duree_sejour,
                      etablissements: [],
                    };
                  }
                  const exists = byPeriod[pKey].etablissements.find(
                    (e) =>
                      e.type_prestataire === t.type_prestataire &&
                      e.base_remboursement === t.base_remboursement,
                  );
                  if (!exists) {
                    byPeriod[pKey].etablissements.push({
                      type_prestataire: t.type_prestataire,
                      base_remboursement: t.base_remboursement,
                      taux_prise_en_charge: t.taux_prise_en_charge,
                    });
                  }
                }

                const sortedPeriods = Object.values(byPeriod).sort(
                  (a, b) => (a.jour_debut ?? 0) - (b.jour_debut ?? 0),
                );

                // Collect all unique establishment names
                const allEtabs: string[] = [];
                const etabSet = new Set<string>();
                for (const p of sortedPeriods) {
                  for (const e of p.etablissements) {
                    if (e.type_prestataire && !etabSet.has(e.type_prestataire)) {
                      etabSet.add(e.type_prestataire);
                      allEtabs.push(e.type_prestataire);
                    }
                  }
                }

                const taux = bedGroup.tarifs[0]?.taux_prise_en_charge;

                return (
                  <div
                    key={bgIdx}
                    className={`${cfg?.bgColor ?? 'bg-gray-50'} rounded-lg p-4 ${tarifTabData.length > 1 && bgIdx < tarifTabData.length - 1 ? 'mb-4' : ''}`}
                  >
                    <div className="flex items-center justify-between mb-3">
                      {litsLabel ? (
                        <span className="font-semibold text-gray-700 flex items-center gap-2">
                          <BedDouble className="w-4 h-4" />
                          {litsLabel}
                        </span>
                      ) : (
                        <span />
                      )}
                      {taux != null && (
                        <span className="text-sm text-gray-500">
                          Taux de prise en charge :{' '}
                          <strong>{formatPercent(taux)}</strong>
                        </span>
                      )}
                    </div>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-gray-300">
                            <th className="px-4 py-2 text-left text-gray-600 font-semibold">
                              Periode
                            </th>
                            {allEtabs.map((e) => (
                              <th
                                key={e}
                                className="px-4 py-2 text-right text-gray-600 font-semibold"
                              >
                                {e}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {sortedPeriods.map((period, pIdx) => {
                            const periodeLabel =
                              period.duree_sejour ||
                              `J${period.jour_debut}${period.jour_fin ? ' - J' + period.jour_fin : '+'}`;
                            return (
                              <tr
                                key={pIdx}
                                className="border-b border-gray-200 last:border-b-0"
                              >
                                <td className="px-4 py-3 font-medium text-gray-700">
                                  {periodeLabel}
                                </td>
                                {allEtabs.map((etab) => {
                                  const match = period.etablissements.find(
                                    (e) => e.type_prestataire === etab,
                                  );
                                  return (
                                    <td
                                      key={etab}
                                      className={`px-4 py-3 text-right font-semibold ${match ? 'text-purple-700' : 'text-gray-300'}`}
                                    >
                                      {match
                                        ? formatAmount(match.base_remboursement)
                                        : '\u2014'}
                                    </td>
                                  );
                                })}
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="text-center py-8 text-gray-500">
                Aucun tarif pour ce type de chambre
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
