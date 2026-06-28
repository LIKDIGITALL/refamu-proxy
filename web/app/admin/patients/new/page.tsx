'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { User, Save, Loader2, AlertCircle, CheckCircle } from 'lucide-react';
import adminApi from '@/lib/admin-api';
import { useAdminAuth } from '../../context';

interface Patient {
  amu_number: string;
  first_name: string;
  last_name: string;
  full_name?: string;
  birth_date?: string;
  birth_place?: string;
  sex?: string;
  phone?: string;
  email?: string;
  address?: string;
  citizenship?: string;
  region?: string;
  prefecture?: string;
  commune?: string;
  ville?: string;
  quartier?: string;
  regime?: string;
  is_tns?: boolean;
  branch?: string;
  branch_code?: string;
  profile?: string;
  profile_code?: string;
  amu_profile?: string;
  member_type?: string;
  card_number?: string;
  card_type?: string;
  insurance_number?: string;
  employer_number?: string;
  employer_name?: string;
  active?: boolean;
  is_compliant?: boolean;
  is_deceased?: boolean;
  state?: string;
  state_code?: string;
  eligibility_state?: string;
  eligibility_block_reason?: string;
  eligibility_reason?: string;
  eligibility_checked_at?: string;
  deactivation_reason?: string;
  subscription_status?: string;
  subscription_end_date?: string;
  supplementary_status?: string;
  main_insured_subscription_status?: string;
  main_insured_subscription_end_date?: string;
  main_insured_supplementary_status?: string;
}

const REGIMES = [
  { value: 'cnss', label: 'CNSS' },
  { value: 'tns', label: 'TNS' },
  { value: 'inam', label: 'INAM' },
];

const MEMBER_TYPES = [
  { value: 'P', label: 'Assuré Principal' },
  { value: 'A', label: 'Ayant Droit' },
  { value: 'O', label: 'Autre' },
];

interface AdminDivision {
  id: number;
  code: string;
  name: string;
}

export default function PatientFormPage() {
  const router = useRouter();
  const { user } = useAdminAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Découpage administratif togolais (chargé depuis l'API)
  const [regions, setRegions] = useState<AdminDivision[]>([]);
  const [prefectures, setPrefectures] = useState<AdminDivision[]>([]);
  const [communes, setCommunes] = useState<AdminDivision[]>([]);

  const [patient, setPatient] = useState<Patient>({
    amu_number: '',
    first_name: '',
    last_name: '',
    birth_date: '',
    birth_place: '',
    sex: '',
    phone: '',
    email: '',
    address: '',
    citizenship: 'TOGO',
    region: '',
    prefecture: '',
    commune: '',
    ville: '',
    quartier: '',
    regime: 'cnss',
    is_tns: false,
    branch: '',
    branch_code: '',
    profile: '',
    profile_code: '',
    amu_profile: '',
    member_type: 'P',
    card_number: '',
    card_type: '',
    insurance_number: '',
    employer_number: '',
    employer_name: '',
    active: true,
    is_compliant: true,
    is_deceased: false,
    state: '',
    state_code: '',
    eligibility_state: '',
    eligibility_block_reason: '',
    eligibility_reason: '',
    eligibility_checked_at: '',
    deactivation_reason: '',
    subscription_status: '',
    subscription_end_date: '',
    supplementary_status: '',
    main_insured_subscription_status: '',
    main_insured_subscription_end_date: '',
    main_insured_supplementary_status: '',
  });

  const handleChange = (field: keyof Patient, value: string | boolean) => {
    setPatient(prev => ({ ...prev, [field]: value }));
  };

  // Charge les régions au montage
  useEffect(() => {
    adminApi.get('/api/v2/db/regions')
      .then(r => setRegions(r.data?.data?.items || []))
      .catch(() => setRegions([]));
  }, []);

  // Charge les préfectures quand la région change
  useEffect(() => {
    if (!patient.region) { setPrefectures([]); return; }
    const region = regions.find(r => r.name === patient.region);
    if (!region) { setPrefectures([]); return; }
    adminApi.get(`/api/v2/db/regions/${region.id}/prefectures`)
      .then(r => setPrefectures(r.data?.data?.items || []))
      .catch(() => setPrefectures([]));
  }, [patient.region, regions]);

  // Charge les communes quand la préfecture change
  useEffect(() => {
    if (!patient.prefecture) { setCommunes([]); return; }
    const prefecture = prefectures.find(p => p.name === patient.prefecture);
    if (!prefecture) { setCommunes([]); return; }
    adminApi.get(`/api/v2/db/prefectures/${prefecture.id}/communes`)
      .then(r => setCommunes(r.data?.data?.items || []))
      .catch(() => setCommunes([]));
  }, [patient.prefecture, prefectures]);

  // Cascade reset : changer région réinitialise préfecture et commune
  const handleRegionChange = (value: string) => {
    setPatient(prev => ({ ...prev, region: value, prefecture: '', commune: '' }));
  };
  const handlePrefectureChange = (value: string) => {
    setPatient(prev => ({ ...prev, prefecture: value, commune: '' }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);

    try {
      // Validate required fields
      if (!patient.amu_number || patient.amu_number.trim() === '') {
        throw new Error('Le numéro AMU est requis');
      }
      if (!patient.first_name || patient.first_name.trim() === '') {
        throw new Error('Le prénom est requis');
      }
      if (!patient.last_name || patient.last_name.trim() === '') {
        throw new Error('Le nom est requis');
      }

      // Prepare payload - convert empty strings to null/undefined for optional fields
      const payload = {
        patients: [{
          amu_number: patient.amu_number.trim(),
          first_name: patient.first_name.trim(),
          last_name: patient.last_name.trim(),
          birth_date: patient.birth_date || null,
          birth_place: patient.birth_place || null,
          sex: patient.sex || null,
          phone: patient.phone || null,
          email: patient.email || null,
          address: patient.address || null,
          citizenship: patient.citizenship || null,
          region: patient.region || null,
          prefecture: patient.prefecture || null,
          commune: patient.commune || null,
          ville: patient.ville || null,
          quartier: patient.quartier || null,
          regime: patient.regime || 'cnss',
          is_tns: patient.is_tns || false,
          branch: patient.branch || null,
          branch_code: patient.branch_code || null,
          profile: patient.profile || null,
          profile_code: patient.profile_code || null,
          amu_profile: patient.amu_profile || null,
          member_type: patient.member_type || 'P',
          card_number: patient.card_number || null,
          card_type: patient.card_type || null,
          insurance_number: patient.insurance_number || null,
          employer_number: patient.employer_number || null,
          employer_name: patient.employer_name || null,
          state: patient.state || null,
          state_code: patient.state_code || null,
          active: patient.active !== false,
          is_compliant: patient.is_compliant !== false,
          is_deceased: patient.is_deceased || false,
        }]
      };

      // Debug: log token presence
      const token = sessionStorage.getItem('admin_access_token');
      console.log('[DEBUG] Token present:', !!token);
      console.log('[DEBUG] Token value:', token ? token.substring(0, 30) + '...' : 'NONE');
      console.log('[DEBUG] All sessionStorage keys:', Object.keys(sessionStorage).filter(k => k.includes('admin')));

      if (!token) {
        setError('Token non trouvé. Veuillez vous reconnecter.');
        setLoading(false);
        return;
      }

      // Add token manually to verify
      console.log('[DEBUG] Sending request with Authorization header');

      const response = await adminApi.post('/api/v2/admin/patients/import', payload);

      if (!response.data.success) {
        throw new Error(response.data.message || 'Erreur lors de la création du patient');
      }

      setSuccess('Patient créé avec succès!');
      // Reset form
      setPatient({
        amu_number: '',
        first_name: '',
        last_name: '',
        birth_date: '',
        birth_place: '',
        sex: '',
        phone: '',
        email: '',
        address: '',
        citizenship: 'TOGO',
        region: '',
        prefecture: '',
        commune: '',
        ville: '',
        quartier: '',
        regime: 'cnss',
        is_tns: false,
        branch: '',
        branch_code: '',
        profile: '',
        profile_code: '',
        amu_profile: '',
        member_type: 'P',
        card_number: '',
        card_type: '',
        insurance_number: '',
        employer_number: '',
        employer_name: '',
        active: true,
        is_compliant: true,
        is_deceased: false,
        state: '',
        state_code: '',
        eligibility_state: '',
        eligibility_block_reason: '',
        eligibility_reason: '',
        eligibility_checked_at: '',
        deactivation_reason: '',
        subscription_status: '',
        subscription_end_date: '',
        supplementary_status: '',
        main_insured_subscription_status: '',
        main_insured_subscription_end_date: '',
        main_insured_supplementary_status: '',
      });

    } catch (err: unknown) {
      // Handle axios errors with detailed message
      if (err && typeof err === 'object' && 'response' in err) {
        const axiosErr = err as { response?: { status?: number; data?: { message?: string } } };
        const status = axiosErr.response?.status;
        const dataMsg = axiosErr.response?.data?.message;

        if (status === 401) {
          setError('Session expirée. Veuillez vous reconnecter.');
          // Clear tokens and redirect to login
          sessionStorage.removeItem('admin_access_token');
          sessionStorage.removeItem('admin_refresh_token');
          setTimeout(() => router.push('/admin/login'), 1500);
          return;
        }
        if (status === 403) {
          setError('权限不足. Vous devez avoir le rôle admin ou manager.');
          return;
        }
        setError(dataMsg || `Erreur ${status}`);
      } else {
        const msg = err instanceof Error ? err.message : 'Erreur inconnue';
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  };

  // Check if user has required role (handles both array and comma-separated string)
  const userRoles = Array.isArray(user?.roles)
    ? user.roles
    : (typeof user?.roles === 'string' ? user.roles.split(',') : []);
  const hasRequiredRole = userRoles.some(r => r.trim() === 'admin' || r.trim() === 'manager');

  // Show loading while checking auth
  if (!user) {
    return (
      <div className="max-w-4xl mx-auto p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Nouveau Patient</h1>
          <p className="text-sm text-gray-500">Créer un nouveau patient dans le système</p>
        </div>
        <div className="text-gray-400">Chargement...</div>
      </div>
    );
  }

  if (!hasRequiredRole) {
    return (
      <div className="max-w-4xl mx-auto p-6">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-900">Nouveau Patient</h1>
          <p className="text-sm text-gray-500">Créer un nouveau patient dans le système</p>
        </div>
        <div className="px-4 py-3 rounded-lg bg-yellow-50 border border-yellow-200 text-yellow-700">
          <p>Vous n&apos;avez pas les droits nécessaires pour créer des patients. Veuillez contacter un administrateur.</p>
          <p className="text-sm mt-1">Rôles actuels: {userRoles.join(', ') || 'Aucun'}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Nouveau Patient</h1>
        <p className="text-sm text-gray-500">Créer un nouveau patient dans le système</p>
      </div>

      {/* Boutons en haut */}
      <div className="flex justify-end gap-3 mb-6 pb-4 border-b">
        <button
          type="submit"
          form="patient-form"
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Enregistrement...
            </>
          ) : (
            <>
              <Save className="w-4 h-4" />
              Enregistrer
            </>
          )}
        </button>
      </div>

      {error && (
        <div className="mb-4 px-4 py-3 rounded-lg bg-red-50 border border-red-200 text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4" />
          {error}
        </div>
      )}

      {success && (
        <div className="mb-4 px-4 py-3 rounded-lg bg-green-50 border border-green-200 text-green-700 flex items-center gap-2">
          <CheckCircle className="w-4 h-4" />
          {success}
        </div>
      )}

      <form id="patient-form" onSubmit={handleSubmit} className="space-y-6 bg-white rounded-xl shadow-sm border p-6">
        {/* Informations Personnelles */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <User className="w-5 h-5" />
            Informations Personnelles
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Numéro AMU *
              </label>
              <input
                type="text"
                value={patient.amu_number}
                onChange={(e) => handleChange('amu_number', e.target.value)}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="AMU-2026-00001"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Régime *
              </label>
              <select
                value={patient.regime}
                onChange={(e) => handleChange('regime', e.target.value)}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {REGIMES.map(r => (
                  <option key={r.value} value={r.value}>{r.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Prénom *
              </label>
              <input
                type="text"
                value={patient.first_name}
                onChange={(e) => handleChange('first_name', e.target.value)}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="John"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Nom *
              </label>
              <input
                type="text"
                value={patient.last_name}
                onChange={(e) => handleChange('last_name', e.target.value)}
                required
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Doe"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Date de naissance
              </label>
              <input
                type="date"
                value={patient.birth_date}
                onChange={(e) => handleChange('birth_date', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Lieu de naissance
              </label>
              <input
                type="text"
                value={patient.birth_place}
                onChange={(e) => handleChange('birth_place', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Lomé"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Sexe
              </label>
              <select
                value={patient.sex}
                onChange={(e) => handleChange('sex', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Sélectionner</option>
                <option value="M">Masculin</option>
                <option value="F">Féminin</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Nationalité
              </label>
              <input
                type="text"
                value={patient.citizenship}
                onChange={(e) => handleChange('citizenship', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="TOGO"
              />
            </div>
          </div>
        </div>

        {/* Contact */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Coordonnées</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Téléphone
              </label>
              <input
                type="tel"
                value={patient.phone}
                onChange={(e) => handleChange('phone', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="+228 90 00 00 00"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Email
              </label>
              <input
                type="email"
                value={patient.email}
                onChange={(e) => handleChange('email', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="patient@email.tg"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Adresse
              </label>
              <textarea
                value={patient.address}
                onChange={(e) => handleChange('address', e.target.value)}
                rows={2}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Adresse complète"
              />
            </div>
          </div>
        </div>

        {/* Géolocalisation */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Géolocalisation</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Région
              </label>
              <select
                aria-label="Région"
                value={patient.region}
                onChange={(e) => handleRegionChange(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">Sélectionner</option>
                {regions.map(r => (
                  <option key={r.id} value={r.name}>{r.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Préfecture
              </label>
              <select
                aria-label="Préfecture"
                value={patient.prefecture}
                onChange={(e) => handlePrefectureChange(e.target.value)}
                disabled={!patient.region}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-400"
              >
                <option value="">{patient.region ? 'Sélectionner' : 'Choisir une région d\'abord'}</option>
                {prefectures.map(p => (
                  <option key={p.id} value={p.name}>{p.name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Commune
              </label>
              {communes.length > 0 ? (
                <select
                  aria-label="Commune"
                  value={patient.commune}
                  onChange={(e) => handleChange('commune', e.target.value)}
                  disabled={!patient.prefecture}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-400"
                >
                  <option value="">Sélectionner</option>
                  {communes.map(c => (
                    <option key={c.id} value={c.name}>{c.name}</option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  value={patient.commune}
                  onChange={(e) => handleChange('commune', e.target.value)}
                  disabled={!patient.prefecture}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-50 disabled:text-gray-400"
                  placeholder={patient.prefecture ? 'Commune (saisie libre)' : 'Choisir une préfecture'}
                />
              )}
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Ville
              </label>
              <input
                type="text"
                value={patient.ville}
                onChange={(e) => handleChange('ville', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Lomé"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Quartier
              </label>
              <input
                type="text"
                value={patient.quartier}
                onChange={(e) => handleChange('quartier', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Tokoin Casablanca"
              />
            </div>
          </div>
        </div>

        {/* Assurance */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Assurance</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Type de membre
              </label>
              <select
                value={patient.member_type}
                onChange={(e) => handleChange('member_type', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                {MEMBER_TYPES.map(m => (
                  <option key={m.value} value={m.value}>{m.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Numéro de carte
              </label>
              <input
                type="text"
                value={patient.card_number}
                onChange={(e) => handleChange('card_number', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="CAR-2026-00001"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Numéro d&apos;assurance
              </label>
              <input
                type="text"
                value={patient.insurance_number}
                onChange={(e) => handleChange('insurance_number', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="INS-2026-00001"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Numéro employeur
              </label>
              <input
                type="text"
                value={patient.employer_number}
                onChange={(e) => handleChange('employer_number', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="EMP-001"
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Nom employeur
              </label>
              <input
                type="text"
                value={patient.employer_name}
                onChange={(e) => handleChange('employer_name', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Entreprise XYZ"
              />
            </div>
          </div>
        </div>

        {/* Statut */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Statut</h2>
          <div className="flex flex-wrap gap-6">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={patient.active}
                onChange={(e) => handleChange('active', e.target.checked)}
                className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">Actif</span>
            </label>

            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={patient.is_compliant}
                onChange={(e) => handleChange('is_compliant', e.target.checked)}
                className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">Conforme</span>
            </label>

            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={patient.is_deceased}
                onChange={(e) => handleChange('is_deceased', e.target.checked)}
                className="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
              />
              <span className="text-sm text-gray-700">Décédé</span>
            </label>
          </div>
        </div>
      </form>
    </div>
  );
}
