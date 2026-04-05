'use client';

import { ReactNode, useState, useEffect } from 'react';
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
  UserCheck,
  HeartPulse,
  Users,
} from 'lucide-react';
import { ModeProvider, PrestaProvider, usePresta, useMode } from './context';
import { getGlobalTypesPrestataire, getStats } from '@/lib/api';
import { getTnsStats } from '@/lib/tns-api';

// ---------------------------------------------------------------------------
// Nav items per mode
// ---------------------------------------------------------------------------

const cnssNavItems = [
  { href: '/', label: 'Accueil', icon: Home, exact: true },
  { href: '/actes', label: 'Actes Médicaux', icon: Stethoscope },
  { href: '/produits', label: 'Produits', icon: Pill },
  { href: '/sejours', label: 'Séjours Hospitaliers', icon: BedDouble },
  { href: '/prestataires', label: 'Prestataires', icon: Building2 },
  { href: '/prescripteurs', label: 'Prescripteurs', icon: UserCheck },
  { href: '/pathologies', label: 'Pathologies', icon: HeartPulse },
  { href: '/patients?regime=cnss', label: 'Patients', icon: Users },
  { href: '/outils', label: 'Outils', icon: Wrench },
];

const tnsNavItems = [
  { href: '/tns', label: 'Accueil', icon: Home, exact: true },
  { href: '/tns/actes', label: 'Actes Médicaux', icon: Stethoscope },
  { href: '/tns/produits', label: 'Produits', icon: Pill },
  { href: '/tns/hospitalisation', label: 'Hospitalisation', icon: BedDouble },
  { href: '/patients?regime=tns', label: 'Patients', icon: Users },
  { href: '/tns/outils', label: 'Outils', icon: Wrench },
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

  const navItems = isTns ? tnsNavItems : cnssNavItems;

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

      {/* Main Content */}
      <main className="flex-1 pb-20 md:pb-0">{children}</main>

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
// Root export
// ---------------------------------------------------------------------------

export default function ClientLayout({ children }: { children: ReactNode }) {
  return (
    <ModeProvider>
      <PrestaProvider>
        <LayoutInner>{children}</LayoutInner>
      </PrestaProvider>
    </ModeProvider>
  );
}
