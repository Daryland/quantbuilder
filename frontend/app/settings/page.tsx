'use client';
import { useState, useEffect } from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { api } from '@/lib/api';
import { useAppStore } from '@/lib/store';
import { toast } from 'sonner';
import { CheckCircle, XCircle, AlertTriangle } from 'lucide-react';
import type { RiskConfig } from '@/types';

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-card border border-border rounded-lg p-5 space-y-4">
      <h2 className="font-semibold">{title}</h2>
      <Separator className="bg-border" />
      {children}
    </div>
  );
}

function Field({ label, description, children }: { label: string; description?: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <div>
        <Label className="text-sm font-medium">{label}</Label>
        {description && <p className="text-xs text-muted-foreground mt-0.5">{description}</p>}
      </div>
      <div className="flex-shrink-0">{children}</div>
    </div>
  );
}

export default function SettingsPage() {
  const { setGlobalAutomation } = useAppStore();
  const [config, setConfig] = useState<RiskConfig | null>(null);
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [alpacaStatus, setAlpacaStatus] = useState<{ connected: boolean; equity?: number } | null>(null);
  const [testingAlpaca, setTestingAlpaca] = useState(false);
  const [alpacaKey, setAlpacaKey] = useState('');
  const [alpacaSecret, setAlpacaSecret] = useState('');

  useEffect(() => {
    api.getRiskConfig().then(setConfig).catch(() => {});
    api.getConnections().then((c: any) => {
      setAlpacaStatus({ connected: c.alpaca?.connected });
    }).catch(() => {});
  }, []);

  function set(key: keyof RiskConfig, value: unknown) {
    setConfig(c => c ? { ...c, [key]: value } : null);
    setDirty(true);
  }

  async function save() {
    if (!config) return;
    setSaving(true);
    try {
      await api.updateRiskConfig(config);
      setGlobalAutomation(config.global_automation_on);
      setDirty(false);
      toast.success('Settings saved');
    } catch (e: any) {
      toast.error(`Save failed: ${e.message}`);
    } finally {
      setSaving(false);
    }
  }

  async function testAlpaca() {
    setTestingAlpaca(true);
    try {
      const result = await api.testAlpacaConnection();
      setAlpacaStatus(result);
      if (result.connected) toast.success(`Connected! Equity: $${result.equity?.toLocaleString()}`);
      else toast.error('Connection failed');
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setTestingAlpaca(false);
    }
  }

  if (!config) {
    return <div className="text-muted-foreground text-sm">Loading settings...</div>;
  }

  return (
    <div className="space-y-5 max-w-2xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold">Settings</h1>
          <p className="text-sm text-muted-foreground">Risk controls, connections, and automation</p>
        </div>
        {dirty && (
          <Button onClick={save} disabled={saving}>
            {saving ? 'Saving...' : 'Save Changes'}
          </Button>
        )}
      </div>

      {/* Risk Controls */}
      <Section title="Risk Controls">
        <Field label="Max Daily Loss" description="Hard stop — no new trades if breached">
          <div className="flex items-center gap-2">
            <Input
              type="number" step="0.1" min="0.5" max="10"
              value={(config.max_daily_loss_pct * 100).toFixed(1)}
              onChange={e => set('max_daily_loss_pct', parseFloat(e.target.value) / 100)}
              className="w-20 bg-background border-border text-right text-sm"
            />
            <span className="text-sm text-muted-foreground">%</span>
          </div>
        </Field>

        <Field label="Max Drawdown" description="From high water mark — triggers circuit breaker">
          <div className="flex items-center gap-2">
            <Input
              type="number" step="1" min="5" max="30"
              value={(config.max_drawdown_pct * 100).toFixed(0)}
              onChange={e => set('max_drawdown_pct', parseFloat(e.target.value) / 100)}
              className="w-20 bg-background border-border text-right text-sm"
            />
            <span className="text-sm text-muted-foreground">%</span>
          </div>
        </Field>

        <Field label="Risk Per Trade (default)" description="% of equity risked per trade">
          <div className="flex items-center gap-2">
            <Input
              type="number" step="0.1" min="0.1" max="2"
              value={(config.default_risk_per_trade_pct * 100).toFixed(2)}
              onChange={e => set('default_risk_per_trade_pct', parseFloat(e.target.value) / 100)}
              className="w-20 bg-background border-border text-right text-sm"
            />
            <span className="text-sm text-muted-foreground">%</span>
          </div>
        </Field>

        <Field label="Max Positions" description="Total open positions across all strategies">
          <Input
            type="number" step="1" min="1" max="50"
            value={config.max_total_positions}
            onChange={e => set('max_total_positions', parseInt(e.target.value))}
            className="w-20 bg-background border-border text-right text-sm"
          />
        </Field>

        <Field label="Circuit Breaker Action" description="Action when a limit is breached">
          <Select value={config.circuit_breaker_action} onValueChange={v => set('circuit_breaker_action', v)}>
            <SelectTrigger className="w-40 bg-background border-border text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="pause">Pause new trades</SelectItem>
              <SelectItem value="reduce_50pct">Reduce size 50%</SelectItem>
              <SelectItem value="close_all">Close all positions</SelectItem>
            </SelectContent>
          </Select>
        </Field>
      </Section>

      {/* Automation */}
      <Section title="Automation">
        <Field label="Global Automation" description="Master switch for all automated execution">
          <Switch
            checked={config.global_automation_on}
            onCheckedChange={v => set('global_automation_on', v)}
            className={config.global_automation_on ? 'data-[state=checked]:bg-[var(--profit)]' : ''}
          />
        </Field>

        <Field label="Confirmation Window" description="Seconds to review before auto-executing a signal (0 = instant)">
          <Select
            value={String(config.auto_execute_window_sec)}
            onValueChange={v => set('auto_execute_window_sec', parseInt(v))}
          >
            <SelectTrigger className="w-32 bg-background border-border text-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="0">0s (instant)</SelectItem>
              <SelectItem value="10">10 seconds</SelectItem>
              <SelectItem value="30">30 seconds</SelectItem>
              <SelectItem value="60">60 seconds</SelectItem>
            </SelectContent>
          </Select>
        </Field>

        <Field label="Training Mode" description="Generate signals and trade at minimal size (10%) for testing">
          <Switch
            checked={config.training_mode}
            onCheckedChange={v => set('training_mode', v)}
          />
        </Field>
      </Section>

      {/* Broker Connection */}
      <Section title="Broker Connection — Alpaca">
        <div className="flex items-center gap-2 mb-3">
          {alpacaStatus?.connected
            ? <><CheckCircle className="h-4 w-4 text-[var(--profit)]" /><span className="text-sm text-[var(--profit)]">Connected (Paper Mode)</span></>
            : <><XCircle className="h-4 w-4 text-[var(--loss)]" /><span className="text-sm text-muted-foreground">Not connected</span></>
          }
        </div>

        <div className="space-y-2 p-3 bg-[#1e2030] rounded-md text-xs">
          <div className="flex items-start gap-2">
            <AlertTriangle className="h-3 w-3 text-[var(--warning-color)] flex-shrink-0 mt-0.5" />
            <p className="text-muted-foreground">
              API keys are stored in your <code className="text-foreground">.env</code> file on the backend server, not in the browser.
              To update, edit <code className="text-foreground">backend/.env</code> and restart the backend.
            </p>
          </div>
        </div>

        <div className="text-xs text-muted-foreground space-y-1 p-3 bg-[#1e2030] rounded-md font-mono">
          <p>ALPACA_API_KEY=your_key_here</p>
          <p>ALPACA_SECRET_KEY=your_secret_here</p>
          <p>ALPACA_PAPER=true</p>
        </div>

        <Button variant="outline" onClick={testAlpaca} disabled={testingAlpaca}>
          {testingAlpaca ? 'Testing...' : 'Test Connection'}
        </Button>
      </Section>
    </div>
  );
}
