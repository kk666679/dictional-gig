import { useCallback, useEffect, useState } from 'react';

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[] = [], options?: { immediate?: boolean }) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [loading, setLoading] = useState<boolean>(options?.immediate !== false);

  const run = useCallback(async () => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    try {
      const result = await fn();
      if (!cancelled) setData(result);
      return result;
    } catch (e) {
      if (!cancelled) setError(e as Error);
      throw e;
    } finally {
      if (!cancelled) setLoading(false);
    }
    // cleanup handled by caller pattern; this simple hook is for non-render API calls.
    return undefined as unknown as T;
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    let active = true;
    if (options?.immediate === false) return;
    setLoading(true);
    setError(null);
    fn().then((r) => { if (active) setData(r); }).catch((e) => { if (active) setError(e as Error); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, error, loading, run, setData };
}
