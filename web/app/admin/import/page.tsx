'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import Link from 'next/link';
import {
  Upload, FileSpreadsheet, ArrowRight, ArrowLeft, Check, X, AlertTriangle,
  Loader2, Download, Eye, RotateCcw, Ban, Key, CheckCircle2, XCircle,
  ChevronDown, RefreshCw, Plus, Trash2, PenLine,
} from 'lucide-react';
import { MODEL_REGISTRY } from '@/lib/admin-model-registry';
import {
  adminImportUpload, adminImportStart, adminImportStatus,
  adminImportCancel, getImportProgressUrl,
  type ImportUploadResult, type ImportProgressEvent,
} from '@/lib/admin-api';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

type Step = 1 | 2 | 3 | 4 | 5;

const STEP_LABELS = [
  'Fichier',
  'Mapping',
  'Aperçu',
  'Import',
  'Résultats',
];

const CHUNK_OPTIONS = [50, 100, 200, 500];

// ---------------------------------------------------------------------------
// Searchable select (combobox) for column mapping
// ---------------------------------------------------------------------------

interface SearchableSelectOption {
  value: string;
  label: string;
  badge?: string;
}

function SearchableSelect({
  options,
  value,
  onChange,
  placeholder = '— Ignorer —',
  className = '',
}: {
  options: SearchableSelectOption[];
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Close on outside click
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
        setSearch('');
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const filtered = options.filter(o =>
    o.label.toLowerCase().includes(search.toLowerCase()) ||
    o.value.toLowerCase().includes(search.toLowerCase())
  );

  const selectedOption = options.find(o => o.value === value);
  const displayLabel = selectedOption ? selectedOption.label + (selectedOption.badge ? ` ${selectedOption.badge}` : '') : placeholder;

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      <button
        type="button"
        onClick={() => { setOpen(!open); setSearch(''); setTimeout(() => inputRef.current?.focus(), 0); }}
        className={`w-full flex items-center justify-between border rounded-md px-2 py-1 text-sm text-left transition-colors ${
          value ? 'border-gray-300 bg-white text-gray-900' : 'border-gray-300 bg-white text-gray-400'
        } ${open ? 'ring-2 ring-blue-500 border-blue-500' : 'hover:border-gray-400'}`}
      >
        <span className="truncate">{displayLabel}</span>
        <ChevronDown className={`w-3.5 h-3.5 shrink-0 ml-1 text-gray-400 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-64 flex flex-col">
          <div className="p-1.5 border-b border-gray-100">
            <input
              ref={inputRef}
              type="text"
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Rechercher..."
              className="w-full border border-gray-200 rounded px-2 py-1 text-sm focus:outline-none focus:ring-1 focus:ring-blue-400"
            />
          </div>
          <div className="overflow-y-auto flex-1">
            <button
              type="button"
              onClick={() => { onChange(''); setOpen(false); setSearch(''); }}
              className={`w-full text-left px-3 py-1.5 text-sm hover:bg-gray-50 transition-colors ${
                !value ? 'bg-blue-50 text-blue-700 font-medium' : 'text-gray-400'
              }`}
            >
              {placeholder}
            </button>
            {filtered.map(o => (
              <button
                key={o.value}
                type="button"
                onClick={() => { onChange(o.value); setOpen(false); setSearch(''); }}
                className={`w-full text-left px-3 py-1.5 text-sm hover:bg-blue-50 hover:text-blue-700 transition-colors flex items-center gap-2 ${
                  o.value === value ? 'bg-blue-50 text-blue-700 font-medium' : 'text-gray-700'
                }`}
              >
                <span className="truncate flex-1">{o.label}</span>
                {o.badge && <span className="text-[10px] font-bold text-blue-500 bg-blue-100 px-1.5 py-0.5 rounded shrink-0">{o.badge}</span>}
                {o.value === value && <Check className="w-3.5 h-3.5 text-blue-600 shrink-0" />}
              </button>
            ))}
            {filtered.length === 0 && (
              <div className="px-3 py-3 text-xs text-gray-400 text-center">Aucun résultat</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Wizard stepper
// ---------------------------------------------------------------------------

function WizardStepper({ current, total = 5 }: { current: Step; total?: number }) {
  return (
    <div className="flex items-center gap-1 mb-6">
      {Array.from({ length: total }, (_, i) => {
        const step = i + 1;
        const isActive = step === current;
        const isDone = step < current;
        return (
          <div key={step} className="flex items-center gap-1 flex-1">
            <div className={`flex items-center justify-center w-8 h-8 rounded-full text-xs font-bold shrink-0 ${
              isDone ? 'bg-green-500 text-white'
                : isActive ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-500'
            }`}>
              {isDone ? <Check className="w-4 h-4" /> : step}
            </div>
            <span className={`text-xs font-medium hidden sm:inline ${
              isActive ? 'text-blue-700' : isDone ? 'text-green-700' : 'text-gray-400'
            }`}>
              {STEP_LABELS[i]}
            </span>
            {i < total - 1 && <div className={`flex-1 h-0.5 mx-1 ${isDone ? 'bg-green-400' : 'bg-gray-200'}`} />}
          </div>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 1 — Model selection & file upload
// ---------------------------------------------------------------------------

function StepUpload({
  onUploaded,
}: {
  onUploaded: (result: ImportUploadResult, model: string, chunkSize: number) => void;
}) {
  const [selectedModel, setSelectedModel] = useState('');
  const [chunkSize, setChunkSize] = useState(200);
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const groups = [
    { label: 'CNSS', models: Object.values(MODEL_REGISTRY).filter(m => m.group === 'cnss') },
    { label: 'TNS', models: Object.values(MODEL_REGISTRY).filter(m => m.group === 'tns') },
    { label: 'Patients', models: Object.values(MODEL_REGISTRY).filter(m => m.group === 'patients') },
    { label: 'Référentiels', models: Object.values(MODEL_REGISTRY).filter(m => m.group === 'referentiels') },
  ];

  const handleUpload = async () => {
    if (!selectedModel || !file) return;
    setLoading(true);
    setError('');
    try {
      const result = await adminImportUpload(file, selectedModel, chunkSize);
      onUploaded(result, selectedModel, chunkSize);
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { message?: string } } })?.response?.data?.message
        || (e as Error)?.message || 'Erreur lors de l\'upload';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto space-y-6">
      <div className="text-center">
        <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-blue-50 mb-4">
          <Upload className="w-8 h-8 text-blue-600" />
        </div>
        <h2 className="text-lg font-bold text-gray-900">Import de données</h2>
        <p className="text-sm text-gray-500 mt-1">Sélectionnez le référentiel cible et le fichier à importer</p>
      </div>

      {/* Model selector */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Référentiel cible</label>
        <select
          value={selectedModel}
          onChange={e => setSelectedModel(e.target.value)}
          className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
        >
          <option value="">— Choisir un référentiel —</option>
          {groups.map(g => (
            <optgroup key={g.label} label={g.label}>
              {g.models.map(m => (
                <option key={m.slug} value={m.slug}>{m.labelPlural}</option>
              ))}
            </optgroup>
          ))}
        </select>
      </div>

      {/* File input */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Fichier (Excel ou CSV)</label>
        <div className="relative">
          <input
            type="file"
            accept=".xlsx,.xls,.csv"
            onChange={e => setFile(e.target.files?.[0] || null)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm file:mr-3 file:py-1 file:px-3 file:rounded-md file:border-0 file:bg-blue-50 file:text-blue-700 file:text-sm file:font-medium hover:file:bg-blue-100"
          />
        </div>
        {file && (
          <p className="mt-1 text-xs text-gray-500 flex items-center gap-1">
            <FileSpreadsheet className="w-3 h-3" />
            {file.name} ({(file.size / 1024).toFixed(1)} Ko)
          </p>
        )}
      </div>

      {/* Chunk size */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Taille des chunks</label>
        <div className="flex gap-2">
          {CHUNK_OPTIONS.map(size => (
            <button
              key={size}
              type="button"
              onClick={() => setChunkSize(size)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                chunkSize === size
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
              }`}
            >
              {size}
            </button>
          ))}
        </div>
        <p className="mt-1 text-xs text-gray-400">Nombre de lignes traitées par lot (commit)</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
          {error}
        </div>
      )}

      <button
        type="button"
        disabled={!selectedModel || !file || loading}
        onClick={handleUpload}
        className="w-full flex items-center justify-center gap-2 bg-blue-600 text-white px-4 py-2.5 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
      >
        {loading ? (
          <><Loader2 className="w-4 h-4 animate-spin" /> Analyse en cours...</>
        ) : (
          <><Eye className="w-4 h-4" /> Analyser le fichier</>
        )}
      </button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 2 — Column mapping
// ---------------------------------------------------------------------------

function StepMapping({
  uploadResult,
  modelSlug,
  onConfirm,
  onBack,
}: {
  uploadResult: ImportUploadResult;
  modelSlug: string;
  onConfirm: (mapping: Record<string, string>, staticValues: Record<string, string>) => void;
  onBack: () => void;
}) {
  const [mapping, setMapping] = useState<Record<string, string>>(uploadResult.suggested_mapping);
  const [staticValues, setStaticValues] = useState<Record<string, string>>({});
  const [showStaticForm, setShowStaticForm] = useState(false);
  const [newStaticField, setNewStaticField] = useState('');
  const [newStaticValue, setNewStaticValue] = useState('');
  const modelConfig = MODEL_REGISTRY[modelSlug];
  const firstRow = uploadResult.preview_rows[0] || {};

  const setColumnMapping = (fileCol: string, apiKey: string) => {
    setMapping(prev => ({ ...prev, [fileCol]: apiKey }));
  };

  const addStaticValue = () => {
    if (!newStaticField || !newStaticValue.trim()) return;
    setStaticValues(prev => ({ ...prev, [newStaticField]: newStaticValue.trim() }));
    setNewStaticField('');
    setNewStaticValue('');
    setShowStaticForm(false);
  };

  const removeStaticValue = (apiKey: string) => {
    setStaticValues(prev => {
      const next = { ...prev };
      delete next[apiKey];
      return next;
    });
  };

  const mappedTargets = new Set(Object.values(mapping).filter(Boolean));
  const staticKeys = new Set(Object.keys(staticValues));
  const coveredKeys = new Set([...mappedTargets, ...staticKeys]);
  const unmappedKeys = uploadResult.upsert_keys.filter(k => !coveredKeys.has(k));
  const duplicates = Object.values(mapping).filter((v, i, arr) => v && arr.indexOf(v) !== i);

  // Fields available for static values (not already mapped from file and not already static)
  const availableForStatic = uploadResult.model_fields.filter(
    f => !mappedTargets.has(f.key) && !staticKeys.has(f.key)
  );

  const fieldLabelMap: Record<string, string> = {};
  for (const f of uploadResult.model_fields) {
    fieldLabelMap[f.key] = f.label;
  }
  const selectedStaticFieldConfig = modelConfig?.formFields.find((field) => field.key === newStaticField);
  const selectedStaticOptions = selectedStaticFieldConfig?.options || [];

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-gray-900">Mapping des colonnes</h2>
          <p className="text-sm text-gray-500">
            Associez chaque colonne du fichier à un champ de <strong>{modelConfig?.labelPlural}</strong>
          </p>
        </div>
        <span className="text-xs text-gray-400">{uploadResult.total_rows} lignes</span>
      </div>

      {unmappedKeys.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 text-sm text-amber-800 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
          <span>Clé(s) unique(s) non mappée(s): <strong>{unmappedKeys.join(', ')}</strong></span>
        </div>
      )}

      {duplicates.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 text-sm text-red-700 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
          <span>Colonnes en doublon: {duplicates.join(', ')}</span>
        </div>
      )}

      {/* Column mapping table */}
      <div className="border border-gray-200 rounded-lg">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              <th className="text-left px-4 py-2 font-medium text-gray-600">Colonne fichier</th>
              <th className="text-left px-4 py-2 font-medium text-gray-600 w-12">Aperçu</th>
              <th className="text-left px-4 py-2 font-medium text-gray-600">Champ cible</th>
              <th className="w-8" />
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {uploadResult.file_columns.map(fileCol => {
              const currentTarget = mapping[fileCol] || '';
              const isKey = uploadResult.upsert_keys.includes(currentTarget);
              const isDuplicate = currentTarget && duplicates.includes(currentTarget);
              return (
                <tr key={fileCol} className={isDuplicate ? 'bg-red-50' : ''}>
                  <td className="px-4 py-2 font-mono text-xs text-gray-700">{fileCol}</td>
                  <td className="px-4 py-2 text-xs text-gray-400 max-w-[120px] truncate">
                    {firstRow[fileCol] || '—'}
                  </td>
                  <td className="px-4 py-2">
                    <SearchableSelect
                      value={currentTarget}
                      onChange={val => setColumnMapping(fileCol, val)}
                      className={isKey ? '[&>button]:border-blue-400 [&>button]:bg-blue-50' : ''}
                      options={uploadResult.model_fields.map(field => ({
                        value: field.key,
                        label: field.label,
                        badge: field.is_upsert_key ? 'clé' : undefined,
                      }))}
                    />
                  </td>
                  <td className="px-2">
                    {isKey && <Key className="w-3.5 h-3.5 text-blue-500" />}
                    {!currentTarget && <span className="text-gray-300">—</span>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Static values section */}
      <div className="border border-gray-200 rounded-lg overflow-hidden">
        <div className="bg-purple-50 border-b border-gray-200 px-4 py-2 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <PenLine className="w-4 h-4 text-purple-600" />
            <span className="text-sm font-medium text-purple-800">Valeurs statiques</span>
            <span className="text-xs text-purple-500">Appliquées à toutes les lignes</span>
          </div>
          {availableForStatic.length > 0 && (
            <button
              type="button"
              onClick={() => setShowStaticForm(true)}
              className="flex items-center gap-1 text-xs text-purple-700 hover:text-purple-900 font-medium"
            >
              <Plus className="w-3.5 h-3.5" /> Ajouter
            </button>
          )}
        </div>

        {Object.keys(staticValues).length > 0 && (
          <div className="divide-y divide-gray-100">
            {Object.entries(staticValues).map(([apiKey, value]) => (
              <div key={apiKey} className="flex items-center gap-3 px-4 py-2 bg-purple-50/30">
                <span className="text-sm font-medium text-gray-700 min-w-[140px]">
                  {fieldLabelMap[apiKey] || apiKey}
                </span>
                <span className="text-xs text-gray-400">=</span>
                <span className="text-sm text-purple-700 font-mono bg-purple-100 px-2 py-0.5 rounded flex-1">
                  {value}
                </span>
                {uploadResult.upsert_keys.includes(apiKey) && (
                  <Key className="w-3.5 h-3.5 text-blue-500 shrink-0" />
                )}
                <button
                  type="button"
                  onClick={() => removeStaticValue(apiKey)}
                  className="p-1 text-gray-400 hover:text-red-500 transition-colors"
                  title="Supprimer"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}

        {showStaticForm && (
          <div className="px-4 py-3 bg-white border-t border-gray-100 flex items-end gap-2">
            <div className="flex-1">
              <label className="block text-xs text-gray-500 mb-1">Champ</label>
              <SearchableSelect
                value={newStaticField}
                onChange={val => setNewStaticField(val)}
                placeholder="— Choisir —"
                options={availableForStatic.map(f => ({
                  value: f.key,
                  label: f.label,
                  badge: f.is_upsert_key ? 'clé' : undefined,
                }))}
              />
            </div>
            <div className="flex-1">
              <label className="block text-xs text-gray-500 mb-1">Valeur</label>
              {selectedStaticOptions.length > 0 ? (
                <select
                  value={newStaticValue}
                  onChange={e => setNewStaticValue(e.target.value)}
                  className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-sm"
                >
                  <option value="">— Choisir —</option>
                  {selectedStaticOptions.map((option) => {
                    const value = typeof option === 'string' ? option : option.value;
                    const label = typeof option === 'string' ? option : option.label;
                    return (
                      <option key={value} value={value}>{label}</option>
                    );
                  })}
                </select>
              ) : (
                <input
                  type="text"
                  value={newStaticValue}
                  onChange={e => setNewStaticValue(e.target.value)}
                  placeholder="Valeur pour toutes les lignes"
                  className="w-full border border-gray-300 rounded-md px-2 py-1.5 text-sm"
                  onKeyDown={e => { if (e.key === 'Enter') addStaticValue(); }}
                />
              )}
            </div>
            <button
              type="button"
              title="Confirmer"
              onClick={addStaticValue}
              disabled={!newStaticField || !newStaticValue.trim()}
              className="px-3 py-1.5 bg-purple-600 text-white rounded-md text-sm font-medium hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <Check className="w-4 h-4" />
            </button>
            <button
              type="button"
              title="Annuler"
              onClick={() => { setShowStaticForm(false); setNewStaticField(''); setNewStaticValue(''); }}
              className="px-2 py-1.5 text-gray-400 hover:text-gray-600"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {Object.keys(staticValues).length === 0 && !showStaticForm && (
          <div className="px-4 py-3 text-xs text-gray-400 text-center">
            Aucune valeur statique. Utilisez cette section pour remplir un champ avec la même valeur sur toutes les lignes.
          </div>
        )}
      </div>

      <div className="flex items-center justify-between pt-2">
        <button
          type="button"
          onClick={onBack}
          className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900"
        >
          <ArrowLeft className="w-4 h-4" /> Retour
        </button>
        <button
          type="button"
          disabled={unmappedKeys.length > 0 || duplicates.length > 0}
          onClick={() => onConfirm(mapping, staticValues)}
          className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          Aperçu <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 3 — Preview
// ---------------------------------------------------------------------------

function StepPreview({
  uploadResult,
  mapping,
  staticValues,
  modelSlug,
  onStart,
  onBack,
}: {
  uploadResult: ImportUploadResult;
  mapping: Record<string, string>;
  staticValues: Record<string, string>;
  modelSlug: string;
  onStart: () => void;
  onBack: () => void;
}) {
  const [loading, setLoading] = useState(false);
  const modelConfig = MODEL_REGISTRY[modelSlug];

  // Build mapped columns (file_col -> api_key) that have a target
  const mappedCols = Object.entries(mapping).filter(([, v]) => v);
  const staticEntries = Object.entries(staticValues).filter(([, v]) => v);
  const fieldLabelMap: Record<string, string> = {};
  for (const f of uploadResult.model_fields) {
    fieldLabelMap[f.key] = f.label;
  }

  const previewRows = uploadResult.preview_rows;
  const upsertKeys = new Set(uploadResult.upsert_keys);

  // Validate preview rows (static values satisfy upsert keys too)
  const staticKeySet = new Set(Object.keys(staticValues));
  const rowValidation = previewRows.map(row => {
    const errors: string[] = [];
    for (const [fileCol, apiKey] of mappedCols) {
      if (upsertKeys.has(apiKey) && !staticKeySet.has(apiKey) && (!row[fileCol] || row[fileCol].toString().trim() === '')) {
        errors.push(`${fieldLabelMap[apiKey] || apiKey} vide`);
      }
    }
    return errors;
  });

  const validCount = rowValidation.filter(e => e.length === 0).length;

  const handleStart = async () => {
    setLoading(true);
    onStart();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-gray-900">Aperçu des données</h2>
          <p className="text-sm text-gray-500">
            {uploadResult.total_rows} lignes au total — {mappedCols.length} colonnes mappées vers <strong>{modelConfig?.labelPlural}</strong>
          </p>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="flex items-center gap-1 text-green-600">
            <CheckCircle2 className="w-3.5 h-3.5" /> {validCount}/{previewRows.length} valides
          </span>
          {validCount < previewRows.length && (
            <span className="flex items-center gap-1 text-amber-600">
              <AlertTriangle className="w-3.5 h-3.5" /> {previewRows.length - validCount} erreur(s)
            </span>
          )}
        </div>
      </div>

      <div className="border border-gray-200 rounded-lg overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              <th className="px-2 py-2 text-left font-medium text-gray-500 w-8">#</th>
              {mappedCols.map(([, apiKey]) => (
                <th
                  key={apiKey}
                  className={`px-3 py-2 text-left font-medium whitespace-nowrap ${
                    upsertKeys.has(apiKey) ? 'text-blue-700' : 'text-gray-600'
                  }`}
                >
                  {fieldLabelMap[apiKey] || apiKey}
                  {upsertKeys.has(apiKey) && <Key className="w-3 h-3 inline ml-1" />}
                </th>
              ))}
              <th className="px-2 py-2 w-8" />
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {previewRows.map((row, idx) => {
              const errors = rowValidation[idx];
              return (
                <tr key={idx} className={errors.length > 0 ? 'bg-red-50' : ''}>
                  <td className="px-2 py-1.5 text-gray-400">{idx + 1}</td>
                  {mappedCols.map(([fileCol, apiKey]) => (
                    <td key={apiKey} className="px-3 py-1.5 text-gray-700 max-w-[200px] truncate">
                      {row[fileCol] || <span className="text-gray-300">—</span>}
                    </td>
                  ))}
                  <td className="px-2 py-1.5">
                    {errors.length > 0 ? (
                      <span title={errors.join(', ')}>
                        <XCircle className="w-3.5 h-3.5 text-red-400" />
                      </span>
                    ) : (
                      <CheckCircle2 className="w-3.5 h-3.5 text-green-400" />
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {previewRows.length < uploadResult.total_rows && (
        <p className="text-xs text-gray-400 text-center">
          Aperçu des {previewRows.length} premières lignes sur {uploadResult.total_rows}
        </p>
      )}

      {staticEntries.length > 0 && (
        <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
          <p className="text-xs font-medium text-purple-700 mb-1.5 flex items-center gap-1">
            <PenLine className="w-3.5 h-3.5" /> Valeurs statiques appliquées à toutes les lignes:
          </p>
          <div className="flex flex-wrap gap-2">
            {staticEntries.map(([apiKey, value]) => (
              <span key={apiKey} className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-purple-100 text-purple-800">
                <span className="font-medium">{fieldLabelMap[apiKey] || apiKey}</span>
                <span className="text-purple-500">=</span>
                <span className="font-mono">{value}</span>
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="flex items-center justify-between pt-2">
        <button type="button" onClick={onBack} className="flex items-center gap-1 text-sm text-gray-600 hover:text-gray-900">
          <ArrowLeft className="w-4 h-4" /> Mapping
        </button>
        <button
          type="button"
          disabled={loading}
          onClick={handleStart}
          className="flex items-center gap-2 bg-green-600 text-white px-5 py-2.5 rounded-lg text-sm font-bold hover:bg-green-700 disabled:opacity-50 transition-colors"
        >
          {loading ? (
            <><Loader2 className="w-4 h-4 animate-spin" /> Démarrage...</>
          ) : (
            <><Upload className="w-4 h-4" /> Lancer l&apos;import</>
          )}
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 4 — Progress
// ---------------------------------------------------------------------------

function StepProgress({
  importId,
  onComplete,
}: {
  importId: string;
  onComplete: (data: ImportProgressEvent) => void;
}) {
  const [progress, setProgress] = useState<ImportProgressEvent | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [startTime] = useState(Date.now());
  const esRef = useRef<EventSource | null>(null);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const startPolling = useCallback(() => {
    if (pollingRef.current) return;
    pollingRef.current = setInterval(async () => {
      try {
        const data = await adminImportStatus(importId);
        setProgress(data);
        if (['completed', 'failed', 'cancelled'].includes(data.status)) {
          if (pollingRef.current) clearInterval(pollingRef.current);
          onComplete(data);
        }
      } catch { /* ignore */ }
    }, 1000);
  }, [importId, onComplete]);

  useEffect(() => {
    const url = getImportProgressUrl(importId);
    const es = new EventSource(url);
    esRef.current = es;

    es.onmessage = (event) => {
      try {
        const data: ImportProgressEvent = JSON.parse(event.data);
        setProgress(data);
        if (['completed', 'failed', 'cancelled'].includes(data.status)) {
          es.close();
          onComplete(data);
        }
      } catch { /* ignore parse errors */ }
    };

    es.onerror = () => {
      es.close();
      startPolling();
    };

    return () => {
      es.close();
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, [importId, onComplete, startPolling]);

  const handleCancel = async () => {
    setCancelling(true);
    try { await adminImportCancel(importId); } catch { /* ignore */ }
  };

  const elapsed = progress?.started_at
    ? Math.round((Date.now() - new Date(progress.started_at).getTime()) / 1000)
    : Math.round((Date.now() - startTime) / 1000);

  const pct = progress?.progress_pct || 0;
  const eta = pct > 5 ? Math.round(elapsed / pct * (100 - pct)) : 0;

  const formatTime = (s: number) => {
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    return `${m}min ${s % 60}s`;
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center">
        <Loader2 className="w-10 h-10 text-blue-500 animate-spin mx-auto mb-3" />
        <h2 className="text-lg font-bold text-gray-900">Import en cours</h2>
        <p className="text-sm text-gray-500 mt-1">
          {progress ? `Chunk ${progress.current_chunk}/${progress.total_chunks}` : 'Démarrage...'}
          {eta > 0 && ` — ~${formatTime(eta)} restant`}
        </p>
      </div>

      {/* Progress bar */}
      <div>
        <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
          <span>{progress?.processed || 0} / {progress?.total_rows || '...'}</span>
          <span>{pct.toFixed(1)}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
          <div
            className="bg-blue-600 h-full rounded-full transition-all duration-300 ease-out"
            style={{ width: `${pct}%` }}
          />
        </div>
        <p className="text-xs text-gray-400 mt-1 text-right">Temps écoulé: {formatTime(elapsed)}</p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Traités', value: progress?.processed || 0, color: 'text-gray-700' },
          { label: 'Créés', value: progress?.created || 0, color: 'text-green-600' },
          { label: 'Mis à jour', value: progress?.updated || 0, color: 'text-blue-600' },
          { label: 'Erreurs', value: progress?.error_count || 0, color: 'text-red-600' },
        ].map(stat => (
          <div key={stat.label} className="bg-white border border-gray-200 rounded-lg p-3 text-center">
            <p className={`text-xl font-bold ${stat.color}`}>{stat.value}</p>
            <p className="text-xs text-gray-500">{stat.label}</p>
          </div>
        ))}
      </div>

      {/* Recent errors */}
      {progress && progress.recent_errors.length > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
          <p className="text-xs font-medium text-red-700 mb-2">Dernières erreurs:</p>
          <div className="space-y-1 max-h-32 overflow-y-auto">
            {progress.recent_errors.map((err, i) => (
              <p key={i} className="text-xs text-red-600">
                Ligne {err.row}: {err.message}
              </p>
            ))}
          </div>
        </div>
      )}

      {/* Cancel button */}
      <div className="text-center">
        <button
          type="button"
          onClick={handleCancel}
          disabled={cancelling}
          className="flex items-center gap-1.5 mx-auto text-sm text-red-600 hover:text-red-800 disabled:opacity-50"
        >
          <Ban className="w-4 h-4" />
          {cancelling ? 'Annulation...' : 'Annuler l\'import'}
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Step 5 — Results
// ---------------------------------------------------------------------------

function StepResults({
  result,
  modelSlug,
  onReset,
}: {
  result: ImportProgressEvent;
  modelSlug: string;
  onReset: () => void;
}) {
  const modelConfig = MODEL_REGISTRY[modelSlug];
  const isSuccess = result.status === 'completed';
  const isCancelled = result.status === 'cancelled';
  const errors = result.errors || [];

  const duration = result.started_at && result.completed_at
    ? Math.round((new Date(result.completed_at).getTime() - new Date(result.started_at).getTime()) / 1000)
    : 0;

  const formatTime = (s: number) => {
    if (s < 60) return `${s}s`;
    const m = Math.floor(s / 60);
    return `${m}min ${s % 60}s`;
  };

  const exportErrors = () => {
    if (errors.length === 0) return;
    const header = 'Ligne;Champ;Message\n';
    const rows = errors.map(e => `${e.row};"${e.field}";"${e.message.replace(/"/g, '""')}"`).join('\n');
    const blob = new Blob([header + rows], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `erreurs_import_${modelSlug}_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="text-center">
        <div className={`inline-flex items-center justify-center w-16 h-16 rounded-2xl mb-4 ${
          isSuccess ? 'bg-green-50' : isCancelled ? 'bg-amber-50' : 'bg-red-50'
        }`}>
          {isSuccess ? <CheckCircle2 className="w-8 h-8 text-green-500" /> :
            isCancelled ? <Ban className="w-8 h-8 text-amber-500" /> :
              <XCircle className="w-8 h-8 text-red-500" />}
        </div>
        <h2 className="text-lg font-bold text-gray-900">
          {isSuccess ? 'Import terminé' : isCancelled ? 'Import annulé' : 'Import échoué'}
        </h2>
        {duration > 0 && (
          <p className="text-sm text-gray-500 mt-1">Durée: {formatTime(duration)}</p>
        )}
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'Traités', value: result.processed, icon: RefreshCw, color: 'text-gray-700', bg: 'bg-gray-50' },
          { label: 'Créés', value: result.created, icon: CheckCircle2, color: 'text-green-600', bg: 'bg-green-50' },
          { label: 'Mis à jour', value: result.updated, icon: RefreshCw, color: 'text-blue-600', bg: 'bg-blue-50' },
          { label: 'Erreurs', value: result.error_count, icon: XCircle, color: 'text-red-600', bg: 'bg-red-50' },
        ].map(stat => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className={`${stat.bg} border border-gray-200 rounded-lg p-4 text-center`}>
              <Icon className={`w-5 h-5 ${stat.color} mx-auto mb-1`} />
              <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
              <p className="text-xs text-gray-500">{stat.label}</p>
            </div>
          );
        })}
      </div>

      {/* Error list */}
      {errors.length > 0 && (
        <div className="border border-red-200 rounded-lg overflow-hidden">
          <div className="bg-red-50 px-4 py-2 flex items-center justify-between border-b border-red-200">
            <span className="text-sm font-medium text-red-700">{errors.length} erreur(s)</span>
            <button
              type="button"
              onClick={exportErrors}
              className="flex items-center gap-1 text-xs text-red-600 hover:text-red-800"
            >
              <Download className="w-3.5 h-3.5" /> Exporter CSV
            </button>
          </div>
          <div className="max-h-48 overflow-y-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-red-50/50">
                  <th className="text-left px-3 py-1.5 font-medium text-red-600 w-16">Ligne</th>
                  <th className="text-left px-3 py-1.5 font-medium text-red-600 w-24">Champ</th>
                  <th className="text-left px-3 py-1.5 font-medium text-red-600">Message</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-red-100">
                {errors.map((err, i) => (
                  <tr key={i}>
                    <td className="px-3 py-1.5 text-gray-600">{err.row}</td>
                    <td className="px-3 py-1.5 font-mono text-gray-600">{err.field}</td>
                    <td className="px-3 py-1.5 text-red-700">{err.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center justify-center gap-3 pt-2">
        <Link
          href={`/admin/data/${modelSlug}`}
          className="flex items-center gap-1.5 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors"
        >
          <Eye className="w-4 h-4" /> Voir {modelConfig?.labelPlural}
        </Link>
        <button
          type="button"
          onClick={onReset}
          className="flex items-center gap-1.5 bg-gray-100 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-200 transition-colors"
        >
          <RotateCcw className="w-4 h-4" /> Nouvel import
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main page
// ---------------------------------------------------------------------------

export default function AdminImportPage() {
  const [step, setStep] = useState<Step>(1);
  const [modelSlug, setModelSlug] = useState('');
  const [chunkSize, setChunkSize] = useState(200);
  const [uploadResult, setUploadResult] = useState<ImportUploadResult | null>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [staticValues, setStaticValues] = useState<Record<string, string>>({});
  const [importId, setImportId] = useState('');
  const [finalResult, setFinalResult] = useState<ImportProgressEvent | null>(null);

  const handleUploaded = (result: ImportUploadResult, model: string, cs: number) => {
    setUploadResult(result);
    setModelSlug(model);
    setChunkSize(cs);
    setImportId(result.import_id);
    setStep(2);
  };

  const handleMappingConfirmed = (m: Record<string, string>, sv: Record<string, string>) => {
    setMapping(m);
    setStaticValues(sv);
    setStep(3);
  };

  const handleStartImport = async () => {
    if (!importId || !mapping) return;
    try {
      await adminImportStart(importId, mapping, { chunk_size: chunkSize, static_values: staticValues });
      setStep(4);
    } catch (e: unknown) {
      const msg = (e as { response?: { data?: { message?: string } } })?.response?.data?.message || 'Erreur';
      alert(msg);
    }
  };

  const handleComplete = useCallback((data: ImportProgressEvent) => {
    setFinalResult(data);
    setStep(5);
  }, []);

  const handleReset = () => {
    setStep(1);
    setModelSlug('');
    setUploadResult(null);
    setMapping({});
    setStaticValues({});
    setImportId('');
    setFinalResult(null);
  };

  return (
    <div>
      <WizardStepper current={step} />

      {step === 1 && <StepUpload onUploaded={handleUploaded} />}

      {step === 2 && uploadResult && (
        <StepMapping
          uploadResult={uploadResult}
          modelSlug={modelSlug}
          onConfirm={handleMappingConfirmed}
          onBack={() => setStep(1)}
        />
      )}

      {step === 3 && uploadResult && (
        <StepPreview
          uploadResult={uploadResult}
          mapping={mapping}
          staticValues={staticValues}
          modelSlug={modelSlug}
          onStart={handleStartImport}
          onBack={() => setStep(2)}
        />
      )}

      {step === 4 && importId && (
        <StepProgress importId={importId} onComplete={handleComplete} />
      )}

      {step === 5 && finalResult && (
        <StepResults result={finalResult} modelSlug={modelSlug} onReset={handleReset} />
      )}
    </div>
  );
}
