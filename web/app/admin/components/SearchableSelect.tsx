'use client';

import { useState, useEffect, useRef, useCallback } from 'react';
import { ChevronDown, X } from 'lucide-react';
import { adminFetchOptions } from '@/lib/admin-api';

type SelectOption = string | { value: string; label: string };

interface SearchableSelectProps {
  id?: string;
  value: string;
  onChange: (value: string) => void;
  optionsEndpoint?: string;
  staticOptions?: SelectOption[];
  placeholder?: string;
  required?: boolean;
  allowCustom?: boolean;
}

function normalizeOption(option: SelectOption): { value: string; label: string } {
  if (typeof option === 'string') return { value: option, label: option };
  return option;
}

export default function SearchableSelect({
  id,
  value,
  onChange,
  optionsEndpoint,
  staticOptions,
  placeholder = 'Choisir...',
  required,
  allowCustom = true,
}: SearchableSelectProps) {
  const [options, setOptions] = useState<SelectOption[]>(staticOptions || []);
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState('');
  const [loadingOptions, setLoadingOptions] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const normalizedOptions = options.map(normalizeOption);
  const selectedOption = normalizedOptions.find((o) => o.value === value);

  // Fetch options from endpoint
  useEffect(() => {
    if (!optionsEndpoint) return;
    let cancelled = false;
    adminFetchOptions(optionsEndpoint)
      .then((data) => {
        if (!cancelled) setOptions(data);
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoadingOptions(false);
      });
    return () => {
      cancelled = true;
    };
  }, [optionsEndpoint]);

  // Close on click outside
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, []);

  const filtered = normalizedOptions.filter((o) =>
    o.label.toLowerCase().includes(search.toLowerCase()) ||
    o.value.toLowerCase().includes(search.toLowerCase())
  );

  const handleSelect = useCallback(
    (val: string) => {
      onChange(val);
      setSearch('');
      setOpen(false);
    },
    [onChange]
  );

  const handleClear = () => {
    onChange('');
    setSearch('');
  };

  return (
    <div ref={containerRef} className="relative">
      <div
        className={`flex items-center border rounded-lg px-3 py-2 text-sm cursor-pointer transition-colors ${
          open
            ? 'border-blue-500 ring-2 ring-blue-500'
            : 'border-gray-300 hover:border-gray-400'
        }`}
        onClick={() => {
          setOpen(true);
          setTimeout(() => inputRef.current?.focus(), 0);
        }}
      >
        {open ? (
          <input
            ref={inputRef}
            id={id}
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') {
                setOpen(false);
                setSearch('');
              }
              if (e.key === 'Enter' && filtered.length === 1) {
                e.preventDefault();
                handleSelect(filtered[0].value);
              }
              if (e.key === 'Enter' && allowCustom && search && filtered.length === 0) {
                e.preventDefault();
                handleSelect(search);
              }
            }}
            placeholder="Rechercher..."
            className="flex-1 outline-none bg-transparent"
            autoComplete="off"
          />
        ) : (
          <span className={`flex-1 truncate ${value ? 'text-gray-900' : 'text-gray-400'}`}>
            {selectedOption?.label || value || placeholder}
          </span>
        )}

        <div className="flex items-center gap-1 shrink-0 ml-2">
          {value && !open && (
            <button
              type="button"
              title="Effacer"
              onClick={(e) => {
                e.stopPropagation();
                handleClear();
              }}
              className="p-0.5 rounded hover:bg-gray-100 text-gray-400 hover:text-gray-600"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
          <ChevronDown className={`w-4 h-4 text-gray-400 transition-transform ${open ? 'rotate-180' : ''}`} />
        </div>
      </div>

      {/* Hidden native input for form required validation */}
      {required && (
        <input
          type="text"
          value={value}
          required
          onChange={() => {}}
          className="sr-only"
          tabIndex={-1}
          aria-hidden="true"
        />
      )}

      {open && (
        <div className="absolute z-50 mt-1 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-52 overflow-y-auto">
          {loadingOptions ? (
            <div className="px-3 py-2 text-sm text-gray-400">Chargement...</div>
          ) : filtered.length === 0 ? (
            <div className="px-3 py-2 text-sm text-gray-400">
              {allowCustom && search ? (
                <button
                  type="button"
                  className="w-full text-left text-blue-600 hover:text-blue-700"
                  onClick={() => handleSelect(search)}
                >
                  Utiliser &quot;{search}&quot;
                </button>
              ) : (
                'Aucun résultat'
              )}
            </div>
          ) : (
            filtered.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => handleSelect(option.value)}
                className={`w-full text-left px-3 py-2 text-sm hover:bg-blue-50 transition-colors ${
                  option.value === value ? 'bg-blue-50 text-blue-700 font-medium' : 'text-gray-700'
                }`}
              >
                {option.label}
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
