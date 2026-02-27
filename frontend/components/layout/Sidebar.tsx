'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard, TrendingUp, Zap, PenSquare,
  FlaskConical, Settings, Activity,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const NAV = [
  { href: '/', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/strategies', label: 'Strategies', icon: TrendingUp },
  { href: '/trades', label: 'Trades', icon: Zap },
  { href: '/trade', label: 'Manual Trade', icon: PenSquare },
  { href: '/backtest', label: 'Backtest', icon: FlaskConical },
  { href: '/settings', label: 'Settings', icon: Settings },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-16 lg:w-56 flex-shrink-0 flex flex-col h-screen bg-[#13151f] border-r border-border fixed left-0 top-0 z-40">
      {/* Logo */}
      <div className="h-14 flex items-center px-4 border-b border-border">
        <Activity className="h-5 w-5 text-primary flex-shrink-0" />
        <span className="ml-2 font-bold text-foreground hidden lg:block text-sm tracking-wide">
          QuantBuilder
        </span>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4 space-y-1 px-2">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                'flex items-center gap-3 px-2 py-2.5 rounded-md text-sm font-medium transition-colors',
                active
                  ? 'bg-primary/15 text-primary'
                  : 'text-muted-foreground hover:bg-accent hover:text-foreground',
              )}
            >
              <Icon className="h-4 w-4 flex-shrink-0" />
              <span className="hidden lg:block">{label}</span>
            </Link>
          );
        })}
      </nav>

      {/* Version */}
      <div className="p-4 hidden lg:block">
        <p className="text-xs text-muted-foreground">v0.1.0 — Phase 1</p>
      </div>
    </aside>
  );
}
