'use client';

import { createContext, useContext, useState, useEffect, ReactNode } from 'react';

// ---------------------------------------------------------------------------
// Mode context (CNSS / TNS)
// ---------------------------------------------------------------------------

export type AppMode = 'cnss' | 'tns';

interface ModeContextType {
  mode: AppMode;
  setMode: (m: AppMode) => void;
}

const ModeContext = createContext<ModeContextType>({
  mode: 'cnss',
  setMode: () => {},
});

export function ModeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<AppMode>('cnss');

  useEffect(() => {
    const saved = sessionStorage.getItem('referamu_mode');
    if (saved === 'tns') setModeState('tns');
  }, []);

  const setMode = (value: AppMode) => {
    setModeState(value);
    sessionStorage.setItem('referamu_mode', value);
  };

  return (
    <ModeContext.Provider value={{ mode, setMode }}>
      {children}
    </ModeContext.Provider>
  );
}

export function useMode() {
  return useContext(ModeContext);
}

// ---------------------------------------------------------------------------
// Prestataire filter context
// ---------------------------------------------------------------------------

interface PrestaContextType {
  globalPrestataire: string;
  setGlobalPrestataire: (value: string) => void;
}

const PrestaContext = createContext<PrestaContextType>({
  globalPrestataire: '',
  setGlobalPrestataire: () => {},
});

export function PrestaProvider({ children }: { children: ReactNode }) {
  const [globalPrestataire, setGlobalPrestataireState] = useState('');

  useEffect(() => {
    const saved = sessionStorage.getItem('presta_prestataire');
    if (saved) setGlobalPrestataireState(saved);
  }, []);

  const setGlobalPrestataire = (value: string) => {
    setGlobalPrestataireState(value);
    if (value) {
      sessionStorage.setItem('presta_prestataire', value);
    } else {
      sessionStorage.removeItem('presta_prestataire');
    }
  };

  return (
    <PrestaContext.Provider value={{ globalPrestataire, setGlobalPrestataire }}>
      {children}
    </PrestaContext.Provider>
  );
}

export function usePresta() {
  return useContext(PrestaContext);
}

// ---------------------------------------------------------------------------
// User auth context (public pages requiring login)
// ---------------------------------------------------------------------------

import {
  AppUser,
  userLogin as apiUserLogin,
  userLogout as apiUserLogout,
  getStoredUser,
  isUserAuthenticated,
} from '@/lib/api';

interface UserAuthContextType {
  user: AppUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  hasRole: (...roles: string[]) => boolean;
  hasPermission: (perm: string) => boolean;
}

const UserAuthContext = createContext<UserAuthContextType | null>(null);

export function UserAuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AppUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (isUserAuthenticated()) {
      setUser(getStoredUser());
    }
    setIsLoading(false);
  }, []);

  const login = async (username: string, password: string) => {
    const u = await apiUserLogin(username, password);
    setUser(u);
  };

  const logout = () => {
    setUser(null);
    apiUserLogout();
  };

  const hasRole = (...roles: string[]) => {
    if (!user) return false;
    return roles.some((r) => user.roles.includes(r));
  };

  const hasPermission = (perm: string) => {
    if (!user) return false;
    if (user.roles.includes('admin')) return true;
    return (user.permissions || []).includes(perm);
  };

  return (
    <UserAuthContext.Provider value={{ user, isLoading, isAuthenticated: !!user, login, logout, hasRole, hasPermission }}>
      {children}
    </UserAuthContext.Provider>
  );
}

export function useUserAuth() {
  const ctx = useContext(UserAuthContext);
  if (!ctx) throw new Error('useUserAuth must be used within UserAuthProvider');
  return ctx;
}
