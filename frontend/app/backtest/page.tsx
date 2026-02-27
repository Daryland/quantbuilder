'use client';
import { useState, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { EquityCurve } from '@/components/charts/EquityCurve';
import { MonthlyHeatmap } from '@/components/charts/MonthlyHeatmap';
import { api } from '@/lib/api';
import { useStrategyStore } from '@/lib/store';
import { toast } from 'sonner';
import type { BacktestRun } from '@/types';
import { cn } from '@/lib/utils';

function StatCard({ label, value, positive }: { label: string; value: string | number; positive?: boolean }) {
  return (
    <div className="bg-[#1e2030] rounded-md p-3 text-xs">
      <p className="text-muted-foreground mb-1">{label}</p>
      <p className={cn(
        'text-base font-bold',
        positive === true ? 'text-[var(--profit)]' :
        positive === false ? 'text-[var(--loss)]' : 'text-foreground',
      )}>{value}</p>
    </div>
  );
}

export default function BacktestPage() {
  const { strategies } = useStrategyStore();
  const [config, setConfig] = useState({
    strategy_id: 'equity_trend_v1',
    start_date: '2022-01-01',
    end_date: '2024-12-31',
    initial_capital: 100000,
    commission_per_share: 0.005,
    slippage_bps: 5,
    parameters: {},
  });
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<BacktestRun | null>(null);
  const [polling, setPolling] = useState(false);
  const [loading, setLoading] = useState(false);
  const [pastRuns, setPastRuns] = useState<BacktestRun[]>([]);

  useEffect(() => {
    api.getBacktestRuns().then(setPastRuns).catch(() => {});
  }, []);

  // Poll for results
  useEffect(() => {
    if (!runId || !polling) return;
    const id = setInterval(async () => {
      const r = await api.getBacktestRun(runId);
      setRun(r);
      if (r.status === 'done' || r.status === 'failed') {
        setPolling(false);
        clearInterval(id);
        api.getBacktestRuns().then(setPastRuns);
        if (r.status === 'failed') toast.error(`Backtest failed: ${r.error_message}`);
        else toast.success('Backtest complete!');
      }
    }, 2000);
    return () => clearInterval(id);
  }, [runId, polling]);

  async function startBacktest() {
    setLoading(true);
    try {
      const r = await api.runBacktest(config as any);
      setRunId(r.id);
      setRun(r);
      setPolling(true);
      toast.info('Backtest started...');
    } catch (e: any) {
      toast.error(`Failed: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }

  async function promoteToLive() {
    if (!run) return;
    const newId = `${run.strategy_id}_bt_${Date.now()}`;
    try {
      await api.promoteBacktest(run.id, newId, `${run.strategy_id} (Backtest ${new Date().toLocaleDateString()})`);
      toast.success('Strategy promoted to live!');
    } catch (e: any) {
      toast.error(e.message);
    }
  }

  const results = run?.results;
  const equityCurve = run?.equity_curve || [];
  const meetsThreshold = results && results.cagr > 10 && results.max_drawdown_pct > -20;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Backtest & Sandbox</h1>
        <p className="text-sm text-muted-foreground">Test strategy configurations on historical data</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Config form */}
        <div className="bg-card border border-border rounded-lg p-4 space-y-4 h-fit">
          <h2 className="font-semibold text-sm">Configuration</h2>

          <div>
            <Label className="text-xs">Strategy</Label>
            <Select value={config.strategy_id} onValueChange={v => setConfig(c => ({ ...c, strategy_id: v }))}>
              <SelectTrigger className="bg-background border-border mt-1">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {strategies.map(s => (
                  <SelectItem key={s.id} value={s.id}>{s.name}</SelectItem>
                ))}
                <SelectItem value="equity_trend_v1">Equity Trend v1 (default)</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <Label className="text-xs">Start Date</Label>
              <Input type="date" value={config.start_date}
                onChange={e => setConfig(c => ({ ...c, start_date: e.target.value }))}
                className="bg-background border-border mt-1 text-xs" />
            </div>
            <div>
              <Label className="text-xs">End Date</Label>
              <Input type="date" value={config.end_date}
                onChange={e => setConfig(c => ({ ...c, end_date: e.target.value }))}
                className="bg-background border-border mt-1 text-xs" />
            </div>
          </div>

          <div>
            <Label className="text-xs">Initial Capital ($)</Label>
            <Input type="number" value={config.initial_capital}
              onChange={e => setConfig(c => ({ ...c, initial_capital: parseFloat(e.target.value) }))}
              className="bg-background border-border mt-1" />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <Label className="text-xs">Commission/Share</Label>
              <Input type="number" step="0.001" value={config.commission_per_share}
                onChange={e => setConfig(c => ({ ...c, commission_per_share: parseFloat(e.target.value) }))}
                className="bg-background border-border mt-1 text-xs" />
            </div>
            <div>
              <Label className="text-xs">Slippage (bps)</Label>
              <Input type="number" value={config.slippage_bps}
                onChange={e => setConfig(c => ({ ...c, slippage_bps: parseFloat(e.target.value) }))}
                className="bg-background border-border mt-1 text-xs" />
            </div>
          </div>

          <Button
            className="w-full"
            onClick={startBacktest}
            disabled={loading || polling}
          >
            {polling ? 'Running...' : loading ? 'Starting...' : 'Run Backtest'}
          </Button>

          {run?.status === 'done' && (
            <Button
              className="w-full"
              variant={meetsThreshold ? 'default' : 'outline'}
              onClick={promoteToLive}
              disabled={!meetsThreshold}
            >
              {meetsThreshold ? 'Promote to Live' : 'Thresholds not met'}
            </Button>
          )}

          {/* Past runs */}
          {pastRuns.length > 0 && (
            <div>
              <p className="text-xs text-muted-foreground mb-2">Recent Runs</p>
              <div className="space-y-1">
                {pastRuns.slice(0, 5).map(r => (
                  <button
                    key={r.id}
                    className="w-full text-left text-xs p-2 rounded border border-border hover:bg-accent/30 flex justify-between items-center"
                    onClick={() => setRun(r)}
                  >
                    <span className="text-muted-foreground">{r.strategy_id}</span>
                    <Badge variant="outline" className={cn(
                      'text-xs px-1 py-0',
                      r.status === 'done' ? 'text-[var(--profit)]' : r.status === 'failed' ? 'text-[var(--loss)]' : 'text-[var(--warning-color)]',
                    )}>
                      {r.status}
                    </Badge>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Results panel */}
        <div className="lg:col-span-2 space-y-4">
          {!run && (
            <div className="flex items-center justify-center h-64 bg-card border border-border rounded-lg text-muted-foreground text-sm">
              Configure and run a backtest to see results
            </div>
          )}

          {run && (
            <>
              {/* Status */}
              {run.status !== 'done' && (
                <div className="bg-card border border-border rounded-lg p-4 text-center">
                  <p className="text-sm text-muted-foreground">
                    {run.status === 'running' ? 'Backtest running...' :
                     run.status === 'queued' ? 'Queued...' :
                     `Status: ${run.status}`}
                  </p>
                  {run.status === 'failed' && <p className="text-xs text-destructive mt-1">{run.error_message}</p>}
                </div>
              )}

              {run.status === 'done' && results && (
                <>
                  {/* Equity curve */}
                  <div className="bg-card border border-border rounded-lg p-4">
                    <h3 className="font-semibold text-sm mb-3">Equity Curve</h3>
                    <EquityCurve data={equityCurve} initialCapital={config.initial_capital} height={220} />
                  </div>

                  {/* Stats grid */}
                  <div className="grid grid-cols-3 sm:grid-cols-5 gap-2">
                    <StatCard label="CAGR" value={`${results.cagr.toFixed(1)}%`} positive={results.cagr > 0} />
                    <StatCard label="Max DD" value={`${results.max_drawdown_pct.toFixed(1)}%`} positive={false} />
                    <StatCard label="Sharpe" value={results.sharpe.toFixed(2)} positive={results.sharpe > 1} />
                    <StatCard label="Sortino" value={results.sortino.toFixed(2)} positive={results.sortino > 1} />
                    <StatCard label="Win Rate" value={`${results.win_rate_pct.toFixed(1)}%`} positive={results.win_rate_pct > 50} />
                    <StatCard label="Avg R" value={results.avg_r_multiple.toFixed(2)} positive={results.avg_r_multiple > 0} />
                    <StatCard label="Profit Factor" value={results.profit_factor.toFixed(2)} positive={results.profit_factor > 1} />
                    <StatCard label="Total Trades" value={results.total_trades} />
                    <StatCard label="Avg Hold Days" value={results.avg_holding_days.toFixed(1)} />
                    <StatCard label="Total Return" value={`${results.total_return_pct.toFixed(1)}%`} positive={results.total_return_pct > 0} />
                  </div>

                  {/* Monthly heatmap */}
                  <div className="bg-card border border-border rounded-lg p-4">
                    <h3 className="font-semibold text-sm mb-3">Monthly Returns</h3>
                    <MonthlyHeatmap data={equityCurve} />
                  </div>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
