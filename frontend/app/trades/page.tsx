'use client';
import { useState, useEffect } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { SignalRow } from '@/components/trades/SignalRow';
import { Badge } from '@/components/ui/badge';
import { api } from '@/lib/api';
import { useSignalStore } from '@/lib/store';
import type { Order } from '@/types';
import { cn } from '@/lib/utils';

export default function TradesPage() {
  const { pendingSignals, setPendingSignals } = useSignalStore();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(false);

  async function loadSignals() {
    const s = await api.getPendingSignals();
    setPendingSignals(s);
  }

  async function loadOrders() {
    setLoading(true);
    try {
      const o = await api.getOrders({ limit: 100 });
      setOrders(o);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSignals();
    loadOrders();
  }, []);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Trades</h1>
        <p className="text-sm text-muted-foreground">Signal recommendations and execution log</p>
      </div>

      <Tabs defaultValue="signals">
        <TabsList className="bg-card border border-border">
          <TabsTrigger value="signals" className="text-sm">
            Pending Signals
            {pendingSignals.length > 0 && (
              <Badge className="ml-2 text-xs px-1.5 py-0 bg-primary text-white">{pendingSignals.length}</Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="log" className="text-sm">Execution Log</TabsTrigger>
        </TabsList>

        <TabsContent value="signals" className="mt-4">
          {pendingSignals.length === 0 ? (
            <div className="text-center text-muted-foreground text-sm py-12 bg-card border border-border rounded-lg">
              No pending signals. Run a signal scan from the regime panel or wait for the scheduler.
            </div>
          ) : (
            <div className="space-y-2">
              {pendingSignals.map(signal => (
                <SignalRow key={signal.id} signal={signal} onUpdate={loadSignals} />
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="log" className="mt-4">
          <div className="bg-card border border-border rounded-lg overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left">
                    {['Time', 'Ticker', 'Side', 'Qty', 'Type', 'Fill Price', 'Commission', 'Status', 'Strategy'].map(h => (
                      <th key={h} className="py-2 px-3 text-xs font-medium text-muted-foreground whitespace-nowrap">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr><td colSpan={9} className="py-8 text-center text-muted-foreground">Loading...</td></tr>
                  ) : orders.length === 0 ? (
                    <tr><td colSpan={9} className="py-8 text-center text-muted-foreground">No orders yet</td></tr>
                  ) : orders.map(order => (
                    <tr key={order.id} className="border-b border-border/50 hover:bg-accent/20">
                      <td className="py-2 px-3 text-xs text-muted-foreground">
                        {order.created_at ? new Date(order.created_at).toLocaleString() : '—'}
                      </td>
                      <td className="py-2 px-3 font-medium">{order.ticker}</td>
                      <td className="py-2 px-3">
                        <Badge variant="outline" className={cn(
                          'text-xs px-1.5 py-0',
                          order.side === 'buy'
                            ? 'border-[var(--profit)]/50 text-[var(--profit)]'
                            : 'border-[var(--loss)]/50 text-[var(--loss)]',
                        )}>
                          {order.side.toUpperCase()}
                        </Badge>
                      </td>
                      <td className="py-2 px-3">{order.quantity}</td>
                      <td className="py-2 px-3 text-muted-foreground text-xs">{order.order_type}</td>
                      <td className="py-2 px-3">{order.filled_price ? `$${order.filled_price.toFixed(2)}` : '—'}</td>
                      <td className="py-2 px-3 text-muted-foreground">{order.commission ? `$${order.commission.toFixed(2)}` : '—'}</td>
                      <td className="py-2 px-3">
                        <Badge variant="outline" className={cn(
                          'text-xs px-1.5 py-0',
                          order.status === 'filled' ? 'border-[var(--profit)]/50 text-[var(--profit)]' :
                          order.status === 'rejected' || order.status === 'cancelled' ? 'border-[var(--loss)]/50 text-[var(--loss)]' :
                          'border-[var(--warning-color)]/50 text-[var(--warning-color)]',
                        )}>
                          {order.status}
                        </Badge>
                      </td>
                      <td className="py-2 px-3 text-xs text-muted-foreground">{order.strategy_id || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
