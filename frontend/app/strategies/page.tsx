'use client';
import { useState, useEffect } from 'react';
import { useStrategyStore } from '@/lib/store';
import { StrategyCard } from '@/components/strategies/StrategyCard';
import { ParameterSlider } from '@/components/strategies/ParameterSlider';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Switch } from '@/components/ui/switch';
import { api } from '@/lib/api';
import { Copy, Play } from 'lucide-react';
import { toast } from 'sonner';
import type { Strategy } from '@/types';

const PARAM_DEFS: Record<string, {
  label: string; description: string; min: number; max: number; step: number; unit: string;
}> = {
  risk_per_trade: { label: 'Risk Per Trade', description: '% of equity risked per trade', min: 0.001, max: 0.02, step: 0.001, unit: '' },
  max_positions: { label: 'Max Positions', description: 'Max concurrent positions for this strategy', min: 1, max: 20, step: 1, unit: '' },
  stop_pct: { label: 'Hard Stop %', description: 'Hard stop loss from entry', min: 0.02, max: 0.15, step: 0.005, unit: '' },
  holding_period_max: { label: 'Max Holding Days', description: 'Time stop: close after N days', min: 5, max: 60, step: 1, unit: 'd' },
  trailing_stop_pct: { label: 'Trailing Stop %', description: 'Trail % below peak after activation', min: 0.05, max: 0.40, step: 0.01, unit: '' },
  trailing_stop_activate_pct: { label: 'Trail Activate at', description: 'Activate trailing stop after % gain', min: 0.05, max: 0.30, step: 0.01, unit: '' },
  target_pct: { label: 'Take Profit %', description: 'Fixed profit target from entry', min: 0.05, max: 0.50, step: 0.01, unit: '' },
  volume_mult_min: { label: 'Volume Min Mult', description: 'Min volume vs 20-day avg on entry', min: 1.0, max: 4.0, step: 0.1, unit: 'x' },
};

export default function StrategiesPage() {
  const { strategies, selectedStrategyId, setSelectedStrategy, setStrategies, updateStrategy } = useStrategyStore();
  const [localParams, setLocalParams] = useState<Record<string, number>>({});
  const [paramsDirty, setParamsDirty] = useState(false);

  useEffect(() => {
    api.getStrategies().then(setStrategies);
  }, []);

  const selected = strategies.find(s => s.id === selectedStrategyId) || strategies[0];

  useEffect(() => {
    if (selected?.parameters) {
      setLocalParams(selected.parameters as Record<string, number>);
      setParamsDirty(false);
    }
  }, [selectedStrategyId, selected?.id]);

  async function saveParams() {
    if (!selected) return;
    try {
      await api.updateStrategyParams(selected.id, localParams);
      updateStrategy(selected.id, { parameters: localParams });
      setParamsDirty(false);
      toast.success('Parameters saved');
    } catch (e: any) {
      toast.error(`Save failed: ${e.message}`);
    }
  }

  async function clone() {
    if (!selected) return;
    try {
      const cloned = await api.cloneStrategy(selected.id);
      const updated = await api.getStrategies();
      setStrategies(updated);
      setSelectedStrategy(cloned.id);
      toast.success(`Cloned as ${cloned.name}`);
    } catch (e: any) {
      toast.error(`Clone failed: ${e.message}`);
    }
  }

  async function toggleLive() {
    if (!selected) return;
    try {
      await api.toggleLive(selected.id);
      updateStrategy(selected.id, { is_live: !selected.is_live });
      toast.success(`Strategy ${selected.is_live ? 'deactivated' : 'activated'}`);
    } catch (e: any) {
      toast.error(e.message);
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold">Strategies</h1>
        <p className="text-sm text-muted-foreground">Configure and monitor trading strategies</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Strategy list */}
        <div className="space-y-2">
          {strategies.map(s => (
            <StrategyCard
              key={s.id}
              strategy={s}
              selected={s.id === (selectedStrategyId || strategies[0]?.id)}
              onSelect={() => setSelectedStrategy(s.id)}
              onUpdate={() => api.getStrategies().then(setStrategies)}
            />
          ))}
          {strategies.length === 0 && (
            <div className="text-sm text-muted-foreground text-center py-8 bg-card border border-border rounded-md">
              No strategies configured
            </div>
          )}
        </div>

        {/* Detail panel */}
        {selected ? (
          <div className="lg:col-span-2 space-y-4">
            {/* Header */}
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 className="font-bold text-lg">{selected.name}</h2>
                  {selected.description && (
                    <p className="text-sm text-muted-foreground mt-1">{selected.description}</p>
                  )}
                  <div className="flex gap-2 mt-2 flex-wrap">
                    <Badge variant="outline" className="text-xs">{selected.asset_class}</Badge>
                    <Badge variant="outline" className="text-xs">{selected.style}</Badge>
                    {selected.is_live && <Badge variant="outline" className="text-xs border-primary/50 text-primary">LIVE</Badge>}
                    {selected.parent_id && <Badge variant="outline" className="text-xs text-muted-foreground">Clone</Badge>}
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button variant="outline" size="sm" onClick={clone}>
                    <Copy className="h-4 w-4 mr-1" /> Clone
                  </Button>
                  <Button
                    variant={selected.is_live ? 'destructive' : 'default'}
                    size="sm"
                    onClick={toggleLive}
                  >
                    {selected.is_live ? 'Deactivate' : 'Activate'}
                  </Button>
                </div>
              </div>
            </div>

            {/* Parameters */}
            <div className="bg-card border border-border rounded-lg p-4">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold">Parameters</h3>
                {paramsDirty && (
                  <Button size="sm" onClick={saveParams}>Save Changes</Button>
                )}
              </div>
              <div className="space-y-5">
                {Object.entries(PARAM_DEFS).map(([key, def]) => {
                  const val = localParams[key] as number;
                  if (val === undefined) return null;
                  return (
                    <ParameterSlider
                      key={key}
                      label={def.label}
                      description={`${def.description} (${def.min}–${def.max})`}
                      value={val}
                      min={def.min}
                      max={def.max}
                      step={def.step}
                      unit={def.unit}
                      onChange={(v) => {
                        setLocalParams(p => ({ ...p, [key]: v }));
                        setParamsDirty(true);
                      }}
                      formatDisplay={(v) => key === 'risk_per_trade' ? `${(v * 100).toFixed(2)}%` : `${v}${def.unit}`}
                    />
                  );
                })}
              </div>
            </div>

            {/* Regime gates */}
            {selected.regime_gates && Object.keys(selected.regime_gates).length > 0 && (
              <div className="bg-card border border-border rounded-lg p-4">
                <h3 className="font-semibold mb-3">Regime Gates</h3>
                <div className="grid grid-cols-2 gap-3 text-xs">
                  {Object.entries(selected.regime_gates).map(([k, v]) => (
                    <div key={k}>
                      <p className="text-muted-foreground capitalize">{k.replace(/_/g, ' ')}</p>
                      <p className="font-medium">{Array.isArray(v) ? (v as string[]).join(', ') : String(v)}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="lg:col-span-2 flex items-center justify-center h-48 bg-card border border-border rounded-lg text-muted-foreground text-sm">
            Select a strategy to view details
          </div>
        )}
      </div>
    </div>
  );
}
