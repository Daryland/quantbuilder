'use client';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts';
import type { EquityCurvePoint } from '@/types';

interface EquityCurveProps {
  data: EquityCurvePoint[];
  initialCapital?: number;
  height?: number;
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null;
  const { equity, drawdown } = payload[0]?.payload || {};
  return (
    <div className="bg-card border border-border rounded-md p-2 text-xs shadow-lg">
      <p className="text-muted-foreground">{label}</p>
      <p className="text-foreground font-medium">
        ${equity?.toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}
      </p>
      <p className="text-loss">{(drawdown * 100).toFixed(2)}% DD</p>
    </div>
  );
};

export function EquityCurve({ data, initialCapital, height = 220 }: EquityCurveProps) {
  if (!data || data.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-muted-foreground text-sm" style={{ height }}>
        No equity curve data
      </div>
    );
  }

  const formatted = data.map(d => ({
    ...d,
    drawdown_pct: d.drawdown * 100,
  }));

  const minEquity = Math.min(...data.map(d => d.equity)) * 0.98;
  const maxEquity = Math.max(...data.map(d => d.equity)) * 1.02;

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={formatted} margin={{ top: 4, right: 8, left: 8, bottom: 4 }}>
        <defs>
          <linearGradient id="equityGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#2196f3" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#2196f3" stopOpacity={0.02} />
          </linearGradient>
          <linearGradient id="ddGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#ff5252" stopOpacity={0.5} />
            <stop offset="95%" stopColor="#ff5252" stopOpacity={0.05} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3e" vertical={false} />
        <XAxis
          dataKey="date"
          tick={{ fill: '#64748b', fontSize: 10 }}
          tickLine={false}
          axisLine={false}
          tickFormatter={(v) => v.slice(0, 7)}
          interval="preserveStartEnd"
        />
        <YAxis
          domain={[minEquity, maxEquity]}
          tick={{ fill: '#64748b', fontSize: 10 }}
          tickLine={false}
          axisLine={false}
          tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
          width={45}
        />
        <Tooltip content={<CustomTooltip />} />
        {initialCapital && (
          <ReferenceLine y={initialCapital} stroke="#64748b" strokeDasharray="4 4" />
        )}
        <Area
          type="monotone"
          dataKey="equity"
          stroke="#2196f3"
          strokeWidth={1.5}
          fill="url(#equityGrad)"
          dot={false}
          activeDot={{ r: 3 }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
