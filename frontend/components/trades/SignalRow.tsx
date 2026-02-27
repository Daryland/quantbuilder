'use client';
import { useState } from 'react';
import { ArrowUp, ArrowDown, Play, X, ChevronDown, ChevronUp } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import { api } from '@/lib/api';
import type { Signal } from '@/types';

interface SignalRowProps {
  signal: Signal;
  onUpdate: () => void;
}

function RegimeBadges({ regime }: { regime: Record<string, unknown> | null }) {
  if (!regime) return null;
  const badges = [];
  if (regime.trend === 'bull') badges.push({ label: 'Bull', color: 'border-[var(--profit)]/50 text-[var(--profit)]' });
  if (regime.trend === 'bear') badges.push({ label: 'Bear', color: 'border-[var(--loss)]/50 text-[var(--loss)]' });
  if (regime.macro_risk) badges.push({ label: 'FOMC Risk', color: 'border-[var(--warning-color)]/50 text-[var(--warning-color)]' });
  const fg = regime.fg_value as number;
  if (fg !== undefined) {
    if (fg <= 25) badges.push({ label: `F&G: ${fg.toFixed(0)} Extreme Fear`, color: 'border-[var(--loss)]/50 text-[var(--loss)]' });
    else if (fg >= 75) badges.push({ label: `F&G: ${fg.toFixed(0)} Extreme Greed`, color: 'border-[var(--warning-color)]/50 text-[var(--warning-color)]' });
    else badges.push({ label: `F&G: ${fg.toFixed(0)}`, color: 'border-border text-muted-foreground' });
  }
  return (
    <div className="flex gap-1 flex-wrap">
      {badges.map((b, i) => (
        <Badge key={i} variant="outline" className={cn('text-xs px-1.5 py-0', b.color)}>
          {b.label}
        </Badge>
      ))}
    </div>
  );
}

export function SignalRow({ signal, onUpdate }: SignalRowProps) {
  const [expanded, setExpanded] = useState(false);
  const [loading, setLoading] = useState(false);
  const isLong = signal.direction === 1;

  const rationale = signal.rationale as Record<string, unknown> | null;

  async function execute() {
    setLoading(true);
    try {
      await api.executeSignal(signal.id);
      onUpdate();
    } catch (e: any) {
      alert(`Execute failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function skip() {
    setLoading(true);
    try {
      await api.skipSignal(signal.id);
      onUpdate();
    } catch (e: any) {
      alert(`Skip failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="border border-border rounded-md bg-card overflow-hidden">
      <div className="flex items-center gap-3 p-3">
        {/* Direction icon */}
        <div className={cn(
          'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0',
          isLong ? 'bg-[var(--profit)]/15' : 'bg-[var(--loss)]/15',
        )}>
          {isLong
            ? <ArrowUp className="h-4 w-4 text-[var(--profit)]" />
            : <ArrowDown className="h-4 w-4 text-[var(--loss)]" />}
        </div>

        {/* Ticker + strategy */}
        <div className="w-20 flex-shrink-0">
          <p className="font-bold text-foreground">{signal.ticker}</p>
          <p className="text-xs text-muted-foreground">{signal.strategy_id}</p>
        </div>

        {/* Entry/Stop/Target */}
        <div className="hidden sm:flex gap-4 text-xs flex-shrink-0">
          <div>
            <p className="text-muted-foreground">Entry</p>
            <p className="font-medium">${signal.proposed_entry?.toFixed(2)}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Stop</p>
            <p className="font-medium text-loss">${signal.proposed_stop?.toFixed(2)}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Target</p>
            <p className="font-medium text-profit">${signal.proposed_target?.toFixed(2)}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Size</p>
            <p className="font-medium">{signal.proposed_size} sh</p>
          </div>
        </div>

        {/* Strength */}
        <div className="hidden md:flex items-center gap-1 flex-shrink-0">
          <div className="w-16 h-1.5 bg-[#2a2d3e] rounded-full overflow-hidden">
            <div
              className="h-full bg-primary rounded-full"
              style={{ width: `${(signal.signal_strength || 0) * 100}%` }}
            />
          </div>
          <span className="text-xs text-muted-foreground">{((signal.signal_strength || 0) * 100).toFixed(0)}%</span>
        </div>

        {/* Regime badges */}
        <div className="flex-1 hidden lg:block">
          <RegimeBadges regime={signal.regime_snapshot as Record<string, unknown> | null} />
        </div>

        {/* Actions */}
        <div className="flex items-center gap-1 flex-shrink-0">
          <Button
            size="sm"
            variant="outline"
            className="text-xs h-7 border-[var(--profit)]/50 text-[var(--profit)] hover:bg-[var(--profit)]/10"
            onClick={execute}
            disabled={loading}
          >
            <Play className="h-3 w-3 mr-1" />
            Execute
          </Button>
          <Button
            size="sm"
            variant="ghost"
            className="text-xs h-7 text-muted-foreground"
            onClick={skip}
            disabled={loading}
          >
            <X className="h-3 w-3 mr-1" />
            Skip
          </Button>
          <button
            className="p-1 text-muted-foreground hover:text-foreground"
            onClick={() => setExpanded(!expanded)}
          >
            {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Expanded rationale */}
      {expanded && rationale && (
        <div className="border-t border-border bg-[#13151f] p-3 text-xs grid grid-cols-2 sm:grid-cols-4 gap-2">
          {Object.entries(rationale).map(([k, v]) => (
            <div key={k}>
              <p className="text-muted-foreground capitalize">{k.replace(/_/g, ' ')}</p>
              <p className="font-medium">{String(v)}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
