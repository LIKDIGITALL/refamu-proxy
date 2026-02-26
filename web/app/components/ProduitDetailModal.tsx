'use client';

import { useState, useEffect } from 'react';
import { X, Loader2 } from 'lucide-react';
import { getProduit } from '@/lib/api';
import { formatAmount, getStatutDisplay, typeColors } from '../utils';
import type { Produit } from '../types';

interface Props {
  code: string;
  produit?: Produit | null;
  onClose: () => void;
}

export default function ProduitDetailModal({ code, produit: initialProduit, onClose }: Props) {
  const [produit, setProduit] = useState<Produit | null>(initialProduit || null);
  const [loading, setLoading] = useState(!initialProduit);

  useEffect(() => {
    if (initialProduit) return;
    setLoading(true);
    getProduit(code)
      .then((data) => setProduit(data as unknown as Produit))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [code, initialProduit]);

  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const statut = produit ? getStatutDisplay(produit.statut) : null;
  const typeColor = produit?.type_medicament ? typeColors[produit.type_medicament] || 'bg-gray-100 text-gray-800' : '';
  const activeTarifs = produit?.tarifs?.filter((t) => t.active) || [];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-white rounded-2xl shadow-2xl w-full max-w-2xl max-h-[85vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="flex items-start justify-between p-5 border-b border-gray-200 shrink-0">
          <div>
            <p className="text-xs font-medium text-blue-600 mb-1">Produit Pharmaceutique</p>
            <h2 className="text-lg font-bold text-gray-900">{produit?.nom_commercial || code}</h2>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-xs text-gray-500">{code}</span>
              {produit?.type_medicament && (
                <span className={`px-2 py-0.5 rounded text-xs font-medium ${typeColor}`}>{produit.type_medicament}</span>
              )}
            </div>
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
          ) : produit ? (
            <div className="space-y-5">
              {/* Info Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {produit.dci && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">DCI</p>
                    <p className="text-sm font-medium text-gray-900">{produit.dci}</p>
                  </div>
                )}
                {produit.forme && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Forme</p>
                    <p className="text-sm text-gray-700">{produit.forme}</p>
                  </div>
                )}
                {produit.dosage && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Dosage</p>
                    <p className="text-sm text-gray-700">{produit.dosage}</p>
                  </div>
                )}
                {produit.groupe_therapeutique && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Groupe Thérapeutique</p>
                    <p className="text-sm text-gray-700">{produit.groupe_therapeutique}</p>
                  </div>
                )}
                {produit.type_emballage && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Emballage</p>
                    <p className="text-sm text-gray-700">{produit.type_emballage}</p>
                  </div>
                )}
                {produit.quantite && (
                  <div>
                    <p className="text-xs text-gray-400 mb-1">Quantité</p>
                    <p className="text-sm text-gray-700">{produit.quantite}</p>
                  </div>
                )}
                <div>
                  <p className="text-xs text-gray-400 mb-1">Statut</p>
                  {statut ? (
                    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${statut.bg}`}>{statut.label}</span>
                  ) : <p className="text-sm text-gray-500">—</p>}
                </div>
              </div>

              {/* Tarifs */}
              {activeTarifs.length > 0 && (
                <div>
                  <h3 className="text-sm font-bold text-gray-900 mb-3">Tarifs de remboursement</h3>
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-gray-200 text-sm">
                      <thead className="bg-gray-50">
                        <tr>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Base Remb.</th>
                          <th className="px-3 py-2 text-center text-xs font-medium text-gray-500">Taux</th>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Part AMU</th>
                          <th className="px-3 py-2 text-right text-xs font-medium text-gray-500">Part Assuré</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-gray-100">
                        {activeTarifs.map((t) => (
                          <tr key={t.id}>
                            <td className="px-3 py-2 text-right font-medium">{formatAmount(t.base_remboursement)}</td>
                            <td className="px-3 py-2 text-center">{t.taux_remboursement || '—'}</td>
                            <td className="px-3 py-2 text-right text-cnss-600">{formatAmount(t.part_inam)}</td>
                            <td className="px-3 py-2 text-right text-orange-600">{formatAmount(t.part_assure)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <p className="text-center text-gray-400 py-8">Produit non trouvé</p>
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
