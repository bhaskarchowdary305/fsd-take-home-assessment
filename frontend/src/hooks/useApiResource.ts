"use client";

import { useEffect, useState } from "react";

import { toErrorMessage } from "@/lib/api/client";

export type Fetcher<T> = (signal: AbortSignal) => Promise<T>;

interface Settled<T> {
  key: string;
  data?: T;
  error?: string;
}

export interface ResourceState<T> {
  data: T | undefined;
  error: string | undefined;
  isLoading: boolean;
}

export function useApiResource<T>(
  key: string | null,
  fetcher: Fetcher<T>,
): ResourceState<T> {
  const [settled, setSettled] = useState<Settled<T> | null>(null);

  useEffect(() => {
    if (key === null) {
      return;
    }
    const controller = new AbortController();
    fetcher(controller.signal)
      .then((data) => setSettled({ key, data }))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          setSettled((previous) => ({
            key,
            data: previous?.data,
            error: toErrorMessage(error),
          }));
        }
      });
    return () => controller.abort();
  }, [key, fetcher]);

  if (key === null) {
    return { data: undefined, error: undefined, isLoading: false };
  }
  return {
    data: settled?.data,
    error: settled?.key === key ? settled.error : undefined,
    isLoading: settled?.key !== key,
  };
}
