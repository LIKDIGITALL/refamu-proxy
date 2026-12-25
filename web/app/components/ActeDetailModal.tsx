'use client';

import { useState, useEffect } from 'react';
import { X, Loader2 } from 'lucide-react';
import { getActe } from '@/lib/api';
import { formatAmount, getStatutDisplay, tarifColors } from '../utils';
import type { Acte } from '../types';

interface Props {
  code: string;
  acte?: Acte | null;
  onClose: () => void;
}

export default function ActeDetailModal({ code, acte: initialActe, onClose }: Props) {
  const [acte, setActe] = useState<Acte | null>(initialActe || null);
  const [loading, setLoading] = useState(!initialActe);

  useEffect(() => {
    if (initialActe) return;
    setLoading(true);
    getActe(code)
      .then((data) => setActe(data as unknown as Acte))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [code, initialActe]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const libelle = acte?.extra_info?.libellé || acte?.label || '—';
  const statut = acte ? getStatutDisplay(acte.status) : null;
  const activeTarifs = acte?.prices?.filter((t) => t.active) || [];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-start justify-between p-5 border-b border-gray-200 shrink-0">
          <div>
            <p className="text-xs font-medium text-cnss-600 mb-1">Acte Médical</p>
            <h2 className="text-lg font-bold text-gray-900">{code}</h2>
          </div>
          <button type="button" title="Fermer" onClick={onClose} className="p-1.5 rounded-lg hover:bg-gray-100">
            <X className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5">
          {loading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-6 h-6 text-gray-400 animate-spin" />
            </div>
          ) : acte ? (
            <div className="space-y-5">
              {/* Info */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <p className="text-xs text-gray-400 mb-1">Libellé</p>
                  <p className="text-sm font-medium text-gray-900">{libelle}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-400 mb-1">Statut</p>
                  {statut ? (
                    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${statut.bg}`}>{statut.label}</span>
                  ) : <p className="text-sm text-gray-500">—</p>}
                </div>
                {acte.category && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Chapitre</p>
                    <p className="text-sm text-gray-700">{acte.category}</p>
                  </div>
                )}
                {acte.group && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Titre</p>
                    <p className="text-sm text-gray-700">{acte.group}</p>
                  </div>
                )}
                {acte.group_code && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Article</p>
                    <p className="text-sm text-gray-700">{acte.group_code}</p>
                  </div>
                )}
              </div>

              {/* Tarifs Table */}
              {activeTarifs.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-gray-900 mb-3">Tarifs par prestataire</h3>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200 text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-3 py-2 text-left text-xs font-medium text-gray-500">Prestataire</th>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Base Remb.</th>
                          <th className="px-3 py-2 text-center text-xs font-medium text-gray-500">Taux</th>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Part AMU</th>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Part Assuré</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {activeTarifs.map((t, i) => (
                          <tr key={t.id} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                            <td className="px-3 py-2">
                              <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${tarifColors[i % tarifColors.length]}`}>
                                {t.provider_type || t.type_prestataire || t.level_reference || 'Standard'}
                              </span>
                            </td>
                            <td className="px-3 py-2 text-right font-medium">{formatAmount(t.base_price)}</td>
                            <td className="px-3 py-2 text-center">{t.rate || '—'}</td>
                            <td className="px-3 py-2 text-right text-cnss-600">{formatAmount(t.inam_share)}</td>
                            <td className="px-3 py-2 text-right text-orange-600">{formatAmount(t.insured_share)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <p className="text-center text-gray-400 py-8">Acte non trouvé</p>
          )}
        </div>

        {/* Footer */}
        <div className="border-t border-gray-200 p-4 shrink-0">
          <button type="button" onClick={onClose} className="w-full py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-sm font-medium text-gray-700 transition-colors">
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
}
