'use client';

import { useState, useEffect, useCallback } from 'react';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  UserCheck,
  Phone,
  Mail,
  MapPin,
  X,
  Stethoscope,
} from 'lucide-react';
import {
  getPrescripteurs,
  getPrescripteursSpecialites,
  getPrescripteursCorps,
} from '@/lib/api';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface Prescripteur {
  id: number;
  code: string;
  last_name: string;
  first_name: string | null;
  speciality: string | null;
  category: string | null;
  phone: string | null;
  phone_2: string | null;
  email: string | null;
  address: string | null;
  status: number | null;
}

interface PaginatedResponse {
  items: Prescripteur[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ---------------------------------------------------------------------------
// Statut helpers
// ---------------------------------------------------------------------------

function getStatutLabel(s: number | null): string {
  if (s === 0) return 'Actif';
  if (s === 2) return 'Suspendu';
  if (s === 3) return 'Inactif';
  return 'Inconnu';
}

function getStatutBadge(s: number | null) {
  if (s === 0)
    return 'bg-green-100 text-green-800';
  if (s === 2)
    return 'bg-amber-100 text-amber-800';
  if (s === 3)
    return 'bg-red-100 text-red-800';
  return 'bg-gray-100 text-gray-800';
}

// ---------------------------------------------------------------------------
// Sidebar: Specialite filter
// ---------------------------------------------------------------------------

function SpecialiteSidebar({
  specialites,
  loading,
  selected,
  onSelect,
}: {
  specialites: string[];
  loading: boolean;
  selected: string;
  onSelect: (s: string) => void;
}) {
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [mobileExpanded, setMobileExpanded] = useState(false);

  const filtered = sidebarSearch.trim()
    ? specialites.filter((s) =>
        s.toLowerCase().includes(sidebarSearch.toLowerCase()),
      )
    : specialites;

  return (
    <div className="w-full md:w-64 shrink-0">
      {/* Mobile collapsible header */}
      <div className="md:hidden bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <button
          type="button"
          onClick={() => setMobileExpanded(!mobileExpanded)}
          className="w-full p-4 flex items-center justify-between bg-gray-50"
        >
          <div className="flex items-center gap-2">
            <Stethoscope className="w-4 h-4 text-cnss-600" />
            <span className="font-medium text-gray-700">
              {selected || 'Toutes les spécialités'}
            </span>
          </div>
          <ChevronDown
            className={`w-4 h-4 text-gray-400 transition-transform ${mobileExpanded ? 'rotate-180' : ''}`}
          />
        </button>
        {mobileExpanded && (
          <div className="p-3 border-t border-gray-200 max-h-64 overflow-y-auto">
            <button
              type="button"
              onClick={() => {
                onSelect('');
                setMobileExpanded(false);
              }}
              className={`w-full text-left px-3 py-2 rounded text-sm ${
                !selected ? 'bg-cnss-50 text-cnss-700 font-medium' : 'text-gray-600'
              }`}
            >
              Toutes les spécialités
            </button>
            {filtered.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => {
                  onSelect(s);
                  setMobileExpanded(false);
                }}
                className={`w-full text-left px-3 py-2 rounded text-sm ${
                  selected === s ? 'bg-cnss-50 text-cnss-700 font-medium' : 'text-gray-600'
                }`}
              >
                {s}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Desktop sidebar */}
      <div className="hidden md:block bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden sticky top-28">
        <div className="px-4 py-3 border-b bg-gray-50">
          <div className="flex items-center gap-2">
            <Stethoscope className="w-4 h-4 text-cnss-600" />
            <h3 className="font-semibold text-gray-800 text-sm">Spécialités</h3>
          </div>
        </div>
        <div className="p-2">
          <div className="relative mb-2">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-gray-400" />
            <input
              type="text"
              value={sidebarSearch}
              onChange={(e) => setSidebarSearch(e.target.value)}
              placeholder="Filtrer..."
              className="w-full pl-8 pr-3 py-1.5 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-1 focus:ring-cnss-400"
            />
          </div>
          {loading ? (
            <div className="flex justify-center py-4">
              <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
            </div>
          ) : (
            <div className="max-h-[60vh] overflow-y-auto space-y-0.5">
              <button
                type="button"
                onClick={() => onSelect('')}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                  !selected
                    ? 'bg-cnss-50 text-cnss-700 font-medium'
                    : 'text-gray-600 hover:bg-gray-50'
                }`}
              >
                Toutes ({specialites.length})
              </button>
              {filtered.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => onSelect(s)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                    selected === s
                      ? 'bg-cnss-50 text-cnss-700 font-medium'
                      : 'text-gray-600 hover:bg-gray-50'
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Detail Modal
// ---------------------------------------------------------------------------

function PrescripteurDetailModal({
  prescripteur,
  onClose,
}: {
  prescripteur: Prescripteur;
  onClose: () => void;
}) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const p = prescripteur;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm" />
      <div
        className="relative bg-white rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-6 py-4 border-b bg-cnss-50 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-cnss-100 rounded-full flex items-center justify-center">
              <UserCheck className="w-5 h-5 text-cnss-600" />
            </div>
            <div>
              <h3 className="font-bold text-gray-900">
                Dr. {p.last_name} {p.first_name || ''}
              </h3>
              <p className="text-xs text-gray-500 font-mono">{p.code}</p>
            </div>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-400"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-gray-500 mb-1">Spécialité</p>
              <p className="text-sm font-medium text-gray-900">{p.speciality || '—'}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1">Corps</p>
              <p className="text-sm font-medium text-gray-900">{p.category || '—'}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500 mb-1">Statut</p>
              <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${getStatutBadge(p.status)}`}>
                {getStatutLabel(p.status)}
              </span>
            </div>
          </div>

          <div className="h-px bg-gray-200" />

          <div className="space-y-3">
            {p.phone && (
              <div className="flex items-center gap-3">
                <Phone className="w-4 h-4 text-gray-400 shrink-0" />
                <span className="text-sm text-gray-700">{p.phone}</span>
              </div>
            )}
            {p.phone_2 && (
              <div className="flex items-center gap-3">
                <Phone className="w-4 h-4 text-gray-400 shrink-0" />
                <span className="text-sm text-gray-700">{p.phone_2}</span>
              </div>
            )}
            {p.email && (
              <div className="flex items-center gap-3">
                <Mail className="w-4 h-4 text-gray-400 shrink-0" />
                <span className="text-sm text-gray-700">{p.email}</span>
              </div>
            )}
            {p.address && (
              <div className="flex items-center gap-3">
                <MapPin className="w-4 h-4 text-gray-400 shrink-0" />
                <span className="text-sm text-gray-700">{p.address}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

export default function PrescripteursPage() {
  // Filters
  const [search, setSearch] = useState('');
  const [specialite, setSpecialite] = useState('');
  const [corps, setCorps] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 20;

  // Data
  const [data, setData] = useState<PaginatedResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [specialites, setSpecialites] = useState<string[]>([]);
  const [corpsList, setCorpsList] = useState<string[]>([]);
  const [loadingFilters, setLoadingFilters] = useState(true);

  // Modal
  const [selectedPrescripteur, setSelectedPrescripteur] = useState<Prescripteur | null>(null);

  // Load filter options
  useEffect(() => {
    Promise.all([getPrescripteursSpecialites(), getPrescripteursCorps()])
      .then(([specs, corps]) => {
        setSpecialites(specs);
        setCorpsList(corps);
      })
      .catch(() => {})
      .finally(() => setLoadingFilters(false));
  }, []);

  // Load data
  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = {
        page,
        page_size: pageSize,
      };
      if (search) params.search = search;
      if (specialite) params.specialite = specialite;
      if (corps) params.corps = corps;
      const result = await getPrescripteurs(params);
      setData(result as unknown as PaginatedResponse);
    } catch {
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [page, search, specialite, corps]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Reset page on filter change
  useEffect(() => {
    setPage(1);
  }, [search, specialite, corps]);

  const handleReset = () => {
    setSearch('');
    setSpecialite('');
    setCorps('');
    setPage(1);
  };

  const hasFilters = search || specialite || corps;

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-1">
          <div className="w-10 h-10 bg-cnss-50 rounded-xl flex items-center justify-center">
            <UserCheck className="w-5 h-5 text-cnss-600" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-gray-900">Prescripteurs</h1>
            <p className="text-sm text-gray-500">
              Base des prescripteurs conventionnés INAM / CNSS
            </p>
          </div>
        </div>
      </div>

      <div className="flex flex-col md:flex-row gap-6">
        {/* Sidebar */}
        <SpecialiteSidebar
          specialites={specialites}
          loading={loadingFilters}
          selected={specialite}
          onSelect={setSpecialite}
        />

        {/* Main content */}
        <div className="flex-1 min-w-0">
          {/* Search + filters bar */}
          <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 mb-4">
            <div className="flex flex-col sm:flex-row gap-3">
              {/* Search input */}
              <div className="relative flex-1">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Rechercher par nom, code, spécialité..."
                  className="w-full pl-10 pr-4 py-2.5 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cnss-400"
                />
              </div>

              {/* Corps filter */}
              <div className="relative">
                <select
                  title="Filtrer par corps"
                  value={corps}
                  onChange={(e) => setCorps(e.target.value)}
                  className="appearance-none border border-gray-300 rounded-lg px-4 py-2.5 pr-10 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-400 bg-white"
                >
                  <option value="">Tous les corps</option>
                  {corpsList.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
                <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400 pointer-events-none" />
              </div>

              {/* Reset */}
              {hasFilters && (
                <button
                  type="button"
                  onClick={handleReset}
                  className="flex items-center gap-2 px-4 py-2.5 border border-gray-300 rounded-lg text-sm text-gray-600 hover:bg-gray-50 transition-colors"
                >
                  <RotateCcw className="w-4 h-4" />
                  Réinitialiser
                </button>
              )}
            </div>

            {/* Result count */}
            {data && (
              <div className="mt-3 flex items-center justify-between">
                <p className="text-sm text-gray-500">
                  {data.total.toLocaleString('fr-FR')} prescripteur
                  {data.total > 1 ? 's' : ''}
                  {hasFilters ? ' (filtré)' : ''}
                </p>
              </div>
            )}
          </div>

          {/* Loading */}
          {loading && (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
            </div>
          )}

          {/* Results table */}
          {!loading && data && data.items.length > 0 && (
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 bg-gray-50">
                      <th className="px-4 py-3 text-left font-medium text-gray-600">
                        Code
                      </th>
                      <th className="px-4 py-3 text-left font-medium text-gray-600">
                        Nom & Prénom
                      </th>
                      <th className="px-4 py-3 text-left font-medium text-gray-600 hidden sm:table-cell">
                        Spécialité
                      </th>
                      <th className="px-4 py-3 text-left font-medium text-gray-600 hidden md:table-cell">
                        Corps
                      </th>
                      <th className="px-4 py-3 text-left font-medium text-gray-600 hidden lg:table-cell">
                        Téléphone
                      </th>
                      <th className="px-4 py-3 text-center font-medium text-gray-600">
                        Statut
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((p) => (
                      <tr
                        key={p.id}
                        onClick={() => setSelectedPrescripteur(p)}
                        className="border-b border-gray-100 last:border-b-0 hover:bg-cnss-50/50 cursor-pointer transition-colors"
                      >
                        <td className="px-4 py-3">
                          <span className="font-mono text-xs text-cnss-600 bg-cnss-50 px-2 py-0.5 rounded">
                            {p.code}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <p className="font-medium text-gray-900">
                            {p.last_name} {p.first_name || ''}
                          </p>
                        </td>
                        <td className="px-4 py-3 text-gray-600 hidden sm:table-cell">
                          {p.speciality || '—'}
                        </td>
                        <td className="px-4 py-3 text-gray-600 hidden md:table-cell">
                          {p.category || '—'}
                        </td>
                        <td className="px-4 py-3 text-gray-600 hidden lg:table-cell">
                          {p.phone || '—'}
                        </td>
                        <td className="px-4 py-3 text-center">
                          <span
                            className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${getStatutBadge(p.status)}`}
                          >
                            {getStatutLabel(p.status)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Pagination */}
              {data.total_pages > 1 && (
                <div className="px-4 py-3 border-t border-gray-200 flex items-center justify-between">
                  <p className="text-sm text-gray-500">
                    Page {data.page} / {data.total_pages}
                  </p>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setPage(Math.max(1, page - 1))}
                      disabled={page <= 1}
                      className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <ChevronLeft className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setPage(Math.min(data.total_pages, page + 1))
                      }
                      disabled={page >= data.total_pages}
                      className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Empty state */}
          {!loading && data && data.items.length === 0 && (
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-12 text-center">
              <UserCheck className="w-12 h-12 mx-auto mb-4 text-gray-300" />
              <p className="text-lg font-medium text-gray-500">
                Aucun prescripteur trouvé
              </p>
              <p className="text-sm text-gray-400 mt-1">
                Essayez de modifier vos critères de recherche
              </p>
              {hasFilters && (
                <button
                  type="button"
                  onClick={handleReset}
                  className="mt-4 text-sm text-cnss-600 hover:text-cnss-800 font-medium"
                >
                  Réinitialiser les filtres
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Detail Modal */}
      {selectedPrescripteur && (
        <PrescripteurDetailModal
          prescripteur={selectedPrescripteur}
          onClose={() => setSelectedPrescripteur(null)}
        />
      )}
    </div>
  );
}
