'use client';

import { useEffect, useState, useCallback } from 'react';
import { useParams, useRouter } from 'next/navigation';
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Save,
  CheckCircle2,
  XCircle,
  Trash2,
  Plus,
  Pencil,
  X,
} from 'lucide-react';
import { getModelConfig } from '@/lib/admin-model-registry';
import {
  adminGet,
  adminGetNeighbors,
  adminUpdate,
  adminDelete,
  adminPublish,
  adminReject,
  adminGetTarifHistory,
  adminCreate,
  adminFetchOptions,
} from '@/lib/admin-api';
import { useAdminAuth } from '../../../context';
import SearchableSelect from '../../../components/SearchableSelect';
import AdminConfirmDialog from '../../../components/AdminConfirmDialog';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Parse taux string like "80%" or "80" into a number (80) */
function parseTaux(taux: string): number | null {
  if (!taux) return null;
  const cleaned = taux.replace('%', '').trim();
  const n = parseFloat(cleaned);
  return isNaN(n) ? null : n;
}

/** Compute part_cnss and part_assure from base and taux */
function computeParts(base: string, taux: string) {
  const baseNum = base ? parseFloat(base) : null;
  const tauxNum = parseTaux(taux);
  if (baseNum == null || tauxNum == null || isNaN(baseNum)) {
    return { inam_share: '', insured_share: '' };
  }
  const partCnss = Math.round(baseNum * tauxNum / 100);
  const partAssure = Math.round(baseNum - partCnss);
  return { inam_share: String(partCnss), insured_share: String(partAssure) };
}

// ---------------------------------------------------------------------------
// Publish status badge
// ---------------------------------------------------------------------------

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    published: 'bg-green-100 text-green-700',
    pending: 'bg-amber-100 text-amber-700',
    draft: 'bg-gray-100 text-gray-600',
  };
  const labels: Record<string, string> = {
    published: 'Publié',
    pending: 'En attente',
    draft: 'Brouillon',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium ${map[status] || map.draft}`}
    >
      {labels[status] || status}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Tarif inline edit row
// ---------------------------------------------------------------------------

interface TarifRowProps {
  tarif: Record<string, unknown>;
  onSaved: () => void;
  typePrestataireOptions: string[];
}

function TarifRow({ tarif, onSaved, typePrestataireOptions }: TarifRowProps) {
  const { hasRole } = useAdminAuth();
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [values, setValues] = useState({
    provider_type: String(tarif.provider_type ?? tarif.type_prestataire ?? ''),
    base_price: tarif.base_price != null ? String(tarif.base_price) : '',
    rate: String(tarif.rate ?? ''),
    inam_share: tarif.inam_share != null ? String(tarif.inam_share) : '',
    insured_share: tarif.insured_share != null ? String(tarif.insured_share) : '',
    start_date: String(tarif.start_date ?? ''),
    end_date: String(tarif.end_date ?? ''),
  });

  const updateWithAutoCalc = (patch: Partial<typeof values>) => {
    setValues((prev) => {
      const next = { ...prev, ...patch };
      if ('base_price' in patch || 'rate' in patch) {
        const computed = computeParts(next.base_price, next.rate);
        next.inam_share = computed.inam_share;
        next.insured_share = computed.insured_share;
      }
      return next;
    });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const data: Record<string, unknown> = {
        provider_type: values.provider_type || null,
        base_price: values.base_price ? Number(values.base_price) : null,
        rate: values.rate || null,
        inam_share: values.inam_share ? Number(values.inam_share) : null,
        insured_share: values.insured_share ? Number(values.insured_share) : null,
        start_date: values.start_date || null,
        end_date: values.end_date || null,
      };
      await adminUpdate('tarifs', tarif.id as number, data);
      setEditing(false);
      onSaved();
    } catch (err) {
      console.error('Save tarif error:', err);
    } finally {
      setSaving(false);
    }
  };

  const handlePublish = async () => {
    try {
      await adminPublish('tarifs', tarif.id as number);
      onSaved();
    } catch (err) {
      console.error('Publish tarif error:', err);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Supprimer ce tarif ?')) return;
    try {
      await adminDelete('tarifs', tarif.id as number);
      onSaved();
    } catch (err) {
      console.error('Delete tarif error:', err);
    }
  };

  const publishStatus = String(tarif.publish_status ?? 'draft');

  if (editing) {
    return (
      <tr className="border-b border-gray-100 bg-blue-50/30">
        <td className="px-3 py-2">
          <select
            title="Type prestataire"
            value={values.provider_type}
            onChange={(e) => updateWithAutoCalc({ provider_type: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">--</option>
            {typePrestataireOptions.map((o) => (
              <option key={o} value={o}>{o}</option>
            ))}
          </select>
        </td>
        <td className="px-3 py-2">
          <input type="number" step="any" title="Base remboursement" value={values.base_price}
            onChange={(e) => updateWithAutoCalc({ base_price: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1 text-sm text-right focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </td>
        <td className="px-3 py-2">
          <input type="text" title="Taux remboursement" value={values.rate}
            onChange={(e) => updateWithAutoCalc({ rate: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </td>
        <td className="px-3 py-2">
          <input type="number" step="any" title="Part CNSS" value={values.inam_share}
            readOnly
            className="w-full border border-gray-200 bg-gray-50 rounded px-2 py-1 text-sm text-right text-gray-500"
          />
        </td>
        <td className="px-3 py-2">
          <input type="number" step="any" title="Part assuré" value={values.insured_share}
            readOnly
            className="w-full border border-gray-200 bg-gray-50 rounded px-2 py-1 text-sm text-right text-gray-500"
          />
        </td>
        <td className="px-3 py-2">
          <input type="date" title="Date début" value={values.start_date}
            onChange={(e) => updateWithAutoCalc({ start_date: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </td>
        <td className="px-3 py-2">
          <input type="date" title="Date fin" value={values.end_date}
            onChange={(e) => updateWithAutoCalc({ end_date: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </td>
        <td className="px-3 py-2">
          <StatusBadge status={publishStatus} />
        </td>
        <td className="px-3 py-2">
          <div className="flex items-center gap-1 justify-end">
            <button type="button" title="Enregistrer" onClick={handleSave} disabled={saving}
              className="p-1 rounded hover:bg-green-100 text-green-600 disabled:opacity-50">
              <Save className="w-4 h-4" />
            </button>
            <button type="button" title="Annuler" onClick={() => setEditing(false)}
              className="p-1 rounded hover:bg-gray-100 text-gray-500">
              <X className="w-4 h-4" />
            </button>
          </div>
        </td>
      </tr>
    );
  }

  return (
    <tr className="border-b border-gray-100 hover:bg-gray-50">
      <td className="px-3 py-2.5 text-gray-900">{String(tarif.provider_type ?? tarif.type_prestataire ?? '-')}</td>
      <td className="px-3 py-2.5 text-right text-gray-900">
        {tarif.base_price != null ? Number(tarif.base_price).toLocaleString('fr-FR') : '-'}
      </td>
      <td className="px-3 py-2.5 text-gray-900">{String(tarif.rate ?? '-')}</td>
      <td className="px-3 py-2.5 text-right text-gray-900">
        {tarif.inam_share != null ? Number(tarif.inam_share).toLocaleString('fr-FR') : '-'}
      </td>
      <td className="px-3 py-2.5 text-right text-gray-900">
        {tarif.insured_share != null ? Number(tarif.insured_share).toLocaleString('fr-FR') : '-'}
      </td>
      <td className="px-3 py-2.5 text-gray-500 text-xs">{tarif.start_date ? String(tarif.start_date) : '-'}</td>
      <td className="px-3 py-2.5 text-gray-500 text-xs">{tarif.end_date ? String(tarif.end_date) : '-'}</td>
      <td className="px-3 py-2.5"><StatusBadge status={publishStatus} /></td>
      <td className="px-3 py-2.5">
        <div className="flex items-center gap-1 justify-end">
          {hasRole('admin', 'manager') && (
            <>
              <button type="button" title="Modifier" onClick={() => setEditing(true)}
                className="p-1 rounded hover:bg-gray-100 text-gray-500 hover:text-blue-600">
                <Pencil className="w-3.5 h-3.5" />
              </button>
              {publishStatus !== 'published' && (
                <button type="button" title="Valider / Publier" onClick={handlePublish}
                  className="p-1 rounded hover:bg-green-50 text-gray-500 hover:text-green-600">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                </button>
              )}
              <button type="button" title="Supprimer" onClick={handleDelete}
                className="p-1 rounded hover:bg-red-50 text-gray-500 hover:text-red-600">
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

// ---------------------------------------------------------------------------
// Add tarif form
// ---------------------------------------------------------------------------

interface AddTarifFormProps {
  entityType: string;
  entityCode: string;
  onSaved: () => void;
  onCancel: () => void;
  typePrestataireOptions: string[];
}

function AddTarifForm({ entityType, entityCode, onSaved, onCancel, typePrestataireOptions }: AddTarifFormProps) {
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [values, setValues] = useState({
    provider_type: '',
    base_price: '',
    rate: '80%',
    inam_share: '',
    insured_share: '',
    start_date: new Date().toISOString().split('T')[0],
    end_date: '',
  });

  const updateWithAutoCalc = (patch: Partial<typeof values>) => {
    setValues((prev) => {
      const next = { ...prev, ...patch };
      if ('base_price' in patch || 'rate' in patch) {
        const computed = computeParts(next.base_price, next.rate);
        next.inam_share = computed.inam_share;
        next.insured_share = computed.insured_share;
      }
      return next;
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const data: Record<string, unknown> = {
        entity_type: entityType,
        entity_code: entityCode,
        provider_type: values.provider_type || null,
        base_price: values.base_price ? Number(values.base_price) : null,
        rate: values.rate || null,
        inam_share: values.inam_share ? Number(values.inam_share) : null,
        insured_share: values.insured_share ? Number(values.insured_share) : null,
        start_date: values.start_date,
        end_date: values.end_date || null,
      };
      await adminCreate('tarifs', data);
      onSaved();
    } catch (err) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message || 'Erreur lors de la création';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="p-4 bg-blue-50/50 border-t border-blue-200">
      {error && (
        <div className="bg-red-50 text-red-700 text-sm px-3 py-2 rounded-lg border border-red-200 mb-3">
          {error}
        </div>
      )}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-3">
        <div>
          <label htmlFor="new-tarif-type" className="block text-xs font-medium text-gray-600 mb-1">Type prestataire</label>
          <select id="new-tarif-type" title="Type prestataire" value={values.provider_type}
            onChange={(e) => updateWithAutoCalc({ provider_type: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500">
            <option value="">--</option>
            {typePrestataireOptions.map((o) => (
              <option key={o} value={o}>{o}</option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="new-tarif-base" className="block text-xs font-medium text-gray-600 mb-1">Base remboursement</label>
          <input id="new-tarif-base" type="number" step="any" title="Base remboursement" value={values.base_price}
            onChange={(e) => updateWithAutoCalc({ base_price: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label htmlFor="new-tarif-taux" className="block text-xs font-medium text-gray-600 mb-1">Taux remboursement</label>
          <input id="new-tarif-taux" type="text" title="Taux remboursement" value={values.rate}
            onChange={(e) => updateWithAutoCalc({ rate: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label htmlFor="new-tarif-cnss" className="block text-xs font-medium text-gray-600 mb-1">Part CNSS</label>
          <input id="new-tarif-cnss" type="number" step="any" title="Part CNSS" value={values.inam_share}
            readOnly
            className="w-full border border-gray-200 bg-gray-50 rounded px-2 py-1.5 text-sm text-gray-500"
          />
        </div>
        <div>
          <label htmlFor="new-tarif-assure" className="block text-xs font-medium text-gray-600 mb-1">Part assuré</label>
          <input id="new-tarif-assure" type="number" step="any" title="Part assuré" value={values.insured_share}
            readOnly
            className="w-full border border-gray-200 bg-gray-50 rounded px-2 py-1.5 text-sm text-gray-500"
          />
        </div>
        <div>
          <label htmlFor="new-tarif-debut" className="block text-xs font-medium text-gray-600 mb-1">Date début *</label>
          <input id="new-tarif-debut" type="date" title="Date début" value={values.start_date} required
            onChange={(e) => updateWithAutoCalc({ start_date: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label htmlFor="new-tarif-fin" className="block text-xs font-medium text-gray-600 mb-1">Date fin</label>
          <input id="new-tarif-fin" type="date" title="Date fin" value={values.end_date}
            onChange={(e) => updateWithAutoCalc({ end_date: e.target.value })}
            className="w-full border border-gray-300 rounded px-2 py-1.5 text-sm focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button type="submit" disabled={saving}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors">
          <Save className="w-3.5 h-3.5" />
          {saving ? 'Enregistrement...' : 'Ajouter le tarif'}
        </button>
        <button type="button" onClick={onCancel}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:bg-gray-50 transition-colors">
          Annuler
        </button>
      </div>
    </form>
  );
}

// ---------------------------------------------------------------------------
// Tarifs section
// ---------------------------------------------------------------------------

function TarifsSection({
  entityType,
  entityCode,
}: {
  entityType: string;
  entityCode: string;
}) {
  const { hasRole } = useAdminAuth();
  const [tarifs, setTarifs] = useState<Record<string, unknown>[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddForm, setShowAddForm] = useState(false);
  const [typePrestataireOptions, setTypePrestataireOptions] = useState<string[]>([]);

  const fetchTarifs = useCallback(() => {
    if (!entityCode) {
      setTarifs([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    adminGetTarifHistory(entityType, entityCode)
      .then((data) => setTarifs(data))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [entityType, entityCode]);

  useEffect(() => {
    fetchTarifs();
  }, [fetchTarifs]);

  useEffect(() => {
    adminFetchOptions('/api/v2/db/types-prestataire')
      .then(setTypePrestataireOptions)
      .catch(() => {});
  }, []);

  const handleTarifSaved = () => {
    setShowAddForm(false);
    fetchTarifs();
  };

  if (loading) {
    return <div className="text-sm text-gray-400 py-4 px-5">Chargement des tarifs...</div>;
  }

  return (
    <div>
      {tarifs.length === 0 && !showAddForm ? (
        <div className="text-sm text-gray-400 py-6 px-5 text-center">
          Aucun tarif trouvé pour ce code.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-200 bg-gray-50">
                <th className="text-left px-3 py-2.5 font-medium text-gray-600">Type prestataire</th>
                <th className="text-right px-3 py-2.5 font-medium text-gray-600">Base remb.</th>
                <th className="text-left px-3 py-2.5 font-medium text-gray-600">Taux remb.</th>
                <th className="text-right px-3 py-2.5 font-medium text-gray-600">Part CNSS</th>
                <th className="text-right px-3 py-2.5 font-medium text-gray-600">Part assuré</th>
                <th className="text-left px-3 py-2.5 font-medium text-gray-600">Date début</th>
                <th className="text-left px-3 py-2.5 font-medium text-gray-600">Date fin</th>
                <th className="text-center px-3 py-2.5 font-medium text-gray-600">Statut</th>
                <th className="text-right px-3 py-2.5 font-medium text-gray-600 w-28">Actions</th>
              </tr>
            </thead>
            <tbody>
              {tarifs.map((t) => (
                <TarifRow
                  key={t.id as number}
                  tarif={t}
                  onSaved={fetchTarifs}
                  typePrestataireOptions={typePrestataireOptions}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {showAddForm ? (
        <AddTarifForm
          entityType={entityType}
          entityCode={entityCode}
          onSaved={handleTarifSaved}
          onCancel={() => setShowAddForm(false)}
          typePrestataireOptions={typePrestataireOptions}
        />
      ) : (
        hasRole('admin', 'manager') && (
          <div className="px-5 py-3 border-t border-gray-200">
            <button type="button" onClick={() => setShowAddForm(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-blue-600 hover:bg-blue-50 rounded-lg transition-colors">
              <Plus className="w-4 h-4" />
              Ajouter un tarif
            </button>
          </div>
        )
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Detail page
// ---------------------------------------------------------------------------

export default function AdminDataDetailPage() {
  const params = useParams();
  const router = useRouter();
  const modelSlug = params.model as string;
  const itemId = Number(params.id);
  const config = getModelConfig(modelSlug);
  const { hasRole } = useAdminAuth();

  const [item, setItem] = useState<Record<string, unknown> | null>(null);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [neighbors, setNeighbors] = useState<{ prev_id: number | null; next_id: number | null }>({ prev_id: null, next_id: null });

  // Confirm dialog
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmAction, setConfirmAction] = useState<'delete' | 'reject'>('delete');

  const fetchItem = useCallback(async () => {
    if (!config) return;
    setLoading(true);
    try {
      const [data, nb] = await Promise.all([
        adminGet(modelSlug, itemId),
        adminGetNeighbors(modelSlug, itemId).catch(() => ({ prev_id: null, next_id: null })),
      ]);
      setItem(data);
      setNeighbors(nb);
      // Populate form values
      const v: Record<string, unknown> = {};
      config.formFields.forEach((f) => {
        const raw = data[f.key];
        if (f.type === 'json') {
          v[f.key] =
            raw != null && typeof raw === 'object'
              ? JSON.stringify(raw, null, 2)
              : raw != null
              ? String(raw)
              : '';
        } else {
          v[f.key] = raw ?? (f.type === 'boolean' ? false : '');
        }
      });
      setValues(v);
    } catch {
      setError('Impossible de charger cet enregistrement.');
    } finally {
      setLoading(false);
    }
  }, [config, modelSlug, itemId]);

  useEffect(() => {
    fetchItem();
  }, [fetchItem]);

  if (!config) {
    return (
      <div className="text-center py-20">
        <p className="text-lg text-gray-500">
          Modèle &quot;{modelSlug}&quot; non trouvé
        </p>
      </div>
    );
  }

  const handleChange = (key: string, value: unknown) => {
    setValues((prev) => ({ ...prev, [key]: value }));
    setSuccess('');
  };

  const buildFormData = () => {
    const data: Record<string, unknown> = {};
    config.formFields.forEach((f) => {
      const val = values[f.key];
      if (f.type === 'number' && val !== '' && val != null) {
        data[f.key] = Number(val);
      } else if (f.type === 'boolean') {
        data[f.key] = !!val;
      } else if (f.type === 'json') {
        try {
          data[f.key] = val ? JSON.parse(String(val)) : null;
        } catch {
          data[f.key] = val || null;
        }
      } else {
        data[f.key] = val;
      }
    });
    return data;
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      const updated = await adminUpdate(modelSlug, itemId, buildFormData());
      setItem(updated);
      setSuccess('Enregistré avec succès');
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message || 'Erreur lors de la sauvegarde';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleSaveAndPublish = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      await adminUpdate(modelSlug, itemId, buildFormData());
      const published = await adminPublish(modelSlug, itemId);
      setItem(published);
      setSuccess('Enregistré et publié avec succès');
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message || 'Erreur lors de la sauvegarde';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handlePublish = async () => {
    try {
      const updated = await adminPublish(modelSlug, itemId);
      setItem(updated);
      setSuccess('Publié avec succès');
    } catch {
      setError('Erreur lors de la publication');
    }
  };

  const handleConfirm = async (reason?: string) => {
    try {
      if (confirmAction === 'delete') {
        await adminDelete(modelSlug, itemId);
        setConfirmOpen(false);
        router.push(`/admin/data/${modelSlug}`);
        return;
      }
      const updated = await adminReject(modelSlug, itemId, reason);
      setItem(updated);
      setConfirmOpen(false);
      setSuccess('Rejeté — remis en brouillon');
    } catch {
      setError(
        confirmAction === 'delete'
          ? 'Erreur lors de la suppression'
          : 'Erreur lors du rejet'
      );
    }
  };

  const publishStatus = String(item?.publish_status ?? 'draft');
  const entityCode = config.tarif
    ? String(item?.[config.tarif.codeField] ?? '')
    : '';

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          title="Retour à la liste"
          onClick={() => router.push(`/admin/data/${modelSlug}`)}
          className="p-2 rounded-lg hover:bg-gray-100 text-gray-500"
        >
          <ArrowLeft className="w-5 h-5" />
        </button>

        {/* Prev / Next navigation */}
        <div className="flex items-center gap-1">
          <button
            type="button"
            title="Précédent"
            disabled={!neighbors.prev_id}
            onClick={() => neighbors.prev_id && router.push(`/admin/data/${modelSlug}/${neighbors.prev_id}`)}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          <button
            type="button"
            title="Suivant"
            disabled={!neighbors.next_id}
            onClick={() => neighbors.next_id && router.push(`/admin/data/${modelSlug}/${neighbors.next_id}`)}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-500 disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>

        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold text-gray-900 truncate">
            {config.label} #{itemId}
          </h1>
          <div className="flex items-center gap-2 mt-1">
            {!loading && <StatusBadge status={publishStatus} />}
          </div>
        </div>

        {!loading && hasRole('admin', 'manager') && (
          <div className="flex items-center gap-2 shrink-0">
            {publishStatus !== 'published' && (
              <button
                type="button"
                onClick={handlePublish}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-green-600 text-white text-sm font-semibold rounded-lg hover:bg-green-700 transition-colors"
              >
                <CheckCircle2 className="w-4 h-4" />
                Valider
              </button>
            )}
            {publishStatus === 'pending' && (
              <button
                type="button"
                onClick={() => {
                  setConfirmAction('reject');
                  setConfirmOpen(true);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-amber-500 text-white text-sm font-semibold rounded-lg hover:bg-amber-600 transition-colors"
              >
                <XCircle className="w-4 h-4" />
                Rejeter
              </button>
            )}
            {config.canDelete !== false && (
              <button
                type="button"
                onClick={() => {
                  setConfirmAction('delete');
                  setConfirmOpen(true);
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 bg-red-600 text-white text-sm font-semibold rounded-lg hover:bg-red-700 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
                Supprimer
              </button>
            )}
          </div>
        )}
      </div>

      {loading ? (
        <div className="text-center py-16 text-gray-400">Chargement...</div>
      ) : (
        <>
          {/* Form */}
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-5 py-4 border-b border-gray-200">
              <h2 className="font-semibold text-gray-900">Détails</h2>
            </div>

            <form onSubmit={handleSave} className="p-5 space-y-5">
              {error && (
                <div className="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
                  {error}
                </div>
              )}
              {success && (
                <div className="bg-green-50 text-green-700 text-sm px-4 py-3 rounded-lg border border-green-200">
                  {success}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                {config.formFields.map((field) => (
                  <div
                    key={field.key}
                    className={
                      field.type === 'textarea' || field.type === 'json'
                        ? 'md:col-span-2'
                        : ''
                    }
                  >
                    <label
                      htmlFor={`field-${field.key}`}
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      {field.label}
                      {field.required && (
                        <span className="text-red-500 ml-0.5">*</span>
                      )}
                    </label>

                    {field.type === 'json' ? (
                      <textarea
                        id={`field-${field.key}`}
                        value={String(values[field.key] ?? '')}
                        onChange={(e) => handleChange(field.key, e.target.value)}
                        rows={5}
                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="{}"
                      />
                    ) : field.type === 'textarea' ? (
                      <textarea
                        id={`field-${field.key}`}
                        value={String(values[field.key] ?? '')}
                        onChange={(e) => handleChange(field.key, e.target.value)}
                        required={field.required}
                        rows={3}
                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    ) : field.type === 'boolean' ? (
                      <label className="flex items-center gap-2 cursor-pointer mt-1">
                        <input
                          id={`field-${field.key}`}
                          type="checkbox"
                          checked={!!values[field.key]}
                          onChange={(e) =>
                            handleChange(field.key, e.target.checked)
                          }
                          className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                        />
                        <span className="text-sm text-gray-600">Oui</span>
                      </label>
                    ) : field.type === 'searchable-select' ? (
                      <SearchableSelect
                        id={`field-${field.key}`}
                        value={String(values[field.key] ?? '')}
                        onChange={(v) => handleChange(field.key, v)}
                        optionsEndpoint={field.optionsEndpoint}
                        staticOptions={field.options}
                        required={field.required}
                      />
                    ) : field.type === 'select' && field.options ? (
                      <select
                        id={`field-${field.key}`}
                        value={String(values[field.key] ?? '')}
                        onChange={(e) =>
                          handleChange(field.key, e.target.value)
                        }
                        required={field.required}
                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      >
                        <option value="">-- Choisir --</option>
                        {field.options.map((o) => {
                          const value = typeof o === 'string' ? o : o.value;
                          const label = typeof o === 'string' ? o : o.label;
                          return (
                            <option key={value} value={value}>
                              {label}
                            </option>
                          );
                        })}
                      </select>
                    ) : (
                      <input
                        id={`field-${field.key}`}
                        type={field.type === 'number' ? 'number' : 'text'}
                        step={field.type === 'number' ? 'any' : undefined}
                        value={String(values[field.key] ?? '')}
                        onChange={(e) =>
                          handleChange(field.key, e.target.value)
                        }
                        required={field.required}
                        className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                    )}
                  </div>
                ))}
              </div>

              <div className="flex items-center gap-3 pt-2">
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-blue-600 text-white text-sm font-semibold rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
                >
                  <Save className="w-4 h-4" />
                  {saving ? 'Enregistrement...' : 'Enregistrer'}
                </button>
                {hasRole('admin', 'manager') && (
                  <button
                    type="button"
                    disabled={saving}
                    onClick={handleSaveAndPublish}
                    className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-green-600 text-white text-sm font-semibold rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    {saving ? 'Enregistrement...' : 'Enregistrer et valider'}
                  </button>
                )}
              </div>
            </form>
          </div>

          {/* Tarifs section — only for models with tarif config */}
          {config.tarif && entityCode && (
            <div className="bg-white rounded-xl border border-gray-200">
              <div className="px-5 py-4 border-b border-gray-200">
                <h2 className="font-semibold text-gray-900">
                  Tarifs ({config.tarif.entityType === 'acte' ? 'Acte' : 'Médicament'}: {entityCode})
                </h2>
              </div>
              <TarifsSection
                entityType={config.tarif.entityType}
                entityCode={entityCode}
              />
            </div>
          )}
        </>
      )}

      <AdminConfirmDialog
        open={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={handleConfirm}
        title={confirmAction === 'delete' ? 'Supprimer' : 'Rejeter'}
        message={
          confirmAction === 'delete'
            ? 'Êtes-vous sûr de vouloir supprimer cet enregistrement ? Cette action est irréversible.'
            : 'Êtes-vous sûr de vouloir rejeter cet enregistrement ? Il sera remis en brouillon.'
        }
        confirmLabel={confirmAction === 'delete' ? 'Supprimer' : 'Rejeter'}
        confirmColor={confirmAction === 'delete' ? 'red' : 'blue'}
        showReasonField={confirmAction === 'reject'}
      />
    </div>
  );
}
