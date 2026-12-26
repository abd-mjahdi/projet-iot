import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Polls `fn` on a fixed interval. `key` restarts the loop (e.g. plant id).
 * Previous data is kept on error so the UI does not flash empty.
 */
export function usePoll(fn, intervalMs, key) {
  const fnRef = useRef(fn);
  fnRef.current = fn;

  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    try {
      const result = await fnRef.current();
      setData(result);
      setError(null);
      setLoading(false);
      return result;
    } catch (err) {
      setError(err);
      setLoading(false);
      return undefined;
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    setData(null);

    async function run() {
      try {
        const result = await fnRef.current();
        if (!cancelled) {
          setData(result);
          setError(null);
          setLoading(false);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err);
          setLoading(false);
        }
      }
    }

    run();
    const timer = setInterval(run, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [intervalMs, key]);

  return { data, error, loading, reload };
}
