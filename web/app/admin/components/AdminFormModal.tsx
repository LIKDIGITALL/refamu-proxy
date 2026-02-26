'use client';

import { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import { FormFieldDef } from '@/lib/admin-model-registry';
import { adminCreate, adminUpdate } from '@/lib/admin-api';
import SearchableSelect from './SearchableSelect';

interface AdminFormModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  modelSlug: string;
  modelLabel: string;
  fields: FormFieldDef[];
  editItem?: Record<string, unknown> | null;
}

export default function AdminFormModal({
  open,
  onClose,
  onSaved,
  modelSlug,
  modelLabel,
  fields,
  editItem,
}: AdminFormModalProps) {
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const isEdit = !!editItem;

  useEffect(() => {
    if (editItem) {
      const v: Record<string, unknown> = {};
      fields.forEach((f) => {
        const raw = editItem[f.key];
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
    } else {
      const v: Record<string, unknown> = {};
      fields.forEach((f) => {
        v[f.key] = f.type === 'boolean' ? false : '';
      });
      setValues(v);
    }
    setError('');
  }, [editItem, fields, open]);

  if (!open) return null;

  const handleChange = (key: string, value: unknown) => {
    setValues((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const data: Record<string, unknown> = {};
      fields.forEach((f) => {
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

      if (isEdit) {
        await adminUpdate(modelSlug, editItem!.id as number, data);
      } else {
        await adminCreate(modelSlug, data);
      }
      onSaved();
      onClose();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Erreur lors de la sauvegarde';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className="fixed inset-0 bg-black/50 z-50" onClick={onClose} />
      <div className="fixed inset-0 z-50 flex items-start justify-center pt-10 px-4 overflow-y-auto">
        <div className="bg-white rounded-xl shadow-xl w-full max-w-lg mb-10" onClick={(e) => e.stopPropagation()}>
          {/* Header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
            <h2 className="text-lg font-semibold text-gray-900">
              {isEdit ? `Modifier ${modelLabel}` : `Nouveau ${modelLabel}`}
            </h2>
            <button
              type="button"
              title="Fermer"
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="p-5 space-y-4">
            {error && (
              <div className="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
                {error}
              </div>
            )}

            {fields.map((field) => (
              <div key={field.key}>
                <label
                  htmlFor={`field-${field.key}`}
                  className="block text-sm font-medium text-gray-700 mb-1"
                >
                  {field.label}
                  {field.required && <span className="text-red-500 ml-0.5">*</span>}
                </label>

                {field.type === 'json' ? (
                  <textarea
                    id={`field-${field.key}`}
                    value={String(values[field.key] ?? '')}
                    onChange={(e) => handleChange(field.key, e.target.value)}
                    rows={4}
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
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input
                      id={`field-${field.key}`}
                      type="checkbox"
                      checked={!!values[field.key]}
                      onChange={(e) => handleChange(field.key, e.target.checked)}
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
                    onChange={(e) => handleChange(field.key, e.target.value)}
                    required={field.required}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value="">-- Choisir --</option>
                    {field.options.map((o) => (
                      <option key={o} value={o}>
                        {o}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id={`field-${field.key}`}
                    type={field.type === 'number' ? 'number' : 'text'}
                    step={field.type === 'number' ? 'any' : undefined}
                    value={String(values[field.key] ?? '')}
                    onChange={(e) => handleChange(field.key, e.target.value)}
                    required={field.required}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                )}
              </div>
            ))}

            {/* Actions */}
            <div className="flex justify-end gap-3 pt-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
              >
                Annuler
              </button>
              <button
                type="submit"
                disabled={saving}
                className="px-4 py-2 text-sm bg-blue-600 text-white rounded-lg font-semibold hover:bg-blue-700 disabled:opacity-50 transition-colors"
              >
                {saving ? 'Enregistrement...' : isEdit ? 'Enregistrer' : 'Créer'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </>
  );
}
