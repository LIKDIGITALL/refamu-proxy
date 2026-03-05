import { ReactNode } from 'react';

/**
 * Standalone layout for the restore-db page.
 * Does NOT wrap children in AdminAuthProvider — no JWT required.
 */
export default function RestoreDbLayout({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
