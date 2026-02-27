'use client';
import { TrendingUp, TrendingDown, Minus, AlertTriangle, Activity } from 'lucide-react';
import { cn } from '@/lib/utils';

interface RegimeTileProps {
  title: string;
  value: string;
  subtext?: string;
  variant?: 'bull' | 'bear' | 'neutral' | 'warning' | 'default';
  icon?: React.ReactNode;
  badge?: string;
}

const variantStyles = {
  bull: { border: 'border-[var(--profit)]/30', bg: 'bg-[var(--profit)]/5', text: 'text-[var(--profit)]' },
  bear: { border: 'border-[var(--loss)]/30', bg: 'bg-[var(--loss)]/5', text: 'text-[var(--loss)]' },
  warning: { border: 'border-[var(--warning-color)]/30', bg: 'bg-[var(--warning-color)]/5', text: 'text-[var(--warning-color)]' },
  neutral: { border: 'border-border', bg: '', text: 'text-foreground' },
  default: { border: 'border-border', bg: '', text: 'text-foreground' },
};

export function RegimeTile({ title, value, subtext, variant = 'default', icon, badge }: RegimeTileProps) {
  const styles = variantStyles[variant];

  return (
    <div className={cn(
      'rounded-lg border p-4 flex-1 min-w-0',
      'bg-card',
      styles.border,
      styles.bg,
    )}>
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs text-muted-foreground uppercase tracking-wider font-medium">{title}</p>
        {icon && <span className="text-muted-foreground">{icon}</span>}
      </div>
      <p className={cn('text-lg font-bold', styles.text)}>{value}</p>
      {subtext && <p className="text-xs text-muted-foreground mt-1 truncate">{subtext}</p>}
      {badge && (
        <span className={cn('inline-block mt-1 text-xs px-1.5 py-0.5 rounded border', styles.border, styles.text)}>
          {badge}
        </span>
      )}
    </div>
  );
}

// Helper: map regime data to tile props
export function RegimeTileFromData({ regime }: { regime: {
  trend: string; volatility: string; sentiment: string; fg_value: number;
  rate_path: string; macro_risk: boolean; gex_regime: string;
} | null }) {
  if (!regime) {
    return (
      <div className="flex gap-3 w-full overflow-x-auto pb-1">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex-1 min-w-[140px] h-24 bg-card border border-border rounded-lg animate-pulse" />
        ))}
      </div>
    );
  }

  const trendVariant = regime.trend === 'bull' ? 'bull' : regime.trend === 'bear' ? 'bear' : 'neutral';
  const sentimentVariant =
    regime.sentiment.includes('fear') ? 'bear' :
    regime.sentiment.includes('greed') ? 'bull' : 'neutral';
  const macroVariant = regime.macro_risk ? 'warning' : 'neutral';

  const sentimentLabel =
    regime.sentiment === 'extreme_fear' ? 'Extreme Fear' :
    regime.sentiment === 'fear' ? 'Fear' :
    regime.sentiment === 'greed' ? 'Greed' :
    regime.sentiment === 'extreme_greed' ? 'Extreme Greed' : 'Neutral';

  return (
    <div className="flex gap-3 w-full overflow-x-auto pb-1">
      <RegimeTile
        title="Market Trend"
        value={regime.trend.charAt(0).toUpperCase() + regime.trend.slice(1)}
        subtext={`Vol: ${regime.volatility}`}
        variant={trendVariant}
        icon={regime.trend === 'bull' ? <TrendingUp className="h-4 w-4" /> :
              regime.trend === 'bear' ? <TrendingDown className="h-4 w-4" /> :
              <Minus className="h-4 w-4" />}
      />
      <RegimeTile
        title="Fear & Greed"
        value={`${regime.fg_value.toFixed(0)} — ${sentimentLabel}`}
        subtext={`${regime.fg_value > 75 ? 'Caution: extreme levels' : regime.fg_value < 25 ? 'Contrarian opportunity' : 'Normal range'}`}
        variant={sentimentVariant}
        icon={<Activity className="h-4 w-4" />}
      />
      <RegimeTile
        title="GEX Regime"
        value={regime.gex_regime === 'unknown' ? 'N/A (Phase 2)' : regime.gex_regime}
        subtext="Gamma exposure positioning"
        variant="default"
      />
      <RegimeTile
        title="Fed Path"
        value={regime.rate_path.charAt(0).toUpperCase() + regime.rate_path.slice(1)}
        subtext="Interest rate regime"
        variant={regime.rate_path === 'cutting' ? 'bull' : regime.rate_path === 'hiking' ? 'bear' : 'neutral'}
      />
      <RegimeTile
        title="Macro Risk"
        value={regime.macro_risk ? 'EVENT RISK' : 'Clear'}
        subtext={regime.macro_risk ? 'FOMC/CPI within 3 days' : 'No major events'}
        variant={macroVariant}
        icon={regime.macro_risk ? <AlertTriangle className="h-4 w-4" /> : undefined}
      />
    </div>
  );
}
