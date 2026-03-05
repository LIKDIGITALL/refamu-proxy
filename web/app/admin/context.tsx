'use client';

import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import {
  AdminUser,
  adminLogin as apiLogin,
  adminLogout as apiLogout,
  getAdminUser,
  isAdminAuthenticated,
} from '@/lib/admin-api';

interface AdminAuthContextType {
  user: AdminUser | null;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  hasRole: (...roles: string[]) => boolean;
}

const AdminAuthContext = createContext<AdminAuthContextType | null>(null);

export function AdminAuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (isAdminAuthenticated()) {
      setUser(getAdminUser());
    } else if (pathname !== '/admin/login' && !pathname.startsWith('/admin/restore-db')) {
      router.replace('/admin/login');
    }
    setIsLoading(false);
  }, [pathname, router]);

  const login = async (username: string, password: string) => {
    const u = await apiLogin(username, password);
    setUser(u);
    router.replace('/admin');
  };

  const logout = () => {
    setUser(null);
    apiLogout();
  };

  const hasRole = (...roles: string[]) => {
    if (!user) return false;
    return roles.some((r) => user.roles.includes(r));
  };

  return (
    <AdminAuthContext.Provider value={{ user, isLoading, login, logout, hasRole }}>
      {children}
    </AdminAuthContext.Provider>
  );
}

export function useAdminAuth() {
  const ctx = useContext(AdminAuthContext);
  if (!ctx) throw new Error('useAdminAuth must be used within AdminAuthProvider');
  return ctx;
}
