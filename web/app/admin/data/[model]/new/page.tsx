'use client';

import { useState } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { ArrowLeft, Save, CheckCircle2 } from 'lucide-react';
import { getModelConfig } from '@/lib/admin-model-registry';
import { adminCreate, adminPublish } from '@/lib/admin-api';
import { useAdminAuth } from '../../../context';
import SearchableSelect from '../../../components/SearchableSelect';

export default function AdminDataNewPage() {
  const params = useParams();
  const router = useRouter();
  const modelSlug = params.model as string;
  const config = getModelConfig(modelSlug);
  const { hasRole } = useAdminAuth();

  const [values, setValues] = useState<Record<string, unknown>>(() => {
    if (!config) return {};
    const v: Record<string, unknown> = {};
    config.formFields.forEach((f) => {
      v[f.key] = f.type === 'boolean' ? false : '';
    });
    return v;
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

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

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      await adminCreate(modelSlug, buildFormData());
      router.push(`/admin/data/${modelSlug}`);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message || 'Erreur lors de la création';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleCreateAndPublish = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      const created = await adminCreate(modelSlug, buildFormData());
      await adminPublish(modelSlug, created.id as number);
      router.push(`/admin/data/${modelSlug}`);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message || 'Erreur lors de la création';
      setError(msg);
    } finally {
      setSaving(false);
    }
  };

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
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold text-gray-900">
            Nouveau {config.label}
          </h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Remplissez les champs ci-dessous pour créer un nouvel enregistrement
          </p>
        </div>
      </div>

      {/* Form */}
      <div className="bg-white rounded-xl border border-gray-200">
        <div className="px-5 py-4 border-b border-gray-200">
          <h2 className="font-semibold text-gray-900">Détails</h2>
        </div>

        <form onSubmit={handleCreate} className="p-5 space-y-5">
          {error && (
            <div className="bg-red-50 text-red-700 text-sm px-4 py-3 rounded-lg border border-red-200">
              {error}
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
              {saving ? 'Création...' : 'Créer'}
            </button>
            {hasRole('admin', 'manager') && (
              <button
                type="button"
                disabled={saving}
                onClick={handleCreateAndPublish}
                className="inline-flex items-center gap-1.5 px-5 py-2.5 bg-green-600 text-white text-sm font-semibold rounded-lg hover:bg-green-700 disabled:opacity-50 transition-colors"
              >
                <CheckCircle2 className="w-4 h-4" />
                {saving ? 'Création...' : 'Créer et publier'}
              </button>
            )}
            <button
              type="button"
              onClick={() => router.push(`/admin/data/${modelSlug}`)}
              className="px-5 py-2.5 text-sm text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
            >
              Annuler
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
