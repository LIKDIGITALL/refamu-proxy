export const statutColors: Record<string, { bg: string; label: string }> = {
  R: { bg: 'bg-green-100 text-green-800', label: 'Remboursable' },
  Remboursable: { bg: 'bg-green-100 text-green-800', label: 'Remboursable' },
  REMBOURSABLE: { bg: 'bg-green-100 text-green-800', label: 'Remboursable' },
  'NON REMBOURSABLE': { bg: 'bg-red-100 text-red-800', label: 'Non remboursable' },
  'Non remboursable': { bg: 'bg-red-100 text-red-800', label: 'Non remboursable' },
  E: { bg: 'bg-amber-100 text-amber-800', label: 'Entente préalable' },
  EP: { bg: 'bg-amber-100 text-amber-800', label: 'Entente préalable' },
  'Entente prealable': { bg: 'bg-amber-100 text-amber-800', label: 'Entente préalable' },
  'Entente préalable': { bg: 'bg-amber-100 text-amber-800', label: 'Entente préalable' },
  'ENTENTE PREALABLE': { bg: 'bg-amber-100 text-amber-800', label: 'Entente préalable' },
  TPC: { bg: 'bg-blue-100 text-blue-800', label: 'TPC' },
};

export const typeColors: Record<string, string> = {
  GENERIQUE: 'bg-green-100 text-green-800',
  SPECIALITE: 'bg-blue-100 text-blue-800',
  CAMEG: 'bg-purple-100 text-purple-800',
  'DISPOSITIFS MEDICAUX': 'bg-orange-100 text-orange-800',
  'PRODUITS SANGUINS ET DERIVES': 'bg-red-100 text-red-800',
};

export const tarifColors = [
  'bg-blue-100 text-blue-800',
  'bg-green-100 text-green-800',
  'bg-purple-100 text-purple-800',
  'bg-orange-100 text-orange-800',
  'bg-pink-100 text-pink-800',
  'bg-teal-100 text-teal-800',
];

export function getStatutDisplay(statut: string | null): { bg: string; label: string } | null {
  if (!statut) return null;
  return statutColors[statut] || { bg: 'bg-gray-100 text-gray-800', label: statut };
}

export function formatAmount(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return '-';
  return new Intl.NumberFormat('fr-FR', {
    style: 'decimal',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount) + ' FCFA';
}
