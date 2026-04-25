'use client';

import { ReactNode, useState, useEffect, Suspense } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import Link from 'next/link';
import {
  Home,
  Stethoscope,
  Pill,
  BedDouble,
  Wrench,
  Menu,
  X,
  Filter,
  Building2,
  User,
  UserCheck,
  HeartPulse,
  Users,
  Shield,
  LogOut,
  Lock,
} from 'lucide-react';
import { ModeProvider, PrestaProvider, UserAuthProvider, usePresta, useMode, useUserAuth } from './context';
import { getGlobalTypesPrestataire, getStats } from '@/lib/api';
import { getTnsStats } from '@/lib/tns-api';

// ---------------------------------------------------------------------------
// Nav items per mode
// ---------------------------------------------------------------------------

// Permission keys for each page — admin has all by default
export const ALL_PERMISSIONS = [
  { key: 'actes', label: 'Actes Médicaux' },
  { key: 'produits', label: 'Produits' },
  { key: 'sejours', label: 'Séjours Hospitaliers' },
  { key: 'prestataires', label: 'Prestataires' },
  { key: 'prescripteurs', label: 'Prescripteurs' },
  { key: 'pathologies', label: 'Pathologies' },
  { key: 'patients', label: 'Patients' },
  { key: 'outils', label: 'Outils / Simulateurs' },
];

const cnssNavItems = [
  { href: '/', label: 'Accueil', icon: Home, exact: true, perm: null },
  { href: '/actes', label: 'Actes Médicaux', icon: Stethoscope, perm: 'actes' },
  { href: '/produits', label: 'Produits', icon: Pill, perm: 'produits' },
  { href: '/sejours', label: 'Séjours Hospitaliers', icon: BedDouble, perm: 'sejours' },
  { href: '/prestataires', label: 'Prestataires', icon: Building2, perm: 'prestataires' },
  { href: '/prescripteurs', label: 'Prescripteurs', icon: UserCheck, perm: 'prescripteurs' },
  { href: '/pathologies', label: 'Pathologies', icon: HeartPulse, perm: 'pathologies' },
  { href: '/patients?regime=cnss', label: 'Patients', icon: Users, perm: 'patients' },
  { href: '/outils', label: 'Outils', icon: Wrench, perm: 'outils' },
];

const tnsNavItems = [
  { href: '/tns', label: 'Accueil', icon: Home, exact: true, perm: null },
  { href: '/tns/actes', label: 'Actes Médicaux', icon: Stethoscope, perm: 'actes' },
  { href: '/tns/produits', label: 'Produits', icon: Pill, perm: 'produits' },
  { href: '/tns/hospitalisation', label: 'Hospitalisation', icon: BedDouble, perm: 'sejours' },
  { href: '/patients?regime=tns', label: 'Patients', icon: Users, perm: 'patients' },
  { href: '/tns/outils', label: 'Outils', icon: Wrench, perm: 'outils' },
];

// ---------------------------------------------------------------------------
// Mobile Filter Drawer (CNSS only)
// ---------------------------------------------------------------------------

function MobileFilterDrawer({
  isOpen,
  onClose,
  typesPrestataires,
  globalPrestataire,
  setGlobalPrestataire,
}: {
  isOpen: boolean;
  onClose: () => void;
  typesPrestataires: string[];
  globalPrestataire: string;
  setGlobalPrestataire: (v: string) => void;
}) {
  if (!isOpen) return null;

  return (
    <>
      <div
        className="fixed inset-0 bg-black/50 z-40 md:hidden"
        onClick={onClose}
      />
      <div className="fixed inset-y-0 right-0 w-80 max-w-full bg-white shadow-xl z-50 md:hidden">
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          <div className="flex items-center gap-2">
            <Filter className="w-5 h-5 text-amber-600" />
            <span className="font-semibold text-gray-900">Niveau de prestation</span>
          </div>
          <button
            type="button"
            title="Fermer"
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-gray-100 text-gray-500"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="p-4 space-y-2">
          <button
            type="button"
            onClick={() => {
              setGlobalPrestataire('');
              onClose();
            }}
            className={`w-full text-left px-4 py-3 rounded-lg transition-colors ${
              !globalPrestataire
                ? 'bg-amber-100 text-amber-800 font-medium'
                : 'hover:bg-gray-100 text-gray-700'
            }`}
          >
            Tous les niveaux
          </button>
          {typesPrestataires.map((t) => (
            <button
              type="button"
              key={t}
              onClick={() => {
                setGlobalPrestataire(t);
                onClose();
              }}
              className={`w-full text-left px-4 py-3 rounded-lg transition-colors ${
                globalPrestataire === t
                  ? 'bg-amber-100 text-amber-800 font-medium'
                  : 'hover:bg-gray-100 text-gray-700'
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>
    </>
  );
}

// ---------------------------------------------------------------------------
// Footer
// ---------------------------------------------------------------------------

function Footer() {
  const { mode } = useMode();
  const isTns = mode === 'tns';
  const [lastUpdate, setLastUpdate] = useState<string | null>(null);

  useEffect(() => {
    const fetchUpdate = async () => {
      try {
        if (isTns) {
          const data = await getTnsStats();
          setLastUpdate((data as unknown as Record<string, unknown>).derniere_mise_a_jour as string | null);
        } else {
          const data = await getStats();
          setLastUpdate(data.derniere_mise_a_jour as string | null);
        }
      } catch {
        // ignore
      }
    };
    fetchUpdate();
  }, [isTns]);

  const formatDate = (iso: string | null) => {
    if (!iso) return null;
    try {
      return new Date(iso).toLocaleDateString('fr-FR', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
      });
    } catch {
      return null;
    }
  };

  const dateStr = formatDate(lastUpdate);

  return (
    <footer className="bg-white border-t border-gray-200 mt-auto">
      <div className="px-4 lg:px-8 py-8">
        {/* Logos row */}
        <div className="flex flex-wrap items-center justify-center gap-10 mb-6">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/img/togo-coat-of-arms.avif" alt="Armoiries du Togo" className="h-14 w-auto object-contain" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/img/amu-logo.avif" alt="AMU" className="h-14 w-auto object-contain rounded-full" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/img/cnss-logo.avif" alt="CNSS" className="h-14 w-auto object-contain" />
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/img/logo-inam.png" alt="INAM" className="h-14 w-auto object-contain" />
        </div>

        {/* Text */}
        <div className="text-center">
          <p className="text-sm font-medium text-gray-700 mb-1">
            REFERAMU — Référentiel de l&apos;Assurance Maladie Universelle
            {isTns ? ' (TNS)' : ' (CNSS)'}
          </p>
          <p className="text-xs text-gray-500 mb-3">
            {isTns
              ? 'Régime des Travailleurs Non Salariés, République Togolaise'
              : 'Caisse Nationale de Sécurité Sociale (CNSS), République Togolaise'}
          </p>
          {dateStr && (
            <p className="text-xs text-gray-400 mb-3">
              Dernière mise à jour : {dateStr}
            </p>
          )}
          <div className="h-px bg-gray-200 max-w-xs mx-auto mb-3" />
          <p className="text-xs text-gray-400">
            &copy; {new Date().getFullYear()} CNSS — Tous droits réservés
          </p>
        </div>
      </div>
    </footer>
  );
}

// ---------------------------------------------------------------------------
// Mode Toggle
// ---------------------------------------------------------------------------

function ModeToggle() {
  const { mode, setMode } = useMode();
  const router = useRouter();
  const isTns = mode === 'tns';

  return (
    <div className="flex items-center bg-gray-100 rounded-lg p-0.5">
      <button
        type="button"
        onClick={() => {
          if (mode !== 'cnss') {
            setMode('cnss');
            router.push('/');
          }
        }}
        className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all whitespace-nowrap ${
          !isTns
            ? 'bg-cnss-500 text-white shadow-sm'
            : 'text-gray-600 hover:text-gray-800'
        }`}
      >
        AMU CNSS
      </button>
      <button
        type="button"
        onClick={() => {
          if (mode !== 'tns') {
            setMode('tns');
            router.push('/tns');
          }
        }}
        className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-all whitespace-nowrap ${
          isTns
            ? 'bg-tns-500 text-white shadow-sm'
            : 'text-gray-600 hover:text-gray-800'
        }`}
      >
        AMU TNS
      </button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// User Menu (admin link + logout)
// ---------------------------------------------------------------------------

function UserMenu({ mobile, onAction }: { mobile?: boolean; onAction?: () => void }) {
  const { user, isAuthenticated, logout } = useUserAuth();
  const router = useRouter();

  if (!isAuthenticated || !user) return null;

  const isAdmin = user.roles.includes('admin');

  const handleLogout = () => {
    logout();
    onAction?.();
    router.push('/');
  };

  if (mobile) {
    return (
      <div className="space-y-1">
        {isAdmin && (
          <Link
            href="/admin"
            onClick={onAction}
            className="flex items-center gap-3 px-3 py-3 rounded-lg text-sm font-medium text-blue-600 hover:bg-blue-50 transition-colors"
          >
            <Shield className="w-5 h-5" />
            Administration
          </Link>
        )}
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-3 py-3 rounded-lg text-sm font-medium text-red-600 hover:bg-red-50 transition-colors"
        >
          <LogOut className="w-5 h-5" />
          Deconnexion ({user.username})
        </button>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-1 ml-2 pl-2 border-l border-gray-200">
      {isAdmin && (
        <Link
          href="/admin"
          className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium text-blue-600 hover:bg-blue-50 transition-colors"
          title="Administration"
        >
          <Shield className="w-4 h-4" />
          Admin
        </Link>
      )}
      <button
        type="button"
        onClick={handleLogout}
        className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium text-gray-500 hover:bg-gray-100 hover:text-red-600 transition-colors"
        title={`Deconnexion (${user.username})`}
      >
        <LogOut className="w-4 h-4" />
      </button>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Layout Inner
// ---------------------------------------------------------------------------

function LayoutInner({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { mode, setMode } = useMode();
  const { globalPrestataire, setGlobalPrestataire } = usePresta();
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [filterDrawerOpen, setFilterDrawerOpen] = useState(false);
  const [typesPrestataires, setTypesPrestataires] = useState<string[]>([]);

  const isAdmin = pathname.startsWith('/admin');
  const isTns = mode === 'tns';

  // Auto-detect mode from URL (path or ?regime= query param)
  useEffect(() => {
    if (isAdmin) return;
    const regimeParam = searchParams.get('regime');
    const shouldBeTns = pathname.startsWith('/tns') || regimeParam === 'tns';
    if (shouldBeTns && mode !== 'tns') {
      setMode('tns');
    } else if (!shouldBeTns && mode !== 'cnss') {
      setMode('cnss');
    }
  }, [pathname, searchParams, mode, setMode, isAdmin]);

  // Load prestataire types (CNSS only)
  useEffect(() => {
    if (isTns || isAdmin) return;
    getGlobalTypesPrestataire()
      .then(setTypesPrestataires)
      .catch((err) => console.error('Erreur chargement types prestataires:', err));
  }, [isTns, isAdmin]);

  // Admin routes bypass public layout entirely
  if (isAdmin) {
    return <>{children}</>;
  }

  const { hasPermission } = useUserAuth();
  const allNavItems = isTns ? tnsNavItems : cnssNavItems;
  const navItems = allNavItems.filter((item) => !item.perm || hasPermission(item.perm));

  // Active colors per mode
  const activeClasses = isTns ? 'bg-tns-50 text-tns-700' : 'bg-cnss-50 text-cnss-700';
  const activeMobileText = isTns ? 'text-tns-600' : 'text-cnss-600';

  // Branding per mode
  const brandTitle = isTns ? 'REFERAMU TNS' : 'REFERAMU CNSS';
  const brandSubtitle = isTns ? 'Travailleurs Non Salariés' : 'Soins et produits pris en charge';

  const isActive = (href: string, exact?: boolean) =>
    exact ? pathname === href : pathname.startsWith(href);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* Header */}
      <header className="sticky top-0 z-40 bg-white border-b border-gray-200 shadow-sm">
        <div className="px-4 lg:px-8 h-14 flex items-center justify-between gap-3">
          {/* Logo + branding */}
          <Link href={isTns ? '/tns' : '/'} className="flex items-center gap-2 shrink-0">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/assets/img/amu-logo.avif" alt="AMU Logo" className="w-8 h-8 rounded-full shrink-0 object-contain" />
            <div className="hidden sm:block">
              <span className="font-bold text-gray-900">{brandTitle}</span>
              <p className="text-[10px] text-gray-500 leading-tight">{brandSubtitle}</p>
            </div>
          </Link>

          {/* Mode Toggle */}
          <ModeToggle />

          {/* Desktop links */}
          <nav className="hidden md:flex items-center gap-1 flex-1 justify-end">
            {navItems.map((item) => {
              const active = isActive(item.href, item.exact);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                    active
                      ? activeClasses
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                  }`}
                >
                  <item.icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
            <UserMenu />
          </nav>

          <div className="flex items-center gap-2 md:hidden">
            {/* Mobile filter button (CNSS only) */}
            {!isTns && typesPrestataires.length > 0 && (
              <button
                type="button"
                title="Filtrer par niveau de prestation"
                onClick={() => setFilterDrawerOpen(true)}
                className="p-2 rounded-lg hover:bg-amber-50 text-amber-600 relative"
              >
                <Filter className="w-5 h-5" />
                {globalPrestataire && (
                  <span className="absolute top-1 right-1 w-2 h-2 bg-amber-500 rounded-full" />
                )}
              </button>
            )}

            {/* Mobile hamburger */}
            <button
              type="button"
              title="Menu"
              className="p-2 rounded-lg hover:bg-gray-100"
              onClick={() => setDrawerOpen(true)}
            >
              <Menu className="w-5 h-5" />
            </button>
          </div>
        </div>
      </header>

      {/* Desktop Global Prestataire Filter Bar (CNSS only) */}
      {!isTns && typesPrestataires.length > 0 && (
        <div className="hidden md:block bg-amber-50 border-b border-amber-200 sticky top-14 z-30">
          <div className="px-4 lg:px-8 py-2 flex items-center gap-3">
            <Filter className="w-4 h-4 text-amber-600 shrink-0" />
            <span className="text-sm font-medium text-amber-800 whitespace-nowrap">
              Niveau de prestation :
            </span>
            <select
              title="Filtrer par niveau de prestation"
              value={globalPrestataire}
              onChange={(e) => setGlobalPrestataire(e.target.value)}
              className="border border-amber-300 rounded-lg px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-2 focus:ring-amber-400"
            >
              <option value="">Tous les niveaux</option>
              {typesPrestataires.map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
            {globalPrestataire && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-amber-200 text-amber-800">
                Filtrage actif
              </span>
            )}
          </div>
        </div>
      )}

      {/* Mobile Nav Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div className="fixed inset-0 bg-black/30" onClick={() => setDrawerOpen(false)} />
          <div className="fixed left-0 top-0 bottom-0 w-72 bg-white shadow-xl">
            <div className="p-4 border-b border-gray-200 flex items-center gap-3">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src="/assets/img/amu-logo.avif" alt="AMU Logo" className="w-8 h-8 rounded-full object-contain" />
              <div className="flex-1 min-w-0">
                <span className="font-bold text-gray-900">{brandTitle}</span>
                <p className="text-[10px] text-gray-500 leading-tight">{brandSubtitle}</p>
              </div>
              <button type="button" title="Fermer" onClick={() => setDrawerOpen(false)} className="p-1 rounded hover:bg-gray-100">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Mode toggle in drawer */}
            <div className="p-3 border-b border-gray-100">
              <ModeToggle />
            </div>

            <nav className="p-2">
              {navItems.map((item) => {
                const active = isActive(item.href, item.exact);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setDrawerOpen(false)}
                    className={`flex items-center gap-3 px-3 py-3 rounded-lg text-sm font-medium transition-colors ${
                      active
                        ? activeClasses
                        : 'text-gray-600 hover:bg-gray-50'
                    }`}
                  >
                    <item.icon className="w-5 h-5" />
                    {item.label}
                  </Link>
                );
              })}
            </nav>
            <div className="p-2 border-t border-gray-100">
              <UserMenu mobile onAction={() => setDrawerOpen(false)} />
            </div>
          </div>
        </div>
      )}

      {/* Mobile Filter Drawer (CNSS only) */}
      {!isTns && (
        <MobileFilterDrawer
          isOpen={filterDrawerOpen}
          onClose={() => setFilterDrawerOpen(false)}
          typesPrestataires={typesPrestataires}
          globalPrestataire={globalPrestataire}
          setGlobalPrestataire={setGlobalPrestataire}
        />
      )}

      {/* Main Content — with permission check */}
      <main className="flex-1 pb-20 md:pb-0">
        {(() => {
          const requiredPerm = getRequiredPermission(pathname);
          if (requiredPerm && !hasPermission(requiredPerm)) {
            return <AccessDenied />;
          }
          return children;
        })()}
      </main>

      {/* Footer — hidden on mobile (bottom nav takes its place) */}
      <div className="hidden md:block">
        <Footer />
      </div>

      {/* Mobile Bottom Nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 safe-area-pb z-30">
        <div className="flex justify-around py-1">
          {navItems.map((item) => {
            const active = isActive(item.href, item.exact);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex flex-col items-center gap-0.5 py-1.5 px-3 text-xs transition-colors ${
                  active ? activeMobileText : 'text-gray-500'
                }`}
              >
                <item.icon className="w-5 h-5" />
                <span className="truncate max-w-[60px]">{item.label.split(' ')[0]}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Auth Gate — requires login for all public pages
// ---------------------------------------------------------------------------

// Map routes to permission keys
const ROUTE_PERMISSIONS: { prefix: string; perm: string }[] = [
  { prefix: '/actes', perm: 'actes' },
  { prefix: '/produits', perm: 'produits' },
  { prefix: '/sejours', perm: 'sejours' },
  { prefix: '/prestataires', perm: 'prestataires' },
  { prefix: '/prescripteurs', perm: 'prescripteurs' },
  { prefix: '/pathologies', perm: 'pathologies' },
  { prefix: '/patients', perm: 'patients' },
  { prefix: '/outils', perm: 'outils' },
  { prefix: '/tns/actes', perm: 'actes' },
  { prefix: '/tns/produits', perm: 'produits' },
  { prefix: '/tns/hospitalisation', perm: 'sejours' },
  { prefix: '/tns/outils', perm: 'outils' },
];

function getRequiredPermission(pathname: string): string | null {
  for (const route of ROUTE_PERMISSIONS) {
    if (pathname === route.prefix || pathname.startsWith(route.prefix + '/') || pathname.startsWith(route.prefix + '?')) {
      return route.perm;
    }
  }
  return null;
}

function AccessDenied() {
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center px-4">
      <div className="w-16 h-16 rounded-full bg-red-50 flex items-center justify-center mb-4">
        <Shield className="w-8 h-8 text-red-400" />
      </div>
      <h2 className="text-xl font-bold text-gray-900 mb-2">Acc&egrave;s non autoris&eacute;</h2>
      <p className="text-sm text-gray-500 max-w-sm">
        Vous n&apos;avez pas la permission d&apos;acc&eacute;der &agrave; cette page.
        Contactez votre administrateur pour obtenir l&apos;acc&egrave;s.
      </p>
      <Link href="/" className="mt-6 px-4 py-2 bg-cnss-600 text-white text-sm font-medium rounded-lg hover:bg-cnss-700 transition-colors">
        Retour &agrave; l&apos;accueil
      </Link>
    </div>
  );
}

function AuthGate({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const { isAuthenticated, isLoading, hasPermission } = useUserAuth();

  // Admin has its own auth system, skip gate
  const isAdminRoute = pathname.startsWith('/admin');

  if (isAdminRoute) {
    return <>{children}</>;
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-gray-400 text-sm">Chargement...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <LoginInline />;
  }

  return <>{children}</>;
}

// ---------------------------------------------------------------------------
// Inline Login (shown when not authenticated on any public page)
// ---------------------------------------------------------------------------

function LoginInline() {
  const { login } = useUserAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(username, password);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ||
        'Identifiants incorrects';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex bg-gray-100">
      {/* Left — Login Form */}
      <div className="flex-1 flex flex-col items-center justify-center px-6 py-12 bg-white">
        {/* Logo */}
        <div className="mb-10">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img src="/assets/img/amu-logo.avif" alt="AMU" className="w-16 h-16 mx-auto rounded-full" />
        </div>

        {/* Welcome */}
        <h1 className="text-2xl font-bold text-gray-900 mb-1">Connexion</h1>
        <p className="text-sm text-gray-500 mb-8">Hub des donn&eacute;es de r&eacute;f&eacute;rence de l&apos;AMU</p>

        {error && (
          <div className="w-full max-w-sm mb-4 px-4 py-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="w-full max-w-sm space-y-5">
          <div>
            <label htmlFor="login-user" className="block text-sm font-medium text-gray-700 mb-1.5">
              Nom d&apos;utilisateur
            </label>
            <div className="relative">
              <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                <User className="w-4 h-4" />
              </div>
              <input
                id="login-user"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                autoFocus
                className="w-full border border-gray-300 rounded-lg pl-10 pr-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
                placeholder="utilisateur"
              />
            </div>
          </div>

          <div>
            <label htmlFor="login-pass" className="block text-sm font-medium text-gray-700 mb-1.5">
              Mot de passe
            </label>
            <div className="relative">
              <div className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">
                <Lock className="w-4 h-4" />
              </div>
              <input
                id="login-pass"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full border border-gray-300 rounded-lg pl-10 pr-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-cnss-500 focus:border-cnss-500"
                placeholder="••••••••"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-cnss-600 hover:bg-cnss-700 text-white font-semibold py-3 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? 'Connexion en cours...' : 'Se connecter'}
          </button>

          <div className="text-center">
            <button
              type="button"
              onClick={() => alert('Veuillez contacter votre administrateur pour r\u00e9initialiser votre mot de passe.')}
              className="text-sm text-cnss-600 hover:text-cnss-700 font-medium hover:underline"
            >
              Mot de passe oubli&eacute; ?
            </button>
          </div>
        </form>

        <p className="text-xs text-gray-400 mt-10">&copy; 2026 LIKSOFT</p>
      </div>

      {/* Right — Branding panel */}
      <div className="hidden lg:flex flex-1 flex-col items-center justify-center bg-gradient-to-br from-cnss-700 via-cnss-600 to-cnss-500 relative overflow-hidden">
        {/* Decorative circles */}
        <div className="absolute top-16 right-16 w-40 h-40 bg-white/5 rounded-full blur-2xl" />
        <div className="absolute bottom-20 left-16 w-56 h-56 bg-white/5 rounded-full blur-2xl" />
        <div className="absolute top-1/3 left-1/4 w-24 h-24 bg-white/10 rounded-full blur-xl" />

        <div className="relative text-center px-12">
          <h2 className="text-3xl font-bold text-white mb-1">SIAMU</h2>
          <p className="text-sm text-white/70 mb-4">Syst&egrave;me d&apos;Information AMU</p>
          <div className="w-12 h-0.5 bg-white/30 mx-auto mb-5" />
          <p className="text-lg text-white/90 font-medium mb-2">R&eacute;f&eacute;rentiels AMU</p>
          <p className="text-sm text-white/60 mb-6">R&eacute;publique Togolaise</p>
          <p className="text-xs text-white/40 max-w-xs mx-auto leading-relaxed">
            Assurance Maladie Universelle — R&eacute;f&eacute;rentiel des actes m&eacute;dicaux,
            produits pharmaceutiques, tarifs et prestataires conventionn&eacute;s.
          </p>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Root export
// ---------------------------------------------------------------------------

export default function ClientLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center"><div className="text-gray-400 text-sm">Chargement...</div></div>}>
      <UserAuthProvider>
        <AuthGate>
          <ModeProvider>
            <PrestaProvider>
              <LayoutInner>{children}</LayoutInner>
            </PrestaProvider>
          </ModeProvider>
        </AuthGate>
      </UserAuthProvider>
    </Suspense>
  );
}
