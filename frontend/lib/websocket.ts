'use client';
import type { WSMessage } from '@/types';

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000/ws/live';

type Handler = (msg: WSMessage) => void;

class WebSocketClient {
  private ws: WebSocket | null = null;
  private handlers: Handler[] = [];
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldConnect = false;
  private pingInterval: ReturnType<typeof setInterval> | null = null;

  connect() {
    if (typeof window === 'undefined') return;
    this.shouldConnect = true;
    this._connect();
  }

  disconnect() {
    this.shouldConnect = false;
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    if (this.pingInterval) clearInterval(this.pingInterval);
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  on(handler: Handler) {
    this.handlers.push(handler);
    return () => {
      this.handlers = this.handlers.filter((h) => h !== handler);
    };
  }

  private _connect() {
    if (!this.shouldConnect) return;
    try {
      this.ws = new WebSocket(WS_URL);

      this.ws.onopen = () => {
        console.log('[WS] Connected');
        // Ping every 30s to keep alive
        this.pingInterval = setInterval(() => {
          if (this.ws?.readyState === WebSocket.OPEN) {
            this.ws.send('ping');
          }
        }, 30000);
      };

      this.ws.onmessage = (event) => {
        try {
          const msg: WSMessage = JSON.parse(event.data);
          this.handlers.forEach((h) => h(msg));
        } catch {
          // ignore parse errors
        }
      };

      this.ws.onclose = () => {
        console.log('[WS] Disconnected');
        if (this.pingInterval) clearInterval(this.pingInterval);
        if (this.shouldConnect) {
          this.reconnectTimer = setTimeout(() => this._connect(), 3000);
        }
      };

      this.ws.onerror = () => {
        // handled in onclose
      };
    } catch (err) {
      console.warn('[WS] Connection failed, retrying...', err);
      if (this.shouldConnect) {
        this.reconnectTimer = setTimeout(() => this._connect(), 5000);
      }
    }
  }
}

export const wsClient = new WebSocketClient();
