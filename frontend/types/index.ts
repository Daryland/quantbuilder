// ──────────────────────────────────────────────────────────
// Portfolio & Account
// ──────────────────────────────────────────────────────────
export interface PortfolioSummary {
  equity: number;
  cash: number;
  buying_power: number;
  daily_pl: number;
  daily_pl_pct: number;
  portfolio_value: number;
  open_positions_count: number;
  pending_signals_count: number;
}

export interface Position {
  id: string;
  ticker: string;
  strategy_id: string | null;
  asset_class: string;
  side: string;
  quantity: number;
  avg_entry: number;
  current_price: number | null;
  unrealized_pnl: number | null;
  realized_pnl: number | null;
  stop_price: number | null;
  target_price: number | null;
  opened_at: string | null;
  status: string;
}

export interface RiskUtilization {
  daily_pl_pct: number;
  daily_pl_limit_pct: number;
  drawdown_pct: number;
  drawdown_limit_pct: number;
  total_positions: number;
  max_positions: number;
  equities_pct: number;
  equities_limit_pct: number;
  options_pct: number;
  options_limit_pct: number;
  crypto_pct: number;
  crypto_limit_pct: number;
  circuit_breaker_active: boolean;
  circuit_breaker_level: string;
  circuit_breaker_message: string;
}

// ──────────────────────────────────────────────────────────
// Regime
// ──────────────────────────────────────────────────────────
export interface RegimeState {
  trend: 'bull' | 'bear' | 'neutral';
  volatility: 'low' | 'normal' | 'elevated' | 'crisis';
  sentiment: 'extreme_fear' | 'fear' | 'neutral' | 'greed' | 'extreme_greed';
  fg_value: number;
  rate_path: 'hiking' | 'hold' | 'cutting';
  gex_regime: string;
  macro_risk: boolean;
  days_to_next_event: number | null;
  next_event_type: string | null;
  allowed_strategies: string[];
  is_tradeable: boolean;
  size_multiplier: number;
  computed_at: string | null;
}

// ──────────────────────────────────────────────────────────
// Signals
// ──────────────────────────────────────────────────────────
export interface Signal {
  id: string;
  created_at: string | null;
  strategy_id: string;
  ticker: string;
  asset_class: string;
  direction: 1 | -1;
  signal_strength: number | null;
  proposed_size: number | null;
  proposed_entry: number | null;
  proposed_stop: number | null;
  proposed_target: number | null;
  rationale: Record<string, unknown> | null;
  regime_snapshot: Record<string, unknown> | null;
  status: 'pending' | 'executed' | 'skipped' | 'expired' | 'blocked';
  expires_at: string | null;
}

// ──────────────────────────────────────────────────────────
// Strategies
// ──────────────────────────────────────────────────────────
export interface Strategy {
  id: string;
  name: string;
  description: string | null;
  asset_class: string;
  style: string;
  is_live: boolean;
  automation_on: boolean;
  parameters: Record<string, unknown>;
  regime_gates: Record<string, unknown> | null;
  performance_cache: Record<string, unknown> | null;
  parent_id: string | null;
  created_at: string | null;
}

// ──────────────────────────────────────────────────────────
// Orders
// ──────────────────────────────────────────────────────────
export interface Order {
  id: string;
  signal_id: string | null;
  strategy_id: string | null;
  ticker: string;
  asset_class: string;
  order_type: string;
  side: string;
  quantity: number;
  limit_price: number | null;
  stop_price: number | null;
  broker_order_id: string | null;
  status: string;
  filled_price: number | null;
  filled_qty: number | null;
  commission: number | null;
  is_manual: boolean;
  created_at: string | null;
  filled_at: string | null;
}

// ──────────────────────────────────────────────────────────
// Backtest
// ──────────────────────────────────────────────────────────
export interface BacktestConfig {
  strategy_id: string;
  start_date: string;
  end_date: string;
  initial_capital: number;
  parameters: Record<string, unknown>;
  commission_per_share: number;
  slippage_bps: number;
}

export interface BacktestRun {
  id: string;
  strategy_id: string;
  config: BacktestConfig;
  status: 'queued' | 'running' | 'done' | 'failed';
  results: BacktestResults | null;
  equity_curve: EquityCurvePoint[] | null;
  trade_log: TradePnl[] | null;
  error_message: string | null;
  created_at: string | null;
  completed_at: string | null;
}

export interface BacktestResults {
  cagr: number;
  total_return_pct: number;
  max_drawdown_pct: number;
  sharpe: number;
  sortino: number;
  calmar: number;
  win_rate_pct: number;
  avg_win: number;
  avg_loss: number;
  profit_factor: number;
  avg_r_multiple: number;
  avg_holding_days: number;
  tail_ratio: number;
  total_trades: number;
  start_equity: number;
  end_equity: number;
  n_trading_days: number;
}

export interface EquityCurvePoint {
  date: string;
  equity: number;
  drawdown: number;
}

export interface TradePnl {
  ticker: string;
  entry_price: number;
  exit_price: number;
  quantity: number;
  pnl: number;
  r_multiple: number;
  holding_days: number;
  exit_reason: string;
  entry_date: string;
  exit_date: string;
}

// ──────────────────────────────────────────────────────────
// Risk Config
// ──────────────────────────────────────────────────────────
export interface RiskConfig {
  max_daily_loss_pct: number;
  max_drawdown_pct: number;
  max_drawdown_reduce_pct: number;
  max_total_positions: number;
  max_single_position_pct: number;
  max_sector_concentration_pct: number;
  max_equities_pct: number;
  max_options_pct: number;
  max_crypto_pct: number;
  default_risk_per_trade_pct: number;
  max_risk_per_trade_pct: number;
  circuit_breaker_enabled: boolean;
  circuit_breaker_action: string;
  auto_execute_window_sec: number;
  training_mode: boolean;
  training_mode_size_pct: number;
  global_automation_on: boolean;
}

// ──────────────────────────────────────────────────────────
// WebSocket events
// ──────────────────────────────────────────────────────────
export type WSEventType =
  | 'positions_update'
  | 'new_signal'
  | 'order_fill'
  | 'regime_change'
  | 'circuit_breaker'
  | 'pong';

export interface WSMessage {
  type: WSEventType;
  data: Record<string, unknown>;
}
