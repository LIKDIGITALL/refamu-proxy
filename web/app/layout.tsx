import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { Geist, Geist_Mono } from 'next/font/google';
import './globals.css';
import ClientLayout from './client-layout';

const geistSans = Geist({ variable: '--font-geist-sans', subsets: ['latin'] });
const geistMono = Geist_Mono({ variable: '--font-geist-mono', subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'REFERAMU | Référentiel Actes & Médicaments AMU',
  description: 'Consultez le référentiel des actes médicaux et produits pharmaceutiques pris en charge par l\'AMU (CNSS et TNS) au Togo. Tarifs, taux de remboursement et historique des prix.',
  icons: {
    icon: '/logo-refamu.png',
    apple: '/logo-refamu.png',
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fr">
      <body className={`${geistSans.variable} ${geistMono.variable} antialiased`}>
        <ClientLayout>{children}</ClientLayout>
      </body>
    </html>
  );
}
