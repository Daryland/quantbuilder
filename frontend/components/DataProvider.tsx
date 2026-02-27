'use client';
import { useEffect } from 'react';
import { api } from '@/lib/api';
import { wsClient } from '@/lib/websocket';
import {
  usePortfolioStore, useRegimeStore, useSignalStore,
  useStrategyStore, useAppStore,
} from '@/lib/store';
import type { WSMessage } from '@/types';

export function DataProvider({ children }: { children: React.ReactNode }) {
  const { setSummary, setPositions, setRiskUtilization } = usePortfolioStore();
  const { setRegime } = useRegimeStore();
  const { setPendingSignals, addSignal } = useSignalStore();
  const { setStrategies } = useStrategyStore();
  const { setGlobalAutomation, setCircuitBreaker, setConnected } = useAppStore();

  // Initial data load
  useEffect(() => {
    async function loadAll() {
      try {
        const [summary, positions, regime, signals, strategies, risk, riskUtil] = await Promise.allSettled([
          api.getPortfolioSummary(),
          api.getPositions(),
          api.getRegime(),
          api.getPendingSignals(),
          api.getStrategies(),
          api.getRiskConfig(),
          api.getRiskUtilization(),
        ]);

        if (summary.status === 'fulfilled') setSummary(summary.value);
        if (positions.status === 'fulfilled') setPositions(positions.value);
        if (regime.status === 'fulfilled') setRegime(regime.value);
        if (signals.status === 'fulfilled') setPendingSignals(signals.value);
        if (strategies.status === 'fulfilled') setStrategies(strategies.value);
        if (risk.status === 'fulfilled') setGlobalAutomation(risk.value.global_automation_on);
        if (riskUtil.status === 'fulfilled') {
          setRiskUtilization(riskUtil.value);
          setCircuitBreaker(riskUtil.value.circuit_breaker_active, riskUtil.value.circuit_breaker_message);
        }
        setConnected(true);
      } catch (e) {
        console.error('Initial data load failed:', e);
        setConnected(false);
      }
    }
    loadAll();

    // Refresh every 30 seconds
    const interval = setInterval(loadAll, 30000);
    return () => clearInterval(interval);
  }, []);

  // WebSocket live updates
  useEffect(() => {
    wsClient.connect();

    const unsub = wsClient.on((msg: WSMessage) => {
      switch (msg.type) {
        case 'positions_update':
          api.getPositions().then(setPositions).catch(() => {});
          api.getPortfolioSummary().then(setSummary).catch(() => {});
          break;
        case 'new_signal':
          api.getPendingSignals().then(setPendingSignals).catch(() => {});
          break;
        case 'order_fill':
          api.getPositions().then(setPositions).catch(() => {});
          break;
        case 'regime_change':
          api.getRegime().then(setRegime).catch(() => {});
          break;
        case 'circuit_breaker':
          setCircuitBreaker(true, String(msg.data.message || 'Circuit breaker triggered'));
          break;
      }
    });

    return () => {
      unsub();
      wsClient.disconnect();
    };
  }, []);

  return <>{children}</>;
}
