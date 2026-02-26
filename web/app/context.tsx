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
