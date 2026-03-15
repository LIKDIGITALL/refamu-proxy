'use client';

import { ReactNode, useState } from 'react';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import {
  LayoutDashboard,
  Stethoscope,
  Pill,
  DollarSign,
  BedDouble,
  Building2,
  UserCheck,
  FolderTree,
  Clock,
  RefreshCw,
  Users,
  ScrollText,
  Menu,
  X,
  LogOut,
  ChevronDown,
  ChevronRight,
  Activity,
  UserRound,
  Radio,
  Download,
  HardDrive,
  Upload,
  BarChart3,
  HeartPulse,
  ShieldCheck,
  BookOpen,
} from 'lucide-react';
import { useAdminAuth } from './context';
import { getModelsByGroup, type ModelConfig } from '@/lib/admin-model-registry';
import { adminDownloadBackup } from '@/lib/admin-api';

// ---------------------------------------------------------------------------
// Nav config
// ---------------------------------------------------------------------------

const cnssModels = getModelsByGroup('cnss');
const tnsModels = getModelsByGroup('tns');
const patientsModels = getModelsByGroup('patients');
const referentielsModels = getModelsByGroup('referentiels');
const medicalModels = getModelsByGroup('medical');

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

// ---------------------------------------------------------------------------
// Sidebar
// ---------------------------------------------------------------------------

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user, hasRole } = useAdminAuth();
  const [cnssOpen, setCnssOpen] = useState(pathname.includes('/admin/data/') && !pathname.includes('tns') && !pathname.includes('diseases') && !pathname.includes('ald'));
  const [tnsOpen, setTnsOpen] = useState(pathname.includes('/admin/data/tns'));
  const [patientsOpen, setPatientsOpen] = useState(pathname.includes('/admin/patients'));
  const [medicalOpen, setMedicalOpen] = useState(pathname.includes('/admin/data/diseases') || pathname.includes('/admin/data/ald'));

  const isActive = (href: string) => pathname === href;
  const isGroupActive = (group: string) =>
    pathname.startsWith('/admin/data/') &&
    (group === 'tns' ? pathname.includes('tns') : !pathname.includes('tns'));

  const linkClass = (href: string) =>
    `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive(href)
        ? 'bg-blue-50 text-blue-700'
        : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
    }`;

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-4 py-3 border-b border-gray-200">
        <Link href="/admin" className="flex items-center gap-2" onClick={onNavigate}>
          <Image
            src="/logo-refamu.png"
            alt="REFERAMU"
            width={100}
            height={24}
            className="h-auto w-auto"
          />
          <div className="h-5 w-px bg-gray-300" />
          <span className="text-sm font-bold text-gray-900">Admin</span>
        </Link>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-1">
        <Link href="/admin" className={linkClass('/admin')} onClick={onNavigate}>
          <LayoutDashboard className="w-4 h-4" />
          Tableau de bord
        </Link>

        {/* CNSS group */}
        <button
          type="button"
          onClick={() => setCnssOpen(!cnssOpen)}
          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
            isGroupActive('cnss') ? 'text-blue-700' : 'text-gray-600 hover:bg-gray-100'
          }`}
        >
          <span>Données CNSS</span>
          {cnssOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </button>
        {cnssOpen && (
          <div className="ml-2 space-y-0.5">
            <Link href="/admin/categories" className={linkClass('/admin/categories')} onClick={onNavigate}>
              <FolderTree className="w-4 h-4" />
              Catégories
            </Link>
            {cnssModels.map((m) => {
              const Icon = modelIcons[m.slug] || FolderTree;
              const href = `/admin/data/${m.slug}`;
              return (
                <Link key={m.slug} href={href} className={linkClass(href)} onClick={onNavigate}>
                  <Icon className="w-4 h-4" />
                  {m.labelPlural}
                </Link>
              );
            })}
          </div>
        )}

        {/* TNS group */}
        <button
          type="button"
          onClick={() => setTnsOpen(!tnsOpen)}
          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
            isGroupActive('tns') ? 'text-blue-700' : 'text-gray-600 hover:bg-gray-100'
          }`}
        >
          <span>Données TNS</span>
          {tnsOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </button>
        {tnsOpen && (
          <div className="ml-2 space-y-0.5">
            {tnsModels.map((m) => {
              const Icon = modelIcons[m.slug] || FolderTree;
              const href = `/admin/data/${m.slug}`;
              return (
                <Link key={m.slug} href={href} className={linkClass(href)} onClick={onNavigate}>
                  <Icon className="w-4 h-4" />
                  {m.labelPlural}
                </Link>
              );
            })}
          </div>
        )}

        {/* Patients group */}
        <button
          type="button"
          onClick={() => setPatientsOpen(!patientsOpen)}
          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
            pathname.includes('/admin/patients') ? 'text-blue-700' : 'text-gray-600 hover:bg-gray-100'
          }`}
        >
          <span>Patients</span>
          {patientsOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </button>
        {patientsOpen && (
          <div className="ml-2 space-y-0.5">
            <Link href="/admin/patients/new" className={linkClass('/admin/patients/new')} onClick={onNavigate}>
              <UserRound className="w-4 h-4" />
              Nouveau patient
            </Link>
            {patientsModels.map((m) => {
              const Icon = modelIcons[m.slug] || UserRound;
              const href = `/admin/data/${m.slug}`;
              return (
                <Link key={m.slug} href={href} className={linkClass(href)} onClick={onNavigate}>
                  <Icon className="w-4 h-4" />
                  {m.labelPlural}
                </Link>
              );
            })}
          </div>
        )}

        {/* Medical group (Diseases, ALD) */}
        <button
          type="button"
          onClick={() => setMedicalOpen(!medicalOpen)}
          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
            pathname.includes('/admin/data/diseases') || pathname.includes('/admin/data/ald') ? 'text-blue-700' : 'text-gray-600 hover:bg-gray-100'
          }`}
        >
          <span>Données Médicales</span>
          {medicalOpen ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </button>
        {medicalOpen && (
          <div className="ml-2 space-y-0.5">
            {medicalModels.map((m) => {
              const Icon = modelIcons[m.slug] || HeartPulse;
              const href = `/admin/data/${m.slug}`;
              return (
                <Link key={m.slug} href={href} className={linkClass(href)} onClick={onNavigate}>
                  <Icon className="w-4 h-4" />
                  {m.labelPlural}
                </Link>
              );
            })}
          </div>
        )}

        {/* Referentiels (root level) */}
        {referentielsModels.map((m) => {
          const Icon = modelIcons[m.slug] || FolderTree;
          const href = `/admin/data/${m.slug}`;
          return (
            <Link key={m.slug} href={href} className={linkClass(href)} onClick={onNavigate}>
              <Icon className="w-4 h-4" />
              {m.labelPlural}
            </Link>
          );
        })}

        {/* Separator */}
        <div className="h-px bg-gray-200 my-2" />

        {hasRole('admin', 'manager') && (
          <Link href="/admin/pending" className={linkClass('/admin/pending')} onClick={onNavigate}>
            <Clock className="w-4 h-4" />
            En attente
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/updates" className={linkClass('/admin/updates')} onClick={onNavigate}>
            <RefreshCw className="w-4 h-4" />
            Mise à jour
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/import" className={linkClass('/admin/import')} onClick={onNavigate}>
            <Upload className="w-4 h-4" />
            Import de données
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/monitoring" className={linkClass('/admin/monitoring')} onClick={onNavigate}>
            <BarChart3 className="w-4 h-4" />
            Monitoring MQ
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/mq-consumer" className={linkClass('/admin/mq-consumer')} onClick={onNavigate}>
            <Activity className="w-4 h-4" />
            Consumer MQ
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/subscribers" className={linkClass('/admin/subscribers')} onClick={onNavigate}>
            <Radio className="w-4 h-4" />
            Clients & Souscriptions
          </Link>
        )}

        {hasRole('admin', 'manager') && (
          <Link href="/admin/types-prestataire" className={linkClass('/admin/types-prestataire')} onClick={onNavigate}>
            <Building2 className="w-4 h-4" />
            Types Prestataire
          </Link>
        )}

        {hasRole('admin') && (
          <>
            <Link href="/admin/users" className={linkClass('/admin/users')} onClick={onNavigate}>
              <Users className="w-4 h-4" />
              Utilisateurs
            </Link>
            <Link href="/admin/audit-log" className={linkClass('/admin/audit-log')} onClick={onNavigate}>
              <ScrollText className="w-4 h-4" />
              Journal d&apos;audit
            </Link>
            <Link href="/admin/backup" className={linkClass('/admin/backup')} onClick={onNavigate}>
              <HardDrive className="w-4 h-4" />
              Sauvegardes
            </Link>
            <Link href="/docs" className={linkClass('/docs')} onClick={onNavigate}>
              <BookOpen className="w-4 h-4" />
              Documentation
            </Link>
          </>
        )}
      </nav>

      {/* Footer */}
      <div className="px-3 py-3 border-t border-gray-200 space-y-2">
        {hasRole('admin') && (
          <button
            type="button"
            onClick={() => adminDownloadBackup()}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 transition-colors"
          >
            <Download className="w-4 h-4" />
            Sauvegarder
          </button>
        )}
        <div className="flex items-center gap-2 px-3 py-2">
          <div className="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center text-blue-700 font-semibold text-xs">
            {user?.username?.charAt(0).toUpperCase() || '?'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">{user?.username}</p>
            <p className="text-xs text-gray-500 truncate">{user?.roles?.join(', ')}</p>
          </div>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Admin Layout
// ---------------------------------------------------------------------------

export default function AdminLayout({ children }: { children: ReactNode }) {
  const { user, isLoading, logout } = useAdminAuth();
  const pathname = usePathname();
  const [drawerOpen, setDrawerOpen] = useState(false);

  // Login & restore-db pages render without admin chrome
  if (pathname === '/admin/login' || pathname.startsWith('/admin/restore-db')) {
    return <>{children}</>;
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-400">Chargement...</div>
      </div>
    );
  }

  if (!user) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-white border-r border-gray-200">
        <Sidebar />
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="fixed inset-0 bg-black/30" onClick={() => setDrawerOpen(false)} />
          <div className="fixed left-0 top-0 bottom-0 w-72 bg-white shadow-xl">
            <div className="absolute top-3 right-3">
              <button
                type="button"
                title="Fermer"
                onClick={() => setDrawerOpen(false)}
                className="p-1.5 rounded-lg hover:bg-gray-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <Sidebar onNavigate={() => setDrawerOpen(false)} />
          </div>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-white border-b border-gray-200 shadow-sm">
          <div className="px-4 lg:px-6 h-14 flex items-center justify-between">
            <button
              type="button"
              title="Menu"
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden p-2 rounded-lg hover:bg-gray-100"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="hidden lg:block" />
            <div className="flex items-center gap-3">
              <Link href="/" className="text-sm text-gray-500 hover:text-gray-700 transition-colors">
                Voir le site
              </Link>
              <button
                type="button"
                onClick={logout}
                className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-red-600 transition-colors"
              >
                <LogOut className="w-4 h-4" />
                <span className="hidden sm:inline">Déconnexion</span>
              </button>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 lg:p-6">{children}</main>
      </div>
    </div>
  );
}
