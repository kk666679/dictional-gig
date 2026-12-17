import { useEffect, useRef, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import type { AlertItem } from '@/types/aml';

export function useAlertsStream(initial: AlertItem[] = [], max = 200) {
  const qc = useQueryClient();
  const [items, setItems] = useState<AlertItem[]>(initial);
  const [status, setStatus] = useState<'connecting' | 'live' | 'reconnecting' | 'error'>('connecting');
  const seen = useRef<Set<string>>(new Set(initial.map((i) => String(i.id))));

  useEffect(() => { setItems(initial); seen.current = new Set(initial.map((i) => String(i.id))); }, [initial]);

  useEffect(() => {
    let es: EventSource | null = null;
    let closed = false;
    const connect = () => {
      setStatus((s) => (s === 'live' ? 'reconnecting' : 'connecting'));
      es = new EventSource('/api/dashboard/stream');
      es.onopen = () => { if (!closed) setStatus('live'); };
      es.onerror = () => { if (!closed) setStatus('reconnecting'); };
      es.addEventListener('finding', (ev: MessageEvent) => {
        try {
          const payload = JSON.parse(ev.data) as AlertItem;
          const key = String(payload.id);
          if (seen.current.has(key)) return;
          seen.current.add(key);
          setItems((prev) => [payload, ...prev].slice(0, max));
          qc.invalidateQueries({ queryKey: ['alerts'] });
          qc.invalidateQueries({ queryKey: ['recent-alerts'] });
          qc.invalidateQueries({ queryKey: ['summary'] });
        } catch { /* ignore malformed event */ }
      });
      es.addEventListener('tick', () => { if (!closed) setStatus('live'); });
    };
    connect();
    return () => { closed = true; es?.close(); };
  }, [max, qc]);

  return { items, status };
}
