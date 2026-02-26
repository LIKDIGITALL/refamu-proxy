import { ReactNode } from 'react';
import { AdminAuthProvider } from './context';
import AdminLayoutComponent from './admin-layout';

export default function AdminRootLayout({ children }: { children: ReactNode }) {
  return (
    <AdminAuthProvider>
      <AdminLayoutComponent>{children}</AdminLayoutComponent>
    </AdminAuthProvider>
  );
}
