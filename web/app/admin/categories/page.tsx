'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  FolderTree,
  Pencil,
  Trash2,
  ExternalLink,
  Check,
  X,
  Wrench,
} from 'lucide-react';
import {
  adminListChapitres,
  adminRenameChapitre,
  adminDeleteChapitre,
  adminBackfillActesLibelle,
  ChapitreInfo,
} from '@/lib/admin-api';
import { useAdminAuth } from '../context';
import AdminConfirmDialog from '../components/AdminConfirmDialog';

export default function AdminCategoriesPage() {
  const router = useRouter();
  const { hasRole } = useAdminAuth();

  const [chapitres, setChapitres] = useState<ChapitreInfo[]>([]);
  const [loading, setLoading] = useState(true);

  // Inline rename
  const [editingIdx, setEditingIdx] = useState<number | null>(null);
  const [editValue, setEditValue] = useState('');
  const [renaming, setRenaming] = useState(false);

  // Delete confirm
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState('');

  // Backfill
  const [backfilling, setBackfilling] = useState(false);
  const [backfillResult, setBackfillResult] = useState<string | null>(null);

  // Error/success
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const fetchChapitres = async () => {
    setLoading(true);
    try {
      const data = await adminListChapitres();
      setChapitres(data);
    } catch {
      setMessage({ type: 'error', text: 'Erreur lors du chargement des catégories' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchChapitres();
  }, []);

  const totalActes = chapitres.reduce((s, c) => s + c.count, 0);

  const startEdit = (idx: number) => {
    setEditingIdx(idx);
    setEditValue(chapitres[idx].chapitre);
    setMessage(null);
  };

  const cancelEdit = () => {
    setEditingIdx(null);
    setEditValue('');
  };

  const confirmRename = async () => {
    if (editingIdx === null) return;
    const oldName = chapitres[editingIdx].chapitre;
    const newName = editValue.trim();
    if (!newName || newName === oldName) {
      cancelEdit();
      return;
    }
    setRenaming(true);
    try {
      const result = await adminRenameChapitre(oldName, newName);
      setMessage({ type: 'success', text: `Renommé — ${result.updated} acte(s) mis à jour` });
      cancelEdit();
      await fetchChapitres();
    } catch {
      setMessage({ type: 'error', text: 'Erreur lors du renommage' });
    } finally {
      setRenaming(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!deleteTarget) return;
    try {
      const result = await adminDeleteChapitre(deleteTarget);
      setMessage({ type: 'success', text: `Catégorie supprimée — ${result.updated} acte(s) sans catégorie` });
      setDeleteOpen(false);
      setDeleteTarget('');
      await fetchChapitres();
    } catch {
      setMessage({ type: 'error', text: 'Erreur lors de la suppression' });
    }
  };

  const handleBackfill = async () => {
    setBackfilling(true);
    setBackfillResult(null);
    try {
      const result = await adminBackfillActesLibelle();
      setBackfillResult(`${result.updated} acte(s) mis à jour avec leur libellé`);
    } catch {
      setBackfillResult('Erreur lors du backfill');
    } finally {
      setBackfilling(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-gray-900">Catégories d&apos;actes</h1>
          <p className="text-sm text-gray-500 mt-1">
            {chapitres.length} catégorie{chapitres.length !== 1 ? 's' : ''} — {totalActes} acte{totalActes !== 1 ? 's' : ''} au total
          </p>
        </div>

        {hasRole('admin') && (
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleBackfill}
              disabled={backfilling}
              className="inline-flex items-center gap-1.5 px-3 py-2 border border-gray-300 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50 transition-colors"
            >
              <Wrench className="w-4 h-4" />
              {backfilling ? 'En cours...' : 'Remplir libellés manquants'}
            </button>
          </div>
        )}
      </div>

      {/* Messages */}
      {message && (
        <div
          className={`text-sm px-4 py-3 rounded-lg border ${
            message.type === 'success'
              ? 'bg-green-50 text-green-700 border-green-200'
              : 'bg-red-50 text-red-700 border-red-200'
          }`}
        >
          {message.text}
        </div>
      )}
      {backfillResult && (
        <div className="text-sm px-4 py-3 rounded-lg border bg-blue-50 text-blue-700 border-blue-200">
          {backfillResult}
        </div>
      )}

      {/* List */}
      {loading ? (
        <div className="text-center py-16 text-gray-400">Chargement...</div>
      ) : chapitres.length === 0 ? (
        <div className="text-center py-16">
          <FolderTree className="w-12 h-12 text-gray-300 mx-auto mb-3" />
          <p className="text-gray-500">Aucune catégorie trouvée</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          {chapitres.map((ch, idx) => (
            <div
              key={ch.chapitre}
              className="px-5 py-4 flex items-center gap-4 hover:bg-gray-50 transition-colors"
            >
              <FolderTree className="w-5 h-5 text-blue-500 shrink-0" />

              {editingIdx === idx ? (
                <div className="flex-1 flex items-center gap-2">
                  <input
                    type="text"
                    value={editValue}
                    onChange={(e) => setEditValue(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') confirmRename();
                      if (e.key === 'Escape') cancelEdit();
                    }}
                    autoFocus
                    className="flex-1 border border-blue-300 rounded-lg px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    type="button"
                    title="Confirmer"
                    onClick={confirmRename}
                    disabled={renaming}
                    className="p-1.5 rounded hover:bg-green-50 text-green-600 disabled:opacity-50"
                  >
                    <Check className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    title="Annuler"
                    onClick={cancelEdit}
                    className="p-1.5 rounded hover:bg-gray-100 text-gray-400"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              ) : (
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {ch.chapitre}
                  </p>
                </div>
              )}

              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700 shrink-0">
                {ch.count} acte{ch.count !== 1 ? 's' : ''}
              </span>

              {editingIdx !== idx && (
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    title="Voir les actes"
                    onClick={() =>
                      router.push(
                        `/admin/data/actes?filter_field=chapitre&filter_value=${encodeURIComponent(ch.chapitre)}`
                      )
                    }
                    className="p-1.5 rounded hover:bg-gray-100 text-gray-400 hover:text-blue-600"
                  >
                    <ExternalLink className="w-4 h-4" />
                  </button>

                  {hasRole('admin', 'manager') && (
                    <>
                      <button
                        type="button"
                        title="Renommer"
                        onClick={() => startEdit(idx)}
                        className="p-1.5 rounded hover:bg-gray-100 text-gray-400 hover:text-blue-600"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        title="Supprimer la catégorie"
                        onClick={() => {
                          setDeleteTarget(ch.chapitre);
                          setDeleteOpen(true);
                        }}
                        className="p-1.5 rounded hover:bg-red-50 text-gray-400 hover:text-red-600"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <AdminConfirmDialog
        open={deleteOpen}
        onClose={() => {
          setDeleteOpen(false);
          setDeleteTarget('');
        }}
        onConfirm={handleDeleteConfirm}
        title="Supprimer la catégorie"
        message={`Êtes-vous sûr de vouloir supprimer la catégorie "${deleteTarget}" ? Les actes ne seront pas supprimés, mais n'auront plus de catégorie assignée.`}
        confirmLabel="Supprimer"
        confirmColor="red"
      />
    </div>
  );
}
