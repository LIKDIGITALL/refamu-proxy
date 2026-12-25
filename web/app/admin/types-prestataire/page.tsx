'use client';

import { useEffect, useState } from 'react';
import {
  Pencil,
  Trash2,
  Plus,
  Save,
  X,
  Building2,
} from 'lucide-react';
import {
  adminListTypesPrestataire,
  adminCreateTypePrestataire,
  adminUpdateTypePrestataire,
  adminDeleteTypePrestataire,
  TypePrestataireItem,
} from '@/lib/admin-api';
import { useAdminAuth } from '../context';

// ---------------------------------------------------------------------------
// Niveau badge
// ---------------------------------------------------------------------------

const NIVEAU_LABELS: Record<number, string> = {
  0: 'Point de vente',
  1: 'Niveau type 1',
  2: 'Niveau type 2',
  3: 'Niveau type 3',
  4: 'Niveau type 4',
};

const NIVEAU_COLORS: Record<number, string> = {
  0: 'bg-gray-100 text-gray-700',
  1: 'bg-blue-100 text-blue-700',
  2: 'bg-amber-100 text-amber-700',
  3: 'bg-orange-100 text-orange-700',
  4: 'bg-red-100 text-red-700',
};

function NiveauBadge({ level }: { level: number }) {
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${NIVEAU_COLORS[level] || NIVEAU_COLORS[1]}`}>
      {NIVEAU_LABELS[level] ?? `Niveau type ${level}`}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------

export default function TypesPrestataireAdminPage() {
  const { hasRole } = useAdminAuth();
  const [types, setTypes] = useState<TypePrestataireItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  // Inline edit state
  const [editId, setEditId] = useState<number | null>(null);
  const [editNom, setEditNom] = useState('');
  const [editNiveau, setEditNiveau] = useState(1);

  // Add form state
  const [showAdd, setShowAdd] = useState(false);
  const [newNom, setNewNom] = useState('');
  const [newNiveau, setNewNiveau] = useState(1);
  const [saving, setSaving] = useState(false);

  const fetchTypes = () => {
    setLoading(true);
    adminListTypesPrestataire()
      .then(setTypes)
      .catch(() => setError('Erreur lors du chargement'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchTypes();
  }, []);

  const showMessage = (msg: string) => {
    setMessage(msg);
    setTimeout(() => setMessage(''), 5000);
  };

  const handleStartEdit = (t: TypePrestataireItem) => {
    setEditId(t.id);
    setEditNom(t.nom);
    setEditNiveau(t.niveau_soins);
  };

  const handleCancelEdit = () => {
    setEditId(null);
  };

  const handleSaveEdit = async () => {
    if (!editId) return;
    setSaving(true);
    setError('');
    try {
      await adminUpdateTypePrestataire(editId, { nom: editNom.trim(), niveau_soins: editNiveau });
      setEditId(null);
      fetchTypes();
      showMessage('Type prestataire mis à jour');
    } catch (err) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message || 'Erreur';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (t: TypePrestataireItem) => {
    if (!confirm(`Supprimer le type "${t.nom}" ?`)) return;
    setError('');
    try {
      await adminDeleteTypePrestataire(t.id);
      fetchTypes();
      showMessage(`Type "${t.nom}" supprimé`);
    } catch (err) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message || 'Erreur';
      setError(msg);
    }
  };

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newNom.trim()) return;
    setSaving(true);
    setError('');
    try {
      await adminCreateTypePrestataire({ nom: newNom.trim(), niveau_soins: newNiveau });
      setNewNom('');
      setNewNiveau(1);
      setShowAdd(false);
      fetchTypes();
      showMessage('Type prestataire ajouté');
    } catch (err) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message || 'Erreur';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  // Group by niveau
  const groupedByNiveau = types.reduce((acc, t) => {
    const key = t.niveau_soins;
    if (!acc[key]) acc[key] = [];
    acc[key].push(t);
    return acc;
  }, {} as Record<number, TypePrestataireItem[]>);

  const niveaux = Object.keys(groupedByNiveau).map(Number).sort();

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Types Prestataire</h1>
          <p className="text-sm text-gray-500">{types.length} type{types.length !== 1 ? 's' : ''} configuré{types.length !== 1 ? 's' : ''}</p>
        </div>
        {hasRole('admin', 'manager') && (
          <button
            type="button"
            onClick={() => setShowAdd(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-semibold hover:bg-blue-700 transition-colors"
          >
            <Plus className="w-4 h-4" />
            Nouveau type
          </button>
        )}
      </div>

      {/* Messages */}
      {error && (
        <div className="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
          {error}
        </div>
      )}
      {message && (
        <div className="bg-green-50 text-green-700 text-sm px-4 py-3 rounded-lg border border-green-200">
          {message}
        </div>
      )}

      {/* Add form */}
      {showAdd && (
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h2 className="font-semibold text-gray-900 mb-3">Nouveau type prestataire</h2>
          <form onSubmit={handleAdd} className="flex flex-col sm:flex-row gap-3">
            <div className="flex-1">
              <label htmlFor="new-type-nom" className="block text-xs font-medium text-gray-600 mb-1">Nom</label>
              <input
                id="new-type-nom"
                type="text"
                value={newNom}
                onChange={(e) => setNewNom(e.target.value)}
                required
                placeholder="Ex: CLINIQUE SPECIALISEE"
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="w-full sm:w-48">
              <label htmlFor="new-type-niveau" className="block text-xs font-medium text-gray-600 mb-1">Niveau indicatif du type</label>
              <select
                id="new-type-niveau"
                title="Niveau indicatif du type"
                value={newNiveau}
                onChange={(e) => setNewNiveau(Number(e.target.value))}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value={0}>0 — Point de vente</option>
                <option value={1}>1 — Soins primaires</option>
                <option value={2}>2 — CHR</option>
                <option value={3}>3 — CHU</option>
                <option value={4}>4 — Spécialisé</option>
              </select>
            </div>
            <div className="flex items-end gap-2">
              <button type="submit" disabled={saving}
                className="inline-flex items-center gap-1.5 px-4 py-2 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors">
                <Save className="w-4 h-4" />
                {saving ? 'Ajout...' : 'Ajouter'}
              </button>
              <button type="button" onClick={() => setShowAdd(false)}
                className="inline-flex items-center gap-1.5 px-4 py-2 border border-gray-300 text-gray-700 text-sm font-semibold rounded-lg hover:bg-gray-50 transition-colors">
                Annuler
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Table */}
      {loading ? (
        <div className="text-center py-12 text-gray-400">Chargement...</div>
      ) : (
        <div className="space-y-4">
          {niveaux.map((niveau) => (
            <div key={niveau} className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div className="px-5 py-3 border-b border-gray-200 bg-gray-50 flex items-center gap-2">
                <Building2 className="w-4 h-4 text-gray-500" />
                <h2 className="font-semibold text-gray-900 text-sm">
                  {NIVEAU_LABELS[niveau] ?? `Niveau type ${niveau}`}
                </h2>
                <NiveauBadge level={niveau} />
                <span className="text-xs text-gray-500 ml-auto">{groupedByNiveau[niveau].length} type{groupedByNiveau[niveau].length > 1 ? 's' : ''}</span>
              </div>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left px-5 py-2.5 font-medium text-gray-600 w-12">ID</th>
                    <th className="text-left px-5 py-2.5 font-medium text-gray-600">Nom</th>
                    <th className="text-center px-5 py-2.5 font-medium text-gray-600 w-40">Niveau indicatif</th>
                    <th className="text-right px-5 py-2.5 font-medium text-gray-600 w-28">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {groupedByNiveau[niveau].map((t) => (
                    <tr key={t.id} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="px-5 py-2.5 text-gray-400">{t.id}</td>
                      <td className="px-5 py-2.5 text-gray-900 font-medium">
                        {editId === t.id ? (
                          <input type="text" title="Nom du type" value={editNom}
                            onChange={(e) => setEditNom(e.target.value)}
                            className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
                          />
                        ) : (
                          t.nom
                        )}
                      </td>
                      <td className="px-5 py-2.5 text-center">
                        {editId === t.id ? (
                          <select title="Niveau indicatif du type" value={editNiveau}
                            onChange={(e) => setEditNiveau(Number(e.target.value))}
                            className="border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
                          >
                            <option value={0}>0</option>
                            <option value={1}>1</option>
                            <option value={2}>2</option>
                            <option value={3}>3</option>
                            <option value={4}>4</option>
                          </select>
                        ) : (
                          <NiveauBadge level={t.niveau_soins} />
                        )}
                      </td>
                      <td className="px-5 py-2.5">
                        <div className="flex items-center gap-1 justify-end">
                          {editId === t.id ? (
                            <>
                              <button type="button" title="Enregistrer" onClick={handleSaveEdit} disabled={saving}
                                className="p-1.5 rounded hover:bg-green-100 text-green-600 disabled:opacity-50">
                                <Save className="w-4 h-4" />
                              </button>
                              <button type="button" title="Annuler" onClick={handleCancelEdit}
                                className="p-1.5 rounded hover:bg-gray-100 text-gray-500">
                                <X className="w-4 h-4" />
                              </button>
                            </>
                          ) : hasRole('admin', 'manager') ? (
                            <>
                              <button type="button" title="Modifier" onClick={() => handleStartEdit(t)}
                                className="p-1.5 rounded hover:bg-gray-100 text-gray-500 hover:text-blue-600">
                                <Pencil className="w-4 h-4" />
                              </button>
                              {hasRole('admin') && (
                                <button type="button" title="Supprimer" onClick={() => handleDelete(t)}
                                  className="p-1.5 rounded hover:bg-red-50 text-gray-500 hover:text-red-600">
                                  <Trash2 className="w-4 h-4" />
                                </button>
                              )}
                            </>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
