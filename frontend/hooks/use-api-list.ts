"use client";

import { useCallback, useEffect, useState } from "react";

interface UseApiListOptions {
  autoLoad?: boolean;
  deps?: unknown[];
}

export function useApiList<T>(
  fetcher: () => Promise<T[]>,
  { autoLoad = true, deps = [] }: UseApiListOptions = {}
) {
  const [data, setData] = useState<T[]>([]);
  const [loading, setLoading] = useState<boolean>(autoLoad);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetcher();
      setData(result || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de chargement");
    } finally {
      setLoading(false);
    }
  }, [fetcher]);

  useEffect(() => {
    if (!autoLoad) return;
    let cancelled = false;
    const run = async () => {
      try {
        const result = await fetcher();
        if (!cancelled) setData(result || []);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Erreur de chargement");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, loading, error, setData, setError, reload };
}