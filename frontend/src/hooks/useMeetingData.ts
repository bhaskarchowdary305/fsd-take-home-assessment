"use client";

import { useCallback, useMemo, useState } from "react";

import { appConfig } from "@/config/env";
import { toErrorMessage } from "@/lib/api/client";
import { meetingsApi } from "@/lib/api/meetings";
import type { MeetingFilters, Pagination } from "@/types/meeting";

import { useApiResource } from "./useApiResource";
import { useDebouncedValue } from "./useDebouncedValue";

export function useMeetingData(
  filters: MeetingFilters,
  pagination: Pagination,
  selectedId: string | null,
) {
  const [revision, setRevision] = useState(0);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncError, setSyncError] = useState<string>();

  const debouncedSearch = useDebouncedValue(filters.search, appConfig.searchDebounceMs);
  const { source, category, conflictsOnly } = filters;
  const effectiveFilters = useMemo<MeetingFilters>(
    () => ({ source, category, conflictsOnly, search: debouncedSearch }),
    [source, category, conflictsOnly, debouncedSearch],
  );
  const { page, pageSize } = pagination;
  const effectivePagination = useMemo<Pagination>(
    () => ({ page, pageSize }),
    [page, pageSize],
  );
  const filtersKey = JSON.stringify([effectiveFilters, effectivePagination]);

  const summaryFetcher = useCallback(
    (signal: AbortSignal) => meetingsApi.summary(signal),
    [],
  );
  const listFetcher = useCallback(
    (signal: AbortSignal) =>
      meetingsApi.list(effectiveFilters, effectivePagination, signal),
    [effectiveFilters, effectivePagination],
  );
  const detailFetcher = useCallback(
    (signal: AbortSignal) => meetingsApi.get(selectedId ?? "", signal),
    [selectedId],
  );

  const summary = useApiResource(`summary:${revision}`, summaryFetcher);
  const meetings = useApiResource(`list:${revision}:${filtersKey}`, listFetcher);
  const detail = useApiResource(
    selectedId ? `detail:${revision}:${selectedId}` : null,
    detailFetcher,
  );

  const sync = useCallback(async () => {
    setIsSyncing(true);
    setSyncError(undefined);
    try {
      await meetingsApi.sync();
      setRevision((value) => value + 1);
    } catch (error) {
      setSyncError(toErrorMessage(error));
    } finally {
      setIsSyncing(false);
    }
  }, []);

  return { summary, meetings, detail, sync, isSyncing, syncError };
}
