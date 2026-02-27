'use client';
import { useEffect, useState } from 'react';
import { Bell, Power } from 'lucide-react';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { usePortfolioStore, useAppStore } from '@/lib/store';
import { api } from '@/lib/api';
import { cn } from '@/lib/utils';

function ETClock() {
  const [time, setTime] = useState('');
  useEffect(() => {
    const tick = () => {
      const et = new Date().toLocaleTimeString('en-US', {
        timeZone: 'America/New_York',
        hour: '2-digit', minute: '2-digit', second: '2-digit',
      });
      setTime(`${et} ET`);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);
  return <span className="text-xs text-muted-foreground font-mono">{time}</span>;
}

export function TopBar() {
  const { summary } = usePortfolioStore();
  const { globalAutomationOn, setGlobalAutomation, circuitBreakerActive, circuitBreakerMessage } = useAppStore();

  const handleAutomationToggle = async (val: boolean) => {
    try {
      await api.updateRiskConfig({ global_automation_on: val });
      setGlobalAutomation(val);
    } catch (e) {
      console.error('Failed to toggle automation', e);
    }
  };

  const dailyPl = summary?.daily_pl ?? 0;
  const dailyPlPct = summary?.daily_pl_pct ?? 0;
  const equity = summary?.equity ?? 0;
  const isPositive = dailyPl >= 0;

  return (
    <header className="h-14 flex items-center justify-between px-4 border-b border-border bg-[#13151f] sticky top-0 z-30">
      {/* Left: clock */}
      <ETClock />

      {/* Center: circuit breaker alert */}
      {circuitBreakerActive && (
        <div className="flex items-center gap-2 px-3 py-1 bg-destructive/20 border border-destructive/40 rounded-md">
          <Power className="h-3 w-3 text-destructive" />
          <span className="text-xs text-destructive font-medium">{circuitBreakerMessage}</span>
        </div>
      )}

      {/* Right: equity, P&L, automation */}
      <div className="flex items-center gap-4">
        {equity > 0 && (
          <div className="hidden sm:flex items-center gap-3">
            <div className="text-right">
              <p className="text-xs text-muted-foreground">Equity</p>
              <p className="text-sm font-semibold">${equity.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
            </div>
            <div className="text-right">
              <p className="text-xs text-muted-foreground">Daily P&L</p>
              <p className={cn('text-sm font-semibold', isPositive ? 'text-profit' : 'text-loss')}>
                {isPositive ? '+' : ''}{dailyPl.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                <span className="text-xs ml-1">({isPositive ? '+' : ''}{dailyPlPct.toFixed(2)}%)</span>
              </p>
            </div>
          </div>
        )}

        {/* Automation global toggle */}
        <div className="flex items-center gap-2 border border-border rounded-md px-3 py-1.5">
          <span className="text-xs text-muted-foreground hidden sm:block">Auto</span>
          <Switch
            checked={globalAutomationOn}
            onCheckedChange={handleAutomationToggle}
            className={globalAutomationOn ? 'data-[state=checked]:bg-[var(--profit)]' : ''}
          />
          <Badge
            variant="outline"
            className={cn(
              'text-xs px-1.5 py-0',
              globalAutomationOn
                ? 'border-[var(--profit)] text-[var(--profit)]'
                : 'border-muted-foreground text-muted-foreground',
            )}
          >
            {globalAutomationOn ? 'ON' : 'OFF'}
          </Badge>
        </div>

        <button className="p-1.5 rounded-md hover:bg-accent text-muted-foreground hover:text-foreground transition-colors">
          <Bell className="h-4 w-4" />
        </button>
      </div>
    </header>
  );
}
