import type {
  PortfolioSummary, Position, RiskUtilization, RegimeState,
  Signal, Strategy, Order, BacktestRun, BacktestConfig, RiskConfig,
} from '@/types';

const BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

// ─── Portfolio ────────────────────────────────────────────
export const api = {
  // Portfolio
  getPortfolioSummary: () => request<PortfolioSummary>('/portfolio/summary'),
  getPositions: () => request<Position[]>('/portfolio/positions'),
  getRiskUtilization: () => request<RiskUtilization>('/portfolio/risk-utilization'),

  // Regime
  getRegime: () => request<RegimeState>('/regime/current'),
  refreshRegime: () => request<{ message: string }>('/regime/refresh', { method: 'POST' }),

  // Signals
  getPendingSignals: () => request<Signal[]>('/signals/pending'),
  getSignalHistory: (params?: { strategy_id?: string; status?: string; limit?: number }) => {
    const qs = new URLSearchParams(params as Record<string, string>).toString();
    return request<Signal[]>(`/signals/history${qs ? `?${qs}` : ''}`);
  },
  executeSignal: (id: string, size_override?: number) =>
    request<{ message: string; order_id: string }>(`/signals/${id}/execute`, {
      method: 'POST',
      body: JSON.stringify({ size_override }),
    }),
  skipSignal: (id: string, notes?: string) =>
    request<{ message: string }>(`/signals/${id}/skip`, {
      method: 'POST',
      body: JSON.stringify({ notes }),
    }),

  // Strategies
  getStrategies: () => request<Strategy[]>('/strategies'),
  getStrategy: (id: string) => request<Strategy>(`/strategies/${id}`),
  updateStrategyParams: (id: string, parameters: Record<string, unknown>) =>
    request<{ message: string }>(`/strategies/${id}/params`, {
      method: 'PUT',
      body: JSON.stringify({ parameters }),
    }),
  toggleAutomation: (id: string, automation_on: boolean) =>
    request<{ message: string }>(`/strategies/${id}/automation`, {
      method: 'PUT',
      body: JSON.stringify({ automation_on }),
    }),
  toggleLive: (id: string) =>
    request<{ message: string }>(`/strategies/${id}/live`, { method: 'PUT' }),
  cloneStrategy: (id: string, new_name?: string) =>
    request<Strategy>(`/strategies/${id}/clone?new_name=${encodeURIComponent(new_name || '')}`, {
      method: 'POST',
    }),

  // Orders
  getOrders: (params?: { status?: string; strategy_id?: string; limit?: number }) => {
    const qs = new URLSearchParams(params as Record<string, string>).toString();
    return request<Order[]>(`/orders${qs ? `?${qs}` : ''}`);
  },
  placeOrder: (payload: {
    ticker: string; side: string; quantity: number; order_type: string;
    limit_price?: number; stop_price?: number; target_price?: number; strategy_id?: string;
  }) => request<Order>('/orders', { method: 'POST', body: JSON.stringify(payload) }),
  cancelOrder: (id: string) =>
    request<{ message: string }>(`/orders/${id}`, { method: 'DELETE' }),

  // Backtest
  runBacktest: (config: BacktestConfig) =>
    request<BacktestRun>('/backtest/run', { method: 'POST', body: JSON.stringify(config) }),
  getBacktestRuns: () => request<BacktestRun[]>('/backtest/runs'),
  getBacktestRun: (id: string) => request<BacktestRun>(`/backtest/runs/${id}`),
  promoteBacktest: (run_id: string, new_strategy_id: string, new_strategy_name: string) =>
    request<{ message: string }>(`/backtest/runs/${run_id}/promote`, {
      method: 'POST',
      body: JSON.stringify({ new_strategy_id, new_strategy_name }),
    }),

  // Settings
  getRiskConfig: () => request<RiskConfig>('/settings/risk'),
  updateRiskConfig: (updates: Partial<RiskConfig>) =>
    request<{ message: string }>('/settings/risk', { method: 'PUT', body: JSON.stringify(updates) }),
  getConnections: () => request<Record<string, unknown>>('/settings/connections'),
  testAlpacaConnection: () =>
    request<{ connected: boolean; equity?: number }>('/settings/connections/alpaca/test', { method: 'POST' }),

  // Health
  health: () => request<{ status: string }>('/health'),
};
