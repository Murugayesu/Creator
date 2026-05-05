'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard, Package, Activity, Settings, MessageSquare,
  Factory, ChevronRight
} from 'lucide-react';
import styles from './Sidebar.module.css';

const NAV_ITEMS = [
  { href: '/',         label: 'Command Center', icon: LayoutDashboard },
  { href: '/products', label: 'Products',       icon: Package },
  { href: '/chat',     label: 'Chat',           icon: MessageSquare },
  { href: '/monitor',  label: 'Agent Monitor',  icon: Activity },
  { href: '/settings', label: 'Settings',       icon: Settings },
];

export default function Sidebar() {
  const pathname = usePathname() || '';

  return (
    <aside className={styles.sidebar}>
      <div className={styles.logo}>
        <div className={styles.logoIcon}><Factory size={20} /></div>
        <div>
          <div className={styles.logoText}>Creator</div>
          <div className={styles.logoSub}>Mission Control</div>
        </div>
      </div>

      <nav className={styles.nav}>
        {NAV_ITEMS.map(item => {
          const isActive = item.href === '/' 
            ? pathname === '/' 
            : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`${styles.navItem} ${isActive ? styles.navItemActive : ''}`}
            >
              <item.icon size={16} />
              <span>{item.label}</span>
              {isActive && <ChevronRight size={14} className={styles.navArrow} />}
            </Link>
          );
        })}
      </nav>

      <div className={styles.footer}>
        <div className={styles.footerVersion}>v0.1.0</div>
        <div className={styles.footerLink}>
          <a href="http://localhost:8000/docs" target="_blank" rel="noopener noreferrer">
            API Docs ↗
          </a>
        </div>
      </div>
    </aside>
  );
}
