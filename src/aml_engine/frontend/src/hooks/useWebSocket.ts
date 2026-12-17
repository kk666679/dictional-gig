/**
 * BLOCKED: Real-time transaction websocket feed is not verified/implemented.
 * This hook intentionally does not fabricate transactions.
 * Use SSE `/api/dashboard/stream` (alerts) or backend-verified websocket endpoint when available.
 */
export interface LiveTransaction {
  id: string;
  amount: number;
  risk: number;
  country: string;
  time: string;
}

export const useWebSocket = (_intervalMs = 3000) => {
  return {
    feed: [] as LiveTransaction[],
    connected: false,
    paused: true,
    setPaused: (_v: boolean) => undefined,
    setConnected: (_v: boolean) => undefined,
    blockedReason: 'Live transaction websocket feed is not available. No fabricated data is shown.',
  };
};
