'use client';
import type { EquityCurvePoint } from '@/types';
import { cn } from '@/lib/utils';

interface MonthlyHeatmapProps {
  data: EquityCurvePoint[];
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export function MonthlyHeatmap({ data }: MonthlyHeatmapProps) {
  if (!data || data.length === 0) {
    return <div className="text-sm text-muted-foreground">No data</div>;
  }

  // Compute monthly returns from equity curve
  const monthly: Record<string, number> = {};
  const byMonth: Record<string, number[]> = {};

  data.forEach(point => {
    const d = new Date(point.date);
    const key = `${d.getFullYear()}-${String(d.getMonth()).padStart(2, '0')}`;
    if (!byMonth[key]) byMonth[key] = [];
    byMonth[key].push(point.equity);
  });

  Object.entries(byMonth).forEach(([key, equities]) => {
    const start = equities[0];
    const end = equities[equities.length - 1];
    monthly[key] = start > 0 ? ((end - start) / start) * 100 : 0;
  });

  const years = [...new Set(Object.keys(monthly).map(k => k.split('-')[0]))].sort();

  function cellColor(ret: number | undefined) {
    if (ret === undefined) return 'bg-[#1e2030]';
    if (ret > 5) return 'bg-[#00e676]/40';
    if (ret > 2) return 'bg-[#00e676]/20';
    if (ret > 0) return 'bg-[#00e676]/10';
    if (ret > -2) return 'bg-[#ff5252]/10';
    if (ret > -5) return 'bg-[#ff5252]/20';
    return 'bg-[#ff5252]/40';
  }

  return (
    <div className="overflow-x-auto">
      <table className="text-xs w-full">
        <thead>
          <tr>
            <th className="text-left text-muted-foreground py-1 pr-2 w-12">Year</th>
            {MONTHS.map(m => (
              <th key={m} className="text-center text-muted-foreground py-1 px-1 min-w-[36px]">{m}</th>
            ))}
            <th className="text-center text-muted-foreground py-1 px-1">Annual</th>
          </tr>
        </thead>
        <tbody>
          {years.map(year => {
            let annualRet = 1;
            return (
              <tr key={year}>
                <td className="py-1 pr-2 text-muted-foreground font-medium">{year}</td>
                {Array.from({ length: 12 }, (_, i) => {
                  const key = `${year}-${String(i).padStart(2, '0')}`;
                  const ret = monthly[key];
                  if (ret !== undefined) annualRet *= (1 + ret / 100);
                  return (
                    <td key={i} className="py-0.5 px-0.5">
                      {ret !== undefined ? (
                        <div className={cn(
                          'rounded text-center py-1 px-0.5 font-medium',
                          cellColor(ret),
                          ret >= 0 ? 'text-[var(--profit)]' : 'text-[var(--loss)]',
                        )}>
                          {ret > 0 ? '+' : ''}{ret.toFixed(1)}
                        </div>
                      ) : (
                        <div className="rounded bg-[#1e2030] py-1 px-0.5 text-center text-muted-foreground/30">—</div>
                      )}
                    </td>
                  );
                })}
                <td className="py-0.5 px-0.5">
                  <div className={cn(
                    'rounded text-center py-1 px-0.5 font-bold',
                    cellColor((annualRet - 1) * 100),
                    annualRet >= 1 ? 'text-[var(--profit)]' : 'text-[var(--loss)]',
                  )}>
                    {annualRet >= 1 ? '+' : ''}{((annualRet - 1) * 100).toFixed(1)}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
