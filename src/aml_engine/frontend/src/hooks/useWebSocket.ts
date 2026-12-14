import { useState, useEffect, useRef } from 'react';

export interface LiveTransaction {
  id: string;
  amount: number;
  risk: number;
  country: string;
  time: string;
}

export const useWebSocket = (intervalMs = 3000) => {
  const [connected, setConnected] = useState(true);
  const [paused, setPaused] = useState(false);
  const [feed, setFeed] = useState<LiveTransaction[]>([]);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (!connected || paused) {
      if (timerRef.current) window.clearInterval(timerRef.current);
      return;
    }
    timerRef.current = window.setInterval(() => {
      const countries = ['Russia', 'Cyprus', 'Nigeria', 'UAE', 'Myanmar', 'USA'];
      const txn: LiveTransaction = {
        id: `TRX-${Date.now().toString().slice(-7)}`,
        amount: Math.floor(Math.random() * 500000) + 1000,
        risk: Math.floor(Math.random() * 100),
        country: countries[Math.floor(Math.random() * countries.length)],
        time: new Date().toLocaleTimeString(),
      };
      setFeed(prev => [txn, ...prev].slice(0, 20));
    }, intervalMs);
    return () => { if (timerRef.current) window.clearInterval(timerRef.current); };
  }, [connected, paused, intervalMs]);

  return { feed, connected, paused, setPaused, setConnected };
};
