'use client';
import { usePortfolioStore, useRegimeStore, useSignalStore } from '@/lib/store';
import { RegimeTileFromData } from '@/components/dashboard/RegimeTile';
import { PositionsTable } from '@/components/dashboard/PositionsTable';
import { RiskGauge, CapitalDonut } from '@/components/dashboard/RiskGauge';
import { Badge } from '@/components/ui/badge';
import Link from 'next/link';
import { ArrowRight } from 'lucide-react';

export default function DashboardPage() {
  const { positions, riskUtilization, summary } = usePortfolioStore();
  const { regime } = useRegimeStore();
  const { pendingSignals } = useSignalStore();

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-foreground">Dashboard</h1>
        <p className="text-sm text-muted-foreground">Portfolio overview and market regime</p>
      </div>

      {/* Regime strip */}
      <RegimeTileFromData regime={regime} />

      {/* Main content: positions + risk */}
      <div className="grid grid-cols-1 lg:grid-cols-5 gap-5">
        {/* Positions table — 60% */}
        <div className="lg:col-span-3 bg-card border border-border rounded-lg p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold">Open Positions ({positions.length})</h2>
            <Link href="/trade" className="text-xs text-primary flex items-center gap-1 hover:underline">
              Manual trade <ArrowRight className="h-3 w-3" />
            </Link>
          </div>
          <PositionsTable positions={positions} />
        </div>

        {/* Risk panel — 40% */}
        <div className="lg:col-span-2 space-y-4">
          {/* Risk gauges */}
          <div className="bg-card border border-border rounded-lg p-4">
            <h2 className="text-sm font-semibold mb-4">Risk Utilization</h2>
            {riskUtilization ? (
              <>
                <div className="flex justify-around mb-4">
                  <RiskGauge
                    label="Daily P&L"
                    value={Math.abs(riskUtilization.daily_pl_pct)}
                    limit={riskUtilization.daily_pl_limit_pct}
                  />
                  <RiskGauge
                    label="Drawdown"
                    value={riskUtilization.drawdown_pct}
                    limit={riskUtilization.drawdown_limit_pct}
                  />
                </div>
                <CapitalDonut
                  equities={riskUtilization.equities_pct}
                  options={riskUtilization.options_pct}
                  crypto={riskUtilization.crypto_pct}
                />
                {riskUtilization.circuit_breaker_active && (
                  <div className="mt-3 p-2 bg-destructive/10 border border-destructive/30 rounded-md text-xs text-destructive">
                    {riskUtilization.circuit_breaker_message}
                  </div>
                )}
              </>
            ) : (
              <div className="h-32 animate-pulse bg-[#1e2030] rounded-md" />
            )}
          </div>

          {/* Pending signals count */}
          {pendingSignals.length > 0 && (
            <div className="bg-card border border-primary/30 rounded-lg p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-semibold">{pendingSignals.length} Pending Signal{pendingSignals.length > 1 ? 's' : ''}</p>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {pendingSignals.slice(0, 3).map(s => s.ticker).join(', ')}
                    {pendingSignals.length > 3 ? ` +${pendingSignals.length - 3} more` : ''}
                  </p>
                </div>
                <Link href="/trades">
                  <Badge variant="outline" className="text-xs border-primary/50 text-primary cursor-pointer hover:bg-primary/10">
                    Review <ArrowRight className="h-3 w-3 ml-1 inline" />
                  </Badge>
                </Link>
              </div>
            </div>
          )}

          {/* Account summary */}
          {summary && (
            <div className="bg-card border border-border rounded-lg p-4">
              <h2 className="text-sm font-semibold mb-3">Account</h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div>
                  <p className="text-muted-foreground">Equity</p>
                  <p className="font-semibold text-sm">${summary.equity.toLocaleString('en-US', { maximumFractionDigits: 0 })}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Cash</p>
                  <p className="font-semibold text-sm">${summary.cash.toLocaleString('en-US', { maximumFractionDigits: 0 })}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Buying Power</p>
                  <p className="font-medium">${summary.buying_power.toLocaleString('en-US', { maximumFractionDigits: 0 })}</p>
                </div>
                <div>
                  <p className="text-muted-foreground">Positions</p>
                  <p className="font-medium">{summary.open_positions_count} / {riskUtilization?.max_positions || 20}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
