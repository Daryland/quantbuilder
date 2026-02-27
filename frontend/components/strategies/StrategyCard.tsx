'use client';
import { Switch } from '@/components/ui/switch';
import { Badge } from '@/components/ui/badge';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';
import type { Strategy } from '@/types';

interface StrategyCardProps {
  strategy: Strategy;
  selected: boolean;
  onSelect: () => void;
  onUpdate: () => void;
}

export function StrategyCard({ strategy, selected, onSelect, onUpdate }: StrategyCardProps) {
  const perf = strategy.performance_cache as Record<string, number> | null;

  async function toggleAuto(val: boolean) {
    await api.toggleAutomation(strategy.id, val);
    onUpdate();
  }

  return (
    <div
      className={cn(
        'rounded-md border p-3 cursor-pointer transition-all',
        selected
          ? 'border-primary bg-primary/5'
          : 'border-border bg-card hover:border-border/80 hover:bg-accent/20',
      )}
      onClick={onSelect}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="font-semibold text-sm text-foreground truncate">{strategy.name}</p>
          <div className="flex items-center gap-1.5 mt-1 flex-wrap">
            <Badge variant="outline" className="text-xs px-1.5 py-0 border-border text-muted-foreground">
              {strategy.asset_class}
            </Badge>
            <Badge variant="outline" className="text-xs px-1.5 py-0 border-border text-muted-foreground">
              {strategy.style.replace(/_/g, ' ')}
            </Badge>
            {strategy.is_live && (
              <Badge variant="outline" className="text-xs px-1.5 py-0 border-primary/50 text-primary">
                LIVE
              </Badge>
            )}
          </div>
        </div>
        <div className="flex-shrink-0" onClick={e => e.stopPropagation()}>
          <Switch
            checked={strategy.automation_on}
            onCheckedChange={toggleAuto}
            className={strategy.automation_on ? 'data-[state=checked]:bg-[var(--profit)]' : ''}
          />
        </div>
      </div>

      {perf && (
        <div className="mt-2 grid grid-cols-3 gap-1 text-xs">
          <Stat label="CAGR" value={perf.cagr !== undefined ? `${perf.cagr.toFixed(1)}%` : '—'} positive={perf.cagr > 0} />
          <Stat label="MaxDD" value={perf.max_drawdown_pct !== undefined ? `${perf.max_drawdown_pct.toFixed(1)}%` : '—'} positive={false} />
          <Stat label="Sharpe" value={perf.sharpe !== undefined ? perf.sharpe.toFixed(2) : '—'} positive={perf.sharpe > 1} />
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, positive }: { label: string; value: string; positive: boolean }) {
  return (
    <div>
      <p className="text-muted-foreground">{label}</p>
      <p className={cn('font-medium', positive ? 'text-[var(--profit)]' : value === '—' ? 'text-muted-foreground' : 'text-[var(--loss)]')}>
        {value}
      </p>
    </div>
  );
}
