'use client';
import { create } from 'zustand';
import type {
  PortfolioSummary, Position, RegimeState, Signal,
  Strategy, RiskUtilization, RiskConfig,
} from '@/types';

interface PortfolioStore {
  summary: PortfolioSummary | null;
  positions: Position[];
  riskUtilization: RiskUtilization | null;
  lastUpdated: Date | null;
  setSummary: (s: PortfolioSummary) => void;
  setPositions: (p: Position[]) => void;
  setRiskUtilization: (r: RiskUtilization) => void;
}

export const usePortfolioStore = create<PortfolioStore>((set) => ({
  summary: null,
  positions: [],
  riskUtilization: null,
  lastUpdated: null,
  setSummary: (summary) => set({ summary, lastUpdated: new Date() }),
  setPositions: (positions) => set({ positions }),
  setRiskUtilization: (riskUtilization) => set({ riskUtilization }),
}));

interface RegimeStore {
  regime: RegimeState | null;
  setRegime: (r: RegimeState) => void;
}

export const useRegimeStore = create<RegimeStore>((set) => ({
  regime: null,
  setRegime: (regime) => set({ regime }),
}));

interface SignalStore {
  pendingSignals: Signal[];
  setPendingSignals: (s: Signal[]) => void;
  addSignal: (s: Signal) => void;
  removeSignal: (id: string) => void;
  updateSignal: (id: string, updates: Partial<Signal>) => void;
}

export const useSignalStore = create<SignalStore>((set) => ({
  pendingSignals: [],
  setPendingSignals: (pendingSignals) => set({ pendingSignals }),
  addSignal: (signal) =>
    set((state) => ({
      pendingSignals: [signal, ...state.pendingSignals.filter((s) => s.id !== signal.id)],
    })),
  removeSignal: (id) =>
    set((state) => ({ pendingSignals: state.pendingSignals.filter((s) => s.id !== id) })),
  updateSignal: (id, updates) =>
    set((state) => ({
      pendingSignals: state.pendingSignals.map((s) => (s.id === id ? { ...s, ...updates } : s)),
    })),
}));

interface StrategyStore {
  strategies: Strategy[];
  selectedStrategyId: string | null;
  setStrategies: (s: Strategy[]) => void;
  setSelectedStrategy: (id: string | null) => void;
  updateStrategy: (id: string, updates: Partial<Strategy>) => void;
}

export const useStrategyStore = create<StrategyStore>((set) => ({
  strategies: [],
  selectedStrategyId: null,
  setStrategies: (strategies) => set({ strategies }),
  setSelectedStrategy: (selectedStrategyId) => set({ selectedStrategyId }),
  updateStrategy: (id, updates) =>
    set((state) => ({
      strategies: state.strategies.map((s) => (s.id === id ? { ...s, ...updates } : s)),
    })),
}));

interface AppStore {
  globalAutomationOn: boolean;
  circuitBreakerActive: boolean;
  circuitBreakerMessage: string;
  connected: boolean;
  setGlobalAutomation: (on: boolean) => void;
  setCircuitBreaker: (active: boolean, message: string) => void;
  setConnected: (connected: boolean) => void;
}

export const useAppStore = create<AppStore>((set) => ({
  globalAutomationOn: false,
  circuitBreakerActive: false,
  circuitBreakerMessage: '',
  connected: false,
  setGlobalAutomation: (globalAutomationOn) => set({ globalAutomationOn }),
  setCircuitBreaker: (circuitBreakerActive, circuitBreakerMessage) =>
    set({ circuitBreakerActive, circuitBreakerMessage }),
  setConnected: (connected) => set({ connected }),
}));
