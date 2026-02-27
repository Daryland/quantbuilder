'use client';
import { useState } from 'react';
import { ChevronUp, ChevronDown, X } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils';
import type { Position } from '@/types';

interface PositionsTableProps {
  positions: Position[];
  onClose?: (id: string) => void;
}

type SortKey = 'ticker' | 'unrealized_pnl' | 'quantity' | 'avg_entry';

export function PositionsTable({ positions, onClose }: PositionsTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>('unrealized_pnl');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    } else {
      setSortKey(key);
      setSortDir('desc');
    }
  };

  const sorted = [...positions].sort((a, b) => {
    const va = (a[sortKey] ?? 0) as number | string;
    const vb = (b[sortKey] ?? 0) as number | string;
    const cmp = typeof va === 'string' && typeof vb === 'string'
      ? va.localeCompare(vb)
      : (va as number) - (vb as number);
    return sortDir === 'asc' ? cmp : -cmp;
  });

  function SortIcon({ k }: { k: SortKey }) {
    if (sortKey !== k) return <ChevronUp className="h-3 w-3 opacity-30" />;
    return sortDir === 'asc'
      ? <ChevronUp className="h-3 w-3 text-primary" />
      : <ChevronDown className="h-3 w-3 text-primary" />;
  }

  if (positions.length === 0) {
    return (
      <div className="flex items-center justify-center h-32 text-muted-foreground text-sm">
        No open positions
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-border text-left">
            {[
              { key: 'ticker' as SortKey, label: 'Ticker' },
              { key: null, label: 'Strategy' },
              { key: null, label: 'Side' },
              { key: 'quantity' as SortKey, label: 'Qty' },
              { key: 'avg_entry' as SortKey, label: 'Entry' },
              { key: null, label: 'Current' },
              { key: 'unrealized_pnl' as SortKey, label: 'P&L' },
              { key: null, label: 'Stop' },
              { key: null, label: '' },
            ].map(({ key, label }) => (
              <th
                key={label}
                className={cn(
                  'py-2 px-3 text-xs font-medium text-muted-foreground whitespace-nowrap',
                  key ? 'cursor-pointer hover:text-foreground select-none' : '',
                )}
                onClick={key ? () => toggleSort(key) : undefined}
              >
                <div className="flex items-center gap-1">
                  {label}
                  {key && <SortIcon k={key} />}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.map((pos) => {
            const pnl = pos.unrealized_pnl ?? 0;
            const isPos = pnl >= 0;
            const pnlPct = pos.avg_entry > 0 && pos.quantity > 0
              ? ((pnl / (pos.avg_entry * pos.quantity)) * 100).toFixed(2)
              : '0.00';

            return (
              <tr
                key={pos.id}
                className="border-b border-border/50 hover:bg-accent/30 transition-colors"
              >
                <td className="py-2.5 px-3 font-semibold text-foreground">{pos.ticker}</td>
                <td className="py-2.5 px-3 text-muted-foreground text-xs">{pos.strategy_id || '—'}</td>
                <td className="py-2.5 px-3">
                  <Badge
                    variant="outline"
                    className={cn(
                      'text-xs',
                      pos.side === 'long'
                        ? 'border-[var(--profit)]/50 text-[var(--profit)]'
                        : 'border-[var(--loss)]/50 text-[var(--loss)]',
                    )}
                  >
                    {pos.side.toUpperCase()}
                  </Badge>
                </td>
                <td className="py-2.5 px-3">{pos.quantity.toLocaleString()}</td>
                <td className="py-2.5 px-3">${pos.avg_entry.toFixed(2)}</td>
                <td className="py-2.5 px-3">{pos.current_price ? `$${pos.current_price.toFixed(2)}` : '—'}</td>
                <td className={cn('py-2.5 px-3 font-medium', isPos ? 'text-profit' : 'text-loss')}>
                  {isPos ? '+' : ''}${pnl.toFixed(2)}
                  <span className="text-xs ml-1 opacity-70">({isPos ? '+' : ''}{pnlPct}%)</span>
                </td>
                <td className="py-2.5 px-3 text-muted-foreground text-xs">
                  {pos.stop_price ? `$${pos.stop_price.toFixed(2)}` : '—'}
                </td>
                <td className="py-2.5 px-3">
                  {onClose && (
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6 text-muted-foreground hover:text-destructive"
                      onClick={() => onClose(pos.id)}
                    >
                      <X className="h-3 w-3" />
                    </Button>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
