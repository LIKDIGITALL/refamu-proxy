'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Database,
  Clock,
  AlertCircle,
  Stethoscope,
  Pill,
  DollarSign,
  BedDouble,
  Building2,
  UserCheck,
  FolderTree,
  UserRound,
  HeartPulse,
  ShieldCheck,
} from 'lucide-react';
import { useAdminAuth } from './context';
import { adminList, adminGetPending } from '@/lib/admin-api';
import { MODEL_REGISTRY } from '@/lib/admin-model-registry';

const modelIcons: Record<string, typeof Stethoscope> = {
  actes: Stethoscope,
  produits: Pill,
  tarifs: DollarSign,
  sejours: BedDouble,
  prestataires: Building2,
  prescripteurs: UserCheck,
  'tns-categories': FolderTree,
  'tns-actes': Stethoscope,
  'tns-tarifs': DollarSign,
  'tns-hospitalisation': BedDouble,
  'tns-produits': Pill,
  'tns-groupes': FolderTree,
  patients: UserRound,
  diseases: HeartPulse,
  ald: ShieldCheck,
};

export default function AdminDashboardPage() {
  const { hasRole } = useAdminAuth();
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [pending, setPending] = useState<Record<string, { count: number }>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Fetch total counts for each model
        const entries = Object.keys(MODEL_REGISTRY);
        const results = await Promise.all(
          entries.map((slug) => adminList(slug, { page: 1, page_size: 1 }))
        );
        const newCounts: Record<string, number> = {};
        entries.forEach((slug, i) => {
          newCounts[slug] = results[i].total;
        });
        setCounts(newCounts);

        // Fetch pending if user has permission
        if (hasRole('admin', 'manager')) {
          const p = await adminGetPending();
          setPending(p);
        }
      } catch (err) {
        console.error('Dashboard fetch error:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [hasRole]);

  const totalPending = Object.values(pending).reduce((sum, v) => sum + v.count, 0);
  const cnssModels = Object.entries(MODEL_REGISTRY).filter(([, c]) => c.group === 'cnss');
  const tnsModels = Object.entries(MODEL_REGISTRY).filter(([, c]) => c.group === 'tns');
  const patientsModels = Object.entries(MODEL_REGISTRY).filter(([, c]) => c.group === 'patients');
  const referentielsModels = Object.entries(MODEL_REGISTRY).filter(([, c]) => c.group === 'referentiels');
  const medicalModels = Object.entries(MODEL_REGISTRY).filter(([, c]) => c.group === 'medical');

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Tableau de bord</h1>
        <p className="text-sm text-gray-500 mt-1">Vue d&apos;ensemble des données</p>
      </div>

      {/* Pending alert */}
      {hasRole('admin', 'manager') && totalPending > 0 && (
        <Link
          href="/admin/pending"
          className="flex items-center gap-3 bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 hover:bg-amber-100 transition-colors"
        >
          <AlertCircle className="w-5 h-5 text-amber-600 shrink-0" />
          <div className="flex-1">
            <p className="text-sm font-medium text-amber-800">
              {totalPending} enregistrement{totalPending > 1 ? 's' : ''} en attente de validation
            </p>
            <p className="text-xs text-amber-600">Cliquez pour voir et valider</p>
          </div>
          <Clock className="w-4 h-4 text-amber-400" />
        </Link>
      )}

      {/* CNSS */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Données CNSS</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {cnssModels.map(([slug, config]) => {
            const Icon = modelIcons[slug] || Database;
            const pendingCount = pending[slug]?.count || 0;
            return (
              <Link
                key={slug}
                href={`/admin/data/${slug}`}
                className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-blue-600" />
                  </div>
                  {pendingCount > 0 && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                      {pendingCount} en attente
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-gray-900">{config.labelPlural}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {loading ? '...' : (counts[slug] ?? 0).toLocaleString('fr-FR')}
                </p>
              </Link>
            );
          })}
        </div>
      </div>

      {/* TNS */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Données TNS</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {tnsModels.map(([slug, config]) => {
            const Icon = modelIcons[slug] || Database;
            const pendingCount = pending[slug]?.count || 0;
            return (
              <Link
                key={slug}
                href={`/admin/data/${slug}`}
                className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-blue-600" />
                  </div>
                  {pendingCount > 0 && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                      {pendingCount} en attente
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-gray-900">{config.labelPlural}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {loading ? '...' : (counts[slug] ?? 0).toLocaleString('fr-FR')}
                </p>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Referentiels (Prestataires, Prescripteurs) */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Referentiels</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {referentielsModels.map(([slug, config]) => {
            const Icon = modelIcons[slug] || Database;
            const pendingCount = pending[slug]?.count || 0;
            return (
              <Link
                key={slug}
                href={`/admin/data/${slug}`}
                className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-blue-600" />
                  </div>
                  {pendingCount > 0 && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                      {pendingCount} en attente
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-gray-900">{config.labelPlural}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {loading ? '...' : (counts[slug] ?? 0).toLocaleString('fr-FR')}
                </p>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Medical (Diseases, ALD) */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Données Médicales</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {medicalModels.map(([slug, config]) => {
            const Icon = modelIcons[slug] || Database;
            const pendingCount = pending[slug]?.count || 0;
            return (
              <Link
                key={slug}
                href={`/admin/data/${slug}`}
                className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg bg-rose-50 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-rose-600" />
                  </div>
                  {pendingCount > 0 && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                      {pendingCount} en attente
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-gray-900">{config.labelPlural}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {loading ? '...' : (counts[slug] ?? 0).toLocaleString('fr-FR')}
                </p>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Patients */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">Patients</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {patientsModels.map(([slug, config]) => {
            const Icon = modelIcons[slug] || Database;
            const pendingCount = pending[slug]?.count || 0;
            return (
              <Link
                key={slug}
                href={`/admin/data/${slug}`}
                className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow"
              >
                <div className="flex items-center justify-between mb-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-50 flex items-center justify-center">
                    <Icon className="w-5 h-5 text-blue-600" />
                  </div>
                  {pendingCount > 0 && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-700">
                      {pendingCount} en attente
                    </span>
                  )}
                </div>
                <p className="text-sm font-medium text-gray-900">{config.labelPlural}</p>
                <p className="text-2xl font-bold text-gray-900 mt-1">
                  {loading ? '...' : (counts[slug] ?? 0).toLocaleString('fr-FR')}
                </p>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
