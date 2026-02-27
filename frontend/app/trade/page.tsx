'use client';
import { useState } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { api } from '@/lib/api';
import { usePortfolioStore } from '@/lib/store';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';

function EquityOrderForm() {
  const { summary } = usePortfolioStore();
  const equity = summary?.equity ?? 0;

  const [form, setForm] = useState({
    ticker: '', side: 'buy', order_type: 'market',
    quantity: '', limit_price: '', stop_price: '', target_price: '',
  });
  const [loading, setLoading] = useState(false);
  const [preview, setPreview] = useState(false);

  const qty = parseFloat(form.quantity) || 0;
  const entry = parseFloat(form.limit_price) || 0;
  const stop = parseFloat(form.stop_price) || 0;
  const riskAmt = qty > 0 && entry > 0 && stop > 0 ? qty * (entry - stop) : 0;
  const riskPct = equity > 0 && riskAmt > 0 ? (riskAmt / equity * 100) : 0;
  const posValue = qty > 0 && entry > 0 ? qty * entry : 0;
  const posValuePct = equity > 0 && posValue > 0 ? (posValue / equity * 100) : 0;

  async function submit() {
    if (!form.ticker || !form.quantity) {
      toast.error('Ticker and quantity are required');
      return;
    }
    setLoading(true);
    try {
      const order = await api.placeOrder({
        ticker: form.ticker.toUpperCase(),
        side: form.side,
        quantity: parseFloat(form.quantity),
        order_type: form.order_type,
        limit_price: form.limit_price ? parseFloat(form.limit_price) : undefined,
        stop_price: form.stop_price ? parseFloat(form.stop_price) : undefined,
        target_price: form.target_price ? parseFloat(form.target_price) : undefined,
      });
      toast.success(`Order submitted: ${order.ticker} ${order.side} ${order.quantity}`);
      setForm({ ticker: '', side: 'buy', order_type: 'market', quantity: '', limit_price: '', stop_price: '', target_price: '' });
      setPreview(false);
    } catch (e: any) {
      toast.error(`Order failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  function set(key: string, val: string) {
    setForm(f => ({ ...f, [key]: val }));
    setPreview(false);
  }

  return (
    <div className="max-w-lg space-y-4">
      <div className="grid grid-cols-2 gap-3">
        {/* Ticker */}
        <div className="col-span-2">
          <Label className="text-xs">Ticker</Label>
          <Input
            placeholder="e.g. AAPL"
            value={form.ticker}
            onChange={e => set('ticker', e.target.value.toUpperCase())}
            className="bg-background border-border mt-1"
          />
        </div>

        {/* Side */}
        <div>
          <Label className="text-xs">Side</Label>
          <div className="flex gap-2 mt-1">
            <button
              className={cn('flex-1 py-2 rounded-md border text-sm font-medium transition-colors',
                form.side === 'buy'
                  ? 'bg-[var(--profit)]/15 border-[var(--profit)]/50 text-[var(--profit)]'
                  : 'border-border text-muted-foreground hover:bg-accent'
              )}
              onClick={() => set('side', 'buy')}
            >BUY</button>
            <button
              className={cn('flex-1 py-2 rounded-md border text-sm font-medium transition-colors',
                form.side === 'sell'
                  ? 'bg-[var(--loss)]/15 border-[var(--loss)]/50 text-[var(--loss)]'
                  : 'border-border text-muted-foreground hover:bg-accent'
              )}
              onClick={() => set('side', 'sell')}
            >SELL</button>
          </div>
        </div>

        {/* Order type */}
        <div>
          <Label className="text-xs">Order Type</Label>
          <Select value={form.order_type} onValueChange={v => set('order_type', v)}>
            <SelectTrigger className="bg-background border-border mt-1">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="market">Market</SelectItem>
              <SelectItem value="limit">Limit</SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Quantity */}
        <div>
          <Label className="text-xs">Quantity (shares)</Label>
          <Input type="number" placeholder="100" value={form.quantity}
            onChange={e => set('quantity', e.target.value)}
            className="bg-background border-border mt-1" />
        </div>

        {/* Limit price */}
        <div>
          <Label className="text-xs">{form.order_type === 'limit' ? 'Limit Price' : 'Est. Entry Price'}</Label>
          <Input type="number" placeholder="0.00" value={form.limit_price}
            onChange={e => set('limit_price', e.target.value)}
            className="bg-background border-border mt-1" />
        </div>

        {/* Stop loss */}
        <div>
          <Label className="text-xs">Stop Loss</Label>
          <Input type="number" placeholder="0.00" value={form.stop_price}
            onChange={e => set('stop_price', e.target.value)}
            className="bg-background border-border mt-1" />
        </div>

        {/* Take profit */}
        <div>
          <Label className="text-xs">Take Profit</Label>
          <Input type="number" placeholder="0.00" value={form.target_price}
            onChange={e => set('target_price', e.target.value)}
            className="bg-background border-border mt-1" />
        </div>
      </div>

      {/* Risk summary */}
      {(riskAmt > 0 || posValue > 0) && (
        <div className="bg-[#1e2030] rounded-md p-3 text-xs space-y-1">
          {posValue > 0 && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Position Value</span>
              <span>${posValue.toLocaleString('en-US', { maximumFractionDigits: 0 })} ({posValuePct.toFixed(1)}% of equity)</span>
            </div>
          )}
          {riskAmt > 0 && (
            <div className="flex justify-between">
              <span className="text-muted-foreground">Risk on Trade</span>
              <span className={riskPct > 2 ? 'text-[var(--loss)]' : 'text-foreground'}>
                ${riskAmt.toLocaleString('en-US', { maximumFractionDigits: 0 })} ({riskPct.toFixed(2)}% of equity)
              </span>
            </div>
          )}
        </div>
      )}

      <div className="flex gap-2">
        {!preview ? (
          <Button className="flex-1" onClick={() => setPreview(true)} disabled={!form.ticker || !form.quantity}>
            Preview Order
          </Button>
        ) : (
          <>
            <Button className="flex-1 bg-[var(--profit)] hover:bg-[var(--profit)]/80 text-black" onClick={submit} disabled={loading}>
              {loading ? 'Submitting...' : `Confirm ${form.side.toUpperCase()} ${form.quantity} ${form.ticker}`}
            </Button>
            <Button variant="outline" onClick={() => setPreview(false)}>Cancel</Button>
          </>
        )}
      </div>
    </div>
  );
}

export default function TradePage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Manual Trade</h1>
        <p className="text-sm text-muted-foreground">Place orders manually — risk limits still enforced</p>
      </div>

      <Tabs defaultValue="equities">
        <TabsList className="bg-card border border-border">
          <TabsTrigger value="equities">Equities</TabsTrigger>
          <TabsTrigger value="options" disabled>Options (Phase 3)</TabsTrigger>
          <TabsTrigger value="crypto" disabled>Crypto (Phase 2)</TabsTrigger>
        </TabsList>
        <TabsContent value="equities" className="mt-4">
          <div className="bg-card border border-border rounded-lg p-5">
            <EquityOrderForm />
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
