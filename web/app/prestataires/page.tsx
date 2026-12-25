'use client';

import { useState, useEffect, useCallback, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import {
  Search,
  Loader2,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Building2,
  MapPin,
  List,
  Phone,
  Mail,
  X,
  CheckCircle2,
  XCircle,
  Landmark,
  Shield,
} from 'lucide-react';
import { getPrestataires, getPrestatairesRegions, getPrestatairesTypes, getPrestatairesStatuts, getPrestatairesSecteursExercice, getPrestatairesDistrictsSanitaires, getPrestatairesNiveaux } from '@/lib/api';
import type { Prestataire, PaginatedResponse } from '../types';

/* ------------------------------------------------------------------ */
/* Region Sidebar                                                      */
/* ------------------------------------------------------------------ */

function RegionSidebar({
  regions,
  loading,
  selectedRegion,
  onSelectRegion,
}: {
  regions: string[];
  loading: boolean;
  selectedRegion: string;
  onSelectRegion: (r: string) => void;
}) {
  const [sidebarSearch, setSidebarSearch] = useState('');
  const [mobileExpanded, setMobileExpanded] = useState(false);

  const filtered = sidebarSearch.trim()
    ? regions.filter((r) => r.toLowerCase().includes(sidebarSearch.toLowerCase()))
    : regions;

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
            <MapPin className="w-4 h-4 text-cnss-600" />
            <span className="font-bold text-gray-800">Régions</span>
            {selectedRegion && (
              <span className="ml-2 px-2 py-0.5 bg-cnss-50 text-cnss-700 text-xs rounded-full truncate max-w-[150px]">
                {selectedRegion}
              </span>
            )}
          </div>
          <ChevronDown
            className={`w-5 h-5 text-gray-500 transition-transform ${
              mobileExpanded ? 'rotate-180' : ''
            }`}
          />
        </button>

        {mobileExpanded && (
          <div className="border-t border-gray-200">
            <div className="p-3 border-b bg-gray-50">
              <input
                type="text"
                value={sidebarSearch}
                onChange={(e) => setSidebarSearch(e.target.value)}
                placeholder="Rechercher une région..."
                className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-cnss-500 focus:border-transparent focus:outline-none"
              />
            </div>
            <div className="p-2 max-h-[50vh] overflow-y-auto">
              {loading ? (
                <div className="flex items-center justify-center py-4">
                  <Loader2 className="w-5 h-5 animate-spin text-cnss-600" />
                </div>
              ) : (
                <>
                  <div
                    className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm font-semibold transition-colors mb-2 border-b pb-2 ${
                      !selectedRegion
                        ? 'bg-cnss-600 text-white'
                        : 'hover:bg-gray-100 text-gray-700'
                    }`}
                    onClick={() => { onSelectRegion(''); setMobileExpanded(false); }}
                  >
                    <List className="w-4 h-4" />
                    Toutes les régions
                  </div>
                  {filtered.map((r) => (
                    <div
                      key={r}
                      className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                        selectedRegion === r
                          ? 'bg-cnss-600 text-white'
                          : 'hover:bg-gray-100 text-gray-700'
                      }`}
                      onClick={() => { onSelectRegion(r); setMobileExpanded(false); }}
                    >
                      <MapPin className="w-3 h-3 shrink-0" />
                      <span className="truncate flex-1">{r}</span>
                    </div>
                  ))}
                </>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Desktop sidebar */}
      <div className="hidden md:block bg-white rounded-xl shadow-sm border border-gray-200 h-fit max-h-[80vh] overflow-y-auto">
        <div className="p-4 border-b bg-gray-50 rounded-t-xl">
          <h3 className="font-bold text-gray-800 flex items-center gap-2">
            <MapPin className="w-4 h-4 text-cnss-600" />
            Régions
          </h3>
          <div className="mt-2">
            <input
              type="text"
              value={sidebarSearch}
              onChange={(e) => setSidebarSearch(e.target.value)}
              placeholder="Rechercher une région..."
              className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-cnss-500 focus:border-transparent focus:outline-none"
            />
          </div>
        </div>

        <div className="p-2">
          {loading ? (
            <div className="flex items-center justify-center py-4">
              <Loader2 className="w-5 h-5 animate-spin text-cnss-600" />
            </div>
          ) : (
            <>
              <div className="mb-2 border-b pb-2">
                <div
                  className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm font-semibold transition-colors ${
                    !selectedRegion
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectRegion('')}
                >
                  <List className="w-4 h-4" />
                  Toutes les régions
                </div>
              </div>
              {filtered.map((r) => (
                <div
                  key={r}
                  className={`flex items-center gap-1.5 px-2 py-1.5 rounded cursor-pointer text-sm transition-colors ${
                    selectedRegion === r
                      ? 'bg-cnss-600 text-white'
                      : 'hover:bg-gray-100 text-gray-700'
                  }`}
                  onClick={() => onSelectRegion(r)}
                >
                  <MapPin className="w-3 h-3 shrink-0" />
                  <span className="truncate flex-1">{r}</span>
                </div>
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Detail Modal                                                        */
/* ------------------------------------------------------------------ */

function PrestaDetailModal({
  prestataire,
  onClose,
}: {
  prestataire: Prestataire;
  onClose: () => void;
}) {
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" onClick={onClose}>
      <div className="fixed inset-0 bg-black/50" />
      <div
        className="relative bg-white rounded-2xl shadow-xl max-w-lg w-full max-h-[85vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 rounded-t-2xl flex items-center justify-between">
          <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
            <Building2 className="w-5 h-5 text-cnss-600" />
            {prestataire.name}
          </h3>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 hover:bg-gray-100 rounded-lg text-gray-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-6 py-4 space-y-5">
          {/* Identité */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs text-gray-500 uppercase font-medium">Code</p>
              <p className="text-sm font-mono text-cnss-600 font-medium">{prestataire.code}</p>
            </div>
            {prestataire.reference && (
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Référence</p>
                <p className="text-sm text-gray-900">{prestataire.reference}</p>
              </div>
            )}
            <div>
              <p className="text-xs text-gray-500 uppercase font-medium">Statut</p>
              <p className="text-sm text-gray-900">{prestataire.status || '—'}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase font-medium">Actif</p>
              <p className="text-sm flex items-center gap-1">
                {prestataire.active ? (
                  <><CheckCircle2 className="w-4 h-4 text-green-500" /> <span className="text-green-700">Oui</span></>
                ) : (
                  <><XCircle className="w-4 h-4 text-red-500" /> <span className="text-red-700">Non</span></>
                )}
              </p>
            </div>
          </div>

          {/* Classification */}
          <div>
            <p className="text-xs text-gray-400 uppercase font-semibold mb-2 tracking-wide">Classification</p>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Type</p>
                <p className="text-sm text-gray-900">{prestataire.type || '—'}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Secteur</p>
                <p className="text-sm text-gray-900">{prestataire.sector || '—'}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Niveau prestataire</p>
                <p className="text-sm text-gray-900">{prestataire.level || '—'}</p>
              </div>
              {prestataire.can_do_polyvalent_rea && (
                <div>
                  <p className="text-xs text-gray-500 uppercase font-medium">Réa. polyvalente</p>
                  <p className="text-sm flex items-center gap-1"><Shield className="w-3.5 h-3.5 text-blue-600" /> <span className="text-blue-700">Oui</span></p>
                </div>
              )}
            </div>
          </div>

          {/* Localisation */}
          <div>
            <p className="text-xs text-gray-400 uppercase font-semibold mb-2 tracking-wide">Localisation</p>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Région sanitaire</p>
                <p className="text-sm text-gray-900">{prestataire.medical_region || '—'}</p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">District sanitaire</p>
                <p className="text-sm text-gray-900">{prestataire.medical_district || '—'}</p>
              </div>
              {prestataire.address && (
                <div className="col-span-2">
                  <p className="text-xs text-gray-500 uppercase font-medium">Adresse</p>
                  <p className="text-sm text-gray-900">{prestataire.address}</p>
                </div>
              )}
            </div>
          </div>

          {/* Contact */}
          <div>
            <p className="text-xs text-gray-400 uppercase font-semibold mb-2 tracking-wide">Contact</p>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">Téléphone</p>
                <p className="text-sm text-gray-900 flex items-center gap-1.5">
                  {prestataire.phone ? (
                    <>
                      <Phone className="w-3.5 h-3.5 text-green-600" />
                      <a href={`tel:${prestataire.phone}`} className="text-cnss-600 hover:underline">{prestataire.phone}</a>
                    </>
                  ) : <span className="text-gray-400">—</span>}
                </p>
              </div>
              <div>
                <p className="text-xs text-gray-500 uppercase font-medium">E-mail</p>
                <p className="text-sm text-gray-900 flex items-center gap-1.5">
                  {prestataire.email ? (
                    <>
                      <Mail className="w-3.5 h-3.5 text-blue-600" />
                      <a href={`mailto:${prestataire.email}`} className="text-cnss-600 hover:underline">{prestataire.email}</a>
                    </>
                  ) : <span className="text-gray-400">—</span>}
                </p>
              </div>
            </div>
          </div>

          {/* Banque & Agence */}
          {(prestataire.bank_name || prestataire.insurance_number || prestataire.agency_name) && (
            <div>
              <p className="text-xs text-gray-400 uppercase font-semibold mb-2 tracking-wide">Informations financières</p>
              <div className="grid grid-cols-2 gap-4">
                {prestataire.insurance_number && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase font-medium">N° Employeur</p>
                    <p className="text-sm text-gray-900">{prestataire.insurance_number}</p>
                  </div>
                )}
                {prestataire.bank_name && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase font-medium">Banque</p>
                    <p className="text-sm text-gray-900 flex items-center gap-1"><Landmark className="w-3.5 h-3.5 text-gray-500" /> {prestataire.bank_name}</p>
                  </div>
                )}
                {prestataire.account_number && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase font-medium">N° de compte</p>
                    <p className="text-sm font-mono text-gray-900">{prestataire.account_number}</p>
                  </div>
                )}
                {prestataire.agency_name && (
                  <div>
                    <p className="text-xs text-gray-500 uppercase font-medium">Agence</p>
                    <p className="text-sm text-gray-900">{prestataire.agency_name}{prestataire.agency_code ? ` (${prestataire.agency_code})` : ''}</p>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-gray-200 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100 rounded-lg"
          >
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Main Page Content                                                   */
/* ------------------------------------------------------------------ */

function PrestatairesPageContent() {
  const searchParams = useSearchParams();
  const initialSearch = searchParams.get('search') || '';

  const [data, setData] = useState<PaginatedResponse<Prestataire> | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState(initialSearch);
  const [region, setRegion] = useState('');
  const [typePrestataire, setTypePrestataire] = useState('');
  const [statut, setStatut] = useState('');
  const [secteur, setSecteur] = useState('');
  const [district, setDistrict] = useState('');
  const [niveau, setNiveau] = useState('');
  const [page, setPage] = useState(1);
  const [regions, setRegions] = useState<string[]>([]);
  const [regionsLoading, setRegionsLoading] = useState(true);
  const [types, setTypes] = useState<string[]>([]);
  const [statuts, setStatuts] = useState<string[]>([]);
  const [secteurs, setSecteurs] = useState<string[]>([]);
  const [districts, setDistricts] = useState<string[]>([]);
  const [niveaux, setNiveaux] = useState<string[]>([]);
  const [selectedPrestataire, setSelectedPrestataire] = useState<Prestataire | null>(null);

  // Load filter options once
  useEffect(() => {
    getPrestatairesRegions()
      .then(setRegions)
      .catch(() => {})
      .finally(() => setRegionsLoading(false));
    getPrestatairesTypes().then(setTypes).catch(() => {});
    getPrestatairesStatuts().then(setStatuts).catch(() => {});
    getPrestatairesSecteursExercice().then(setSecteurs).catch(() => {});
    getPrestatairesDistrictsSanitaires().then(setDistricts).catch(() => {});
    getPrestatairesNiveaux().then(setNiveaux).catch(() => {});
  }, []);

  // Fetch data
  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { page, page_size: 20 };
      if (search) params.search = search;
      if (region) params.region = region;
      if (typePrestataire) params.type_prestataire = typePrestataire;
      if (statut) params.statut = statut;
      if (secteur) params.secteur = secteur;
      if (district) params.district_sanitaire = district;
      if (niveau) params.niveau_soins = niveau;
      const result = await getPrestataires(params);
      setData(result as unknown as PaginatedResponse<Prestataire>);
    } catch {
      /* empty */
    } finally {
      setLoading(false);
    }
  }, [page, search, region, typePrestataire, statut, secteur, district, niveau]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Debounced search
  const [searchInput, setSearchInput] = useState(initialSearch);
  useEffect(() => {
    const t = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const hasFilters = search || region || typePrestataire || statut || secteur || district || niveau;

  const resetFilters = () => {
    setSearchInput('');
    setSearch('');
    setRegion('');
    setTypePrestataire('');
    setStatut('');
    setSecteur('');
    setDistrict('');
    setNiveau('');
    setPage(1);
  };

  const handleSelectRegion = (r: string) => {
    setRegion(r);
    setPage(1);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      {/* Page Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
          <Building2 className="w-6 h-6 text-cnss-600" />
          Prestataires Conventionnés
        </h2>
        <p className="text-gray-600 mt-1">
          {data ? `${data.total.toLocaleString('fr-FR')} prestataires conventionnés` : 'Chargement…'}
        </p>
      </div>

      {/* Two-column layout: Sidebar + Main */}
      <div className="flex flex-col md:flex-row gap-6">
        {/* Region Sidebar */}
        <RegionSidebar
          regions={regions}
          loading={regionsLoading}
          selectedRegion={region}
          onSelectRegion={handleSelectRegion}
        />

        {/* Main Content */}
        <div className="flex-1 min-w-0">
          {/* Filters */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4 mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[200px]">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="search"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Rechercher par code ou nom..."
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
                />
              </div>

              <select
                title="Filtrer par type"
                value={typePrestataire}
                onChange={(e) => { setTypePrestataire(e.target.value); setPage(1); }}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Tous les types</option>
                {types.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>

              <select
                title="Filtrer par statut"
                value={statut}
                onChange={(e) => { setStatut(e.target.value); setPage(1); }}
                className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
              >
                <option value="">Tous les statuts</option>
                {statuts.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>

              {secteurs.length > 0 && (
                <select
                  title="Filtrer par secteur"
                  value={secteur}
                  onChange={(e) => { setSecteur(e.target.value); setPage(1); }}
                  className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
                >
                  <option value="">Tous les secteurs</option>
                  {secteurs.map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              )}

              {niveaux.length > 0 && (
                <select
                  title="Filtrer par niveau prestataire"
                  value={niveau}
                  onChange={(e) => { setNiveau(e.target.value); setPage(1); }}
                  className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
                >
                  <option value="">Tous les niveaux prestataire</option>
                  {niveaux.map((n) => (
                    <option key={n} value={n}>{n}</option>
                  ))}
                </select>
              )}

              {districts.length > 0 && (
                <select
                  title="Filtrer par district"
                  value={district}
                  onChange={(e) => { setDistrict(e.target.value); setPage(1); }}
                  className="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 bg-white"
                >
                  <option value="">Tous les districts</option>
                  {districts.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              )}

              {hasFilters && (
                <button
                  type="button"
                  onClick={resetFilters}
                  className="flex items-center gap-1 px-3 py-2 text-sm text-gray-600 hover:text-gray-800 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  <RotateCcw className="w-4 h-4" />
                  Réinitialiser
                </button>
              )}
            </div>

            {/* Active region indicator */}
            {region && (
              <div className="mt-3 flex items-center gap-2">
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-cnss-50 text-cnss-700">
                  <MapPin className="w-3 h-3" />
                  {region}
                  <button
                    type="button"
                    title="Retirer le filtre région"
                    onClick={() => setRegion('')}
                    className="ml-1 hover:bg-cnss-100 rounded-full p-0.5"
                  >
                    <X className="w-3 h-3" />
                  </button>
                </span>
              </div>
            )}
          </div>

          {/* Table */}
          <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
            {loading ? (
              <div className="flex items-center justify-center py-16">
                <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
              </div>
            ) : data && data.items.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Code</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Nom</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden md:table-cell">Type</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden xl:table-cell">Secteur</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Région</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase hidden lg:table-cell">Téléphone</th>
                      <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">Statut</th>
                      <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase hidden md:table-cell">Actif</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {data.items.map((p) => (
                      <tr
                        key={p.code}
                        onClick={() => setSelectedPrestataire(p)}
                        className="hover:bg-gray-50 cursor-pointer transition-colors"
                      >
                        <td className="px-4 py-3 text-sm font-mono text-cnss-600 font-medium whitespace-nowrap">
                          {p.code}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-900 max-w-md">
                          <div className="line-clamp-2">{p.name}</div>
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-500 hidden md:table-cell whitespace-nowrap">
                          {p.type ? (
                            <span className="inline-block px-2 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700">
                              {p.type}
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-500 hidden xl:table-cell whitespace-nowrap">
                          {p.sector || '—'}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-500 hidden lg:table-cell">
                          {p.medical_region ? (
                            <span className="flex items-center gap-1">
                              <MapPin className="w-3 h-3 text-gray-400" />
                              {p.medical_region}
                            </span>
                          ) : '—'}
                        </td>
                        <td className="px-4 py-3 text-sm text-gray-500 hidden lg:table-cell whitespace-nowrap">
                          {p.phone ? (
                            <span className="flex items-center gap-1">
                              <Phone className="w-3 h-3 text-green-500" />
                              {p.phone}
                            </span>
                          ) : (
                            <span className="text-gray-400">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3 whitespace-nowrap">
                          {p.status ? (
                            <span className="inline-block px-2 py-0.5 rounded-full text-xs font-medium bg-green-50 text-green-700">
                              {p.status}
                            </span>
                          ) : <span className="text-xs text-gray-400">—</span>}
                        </td>
                        <td className="px-4 py-3 text-center hidden md:table-cell">
                          {p.active ? (
                            <CheckCircle2 className="w-4 h-4 text-green-500 mx-auto" />
                          ) : (
                            <XCircle className="w-4 h-4 text-red-400 mx-auto" />
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-16 text-gray-500">
                <Building2 className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                <p className="text-lg font-medium">Aucun prestataire trouvé</p>
                <p className="text-sm mt-1">Essayez de modifier vos filtres</p>
              </div>
            )}
          </div>

          {/* Pagination */}
          {data && data.total_pages > 1 && (
            <div className="mt-4 flex items-center justify-between">
              <p className="text-sm text-gray-700">
                Page {data.page} sur {data.total_pages} ({data.total.toLocaleString('fr-FR')} résultats)
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page <= 1}
                  className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <ChevronLeft className="w-4 h-4" />
                  Précédent
                </button>
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
                  disabled={page >= data.total_pages}
                  className="flex items-center gap-1 px-3 py-2 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Suivant
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Detail Modal */}
      {selectedPrestataire && (
        <PrestaDetailModal
          prestataire={selectedPrestataire}
          onClose={() => setSelectedPrestataire(null)}
        />
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Export with Suspense boundary for useSearchParams                    */
/* ------------------------------------------------------------------ */

export default function PrestatairesPage() {
  return (
    <Suspense fallback={
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex items-center justify-center py-16">
          <Loader2 className="w-8 h-8 animate-spin text-cnss-600" />
        </div>
      </div>
    }>
      <PrestatairesPageContent />
    </Suspense>
  );
}
