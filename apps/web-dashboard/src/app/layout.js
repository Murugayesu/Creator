import './globals.css';
import Sidebar from '@/components/layout/Sidebar';

export const metadata = {
  title: 'Creator Mission Control',
  description: 'Command center for your personal AI SaaS factory',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>
        <Sidebar />
        <main style={{
          marginLeft: 'var(--sidebar-width)',
          minHeight: '100vh',
          background: 'var(--bg-base)',
        }}>
          {children}
        </main>
      </body>
    </html>
  );
}
