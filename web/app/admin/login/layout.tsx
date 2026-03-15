import { ReactNode } from 'react';
import { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Connexion | REFERENCES AMU - Administration',
  icons: {
    icon: '/logo-refamu.png',
    apple: '/logo-refamu.png',
  },
};

export default function LoginLayout({ children }: { children: ReactNode }) {
  return children;
}
