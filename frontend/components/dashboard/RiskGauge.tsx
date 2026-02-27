'use client';
import { cn } from '@/lib/utils';

interface RiskGaugeProps {
  label: string;
  value: number;    // current value (0-100 scale for display)
  limit: number;    // limit value (0-100 scale for display)
  unit?: string;    // '%' by default
  warningThreshold?: number;  // pct of limit to turn warning
  dangerThreshold?: number;   // pct of limit to turn danger
}

export function RiskGauge({
  label, value, limit, unit = '%',
  warningThreshold = 0.70,
  dangerThreshold = 0.90,
}: RiskGaugeProps) {
  const pct = Math.min(value / (limit || 1), 1.0);
  const angle = pct * 180;   // 0 to 180 degrees
  const isWarning = pct >= warningThreshold;
  const isDanger = pct >= dangerThreshold;

  const color = isDanger ? 'var(--loss)' : isWarning ? 'var(--warning-color)' : 'var(--profit)';
  const trackColor = '#2a2d3e';

  // SVG arc path
  const r = 36;
  const cx = 50, cy = 50;
  const startX = cx - r, startY = cy;
  const endX = cx + r, endY = cy;

  function polarToCart(deg: number) {
    const rad = (deg - 180) * (Math.PI / 180);
    return {
      x: cx + r * Math.cos(rad),
      y: cy + r * Math.sin(rad),
    };
  }

  const endPoint = polarToCart(angle);
  const largeArc = angle > 180 ? 1 : 0;

  const trackPath = `M ${startX} ${startY} A ${r} ${r} 0 0 1 ${endX} ${endY}`;
  const fillPath = pct > 0
    ? `M ${startX} ${startY} A ${r} ${r} 0 ${largeArc} 1 ${endPoint.x} ${endPoint.y}`
    : '';

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 20 100 60" className="w-32 h-20">
        {/* Track */}
        <path
          d={trackPath}
          fill="none"
          stroke={trackColor}
          strokeWidth="7"
          strokeLinecap="round"
        />
        {/* Fill */}
        {fillPath && (
          <path
            d={fillPath}
            fill="none"
            stroke={color}
            strokeWidth="7"
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 0.5s ease' }}
          />
        )}
        {/* Center value */}
        <text x="50" y="55" textAnchor="middle" fontSize="11" fill={color} fontWeight="bold">
          {value.toFixed(1)}{unit}
        </text>
      </svg>
      <div className="text-center -mt-1">
        <p className="text-xs text-muted-foreground">{label}</p>
        <p className="text-xs text-muted-foreground">limit: {limit.toFixed(1)}{unit}</p>
      </div>
    </div>
  );
}

// Capital allocation donut
export function CapitalDonut({ equities, options, crypto }: {
  equities: number; options: number; crypto: number;
}) {
  const total = equities + options + crypto;
  const cash = Math.max(100 - total, 0);
  const segments = [
    { label: 'Equities', value: equities, color: '#2196f3' },
    { label: 'Options', value: options, color: '#ffb300' },
    { label: 'Crypto', value: crypto, color: '#ab47bc' },
    { label: 'Cash', value: cash, color: '#2a2d3e' },
  ].filter(s => s.value > 0);

  // Simple SVG donut
  const r = 30, cx = 50, cy = 50;
  let cumulative = 0;
  const circumference = 2 * Math.PI * r;

  return (
    <div className="flex items-center gap-4">
      <svg viewBox="0 0 100 100" className="w-20 h-20">
        {segments.map((seg, i) => {
          const pct = seg.value / 100;
          const offset = circumference - pct * circumference;
          const rotation = (cumulative / 100) * 360 - 90;
          cumulative += seg.value;
          return (
            <circle
              key={i}
              cx={cx} cy={cy} r={r}
              fill="none"
              stroke={seg.color}
              strokeWidth="16"
              strokeDasharray={`${pct * circumference} ${circumference}`}
              transform={`rotate(${rotation} ${cx} ${cy})`}
              style={{ transition: 'stroke-dasharray 0.3s ease' }}
            />
          );
        })}
      </svg>
      <div className="space-y-1">
        {segments.filter(s => s.label !== 'Cash').map(seg => (
          <div key={seg.label} className="flex items-center gap-2 text-xs">
            <span className="w-2 h-2 rounded-full flex-shrink-0" style={{ background: seg.color }} />
            <span className="text-muted-foreground">{seg.label}</span>
            <span className="font-medium">{seg.value.toFixed(1)}%</span>
          </div>
        ))}
        <div className="flex items-center gap-2 text-xs">
          <span className="w-2 h-2 rounded-full bg-[#2a2d3e] flex-shrink-0" />
          <span className="text-muted-foreground">Cash</span>
          <span className="font-medium">{cash.toFixed(1)}%</span>
        </div>
      </div>
    </div>
  );
}
