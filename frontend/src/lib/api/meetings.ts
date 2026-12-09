import type {
  MeetingDetail,
  MeetingFilters,
  MeetingList,
  SummaryStats,
  SyncResponse,
} from "@/types/meeting";

import { apiRequest } from "./client";

export const meetingsApi = {
  list(filters: MeetingFilters, signal?: AbortSignal): Promise<MeetingList> {
    return apiRequest<MeetingList>("/meetings", {
      signal,
      query: {
        source: filters.source,
        category: filters.category,
        conflicts_only: filters.conflictsOnly || undefined,
        search: filters.search.trim(),
      },
    });
  },

  get(id: string, signal?: AbortSignal): Promise<MeetingDetail> {
    return apiRequest<MeetingDetail>(`/meetings/${encodeURIComponent(id)}`, {
      signal,
    });
  },

  summary(signal?: AbortSignal): Promise<SummaryStats> {
    return apiRequest<SummaryStats>("/summary", { signal });
  },

  sync(): Promise<SyncResponse> {
    return apiRequest<SyncResponse>("/sync", { method: "POST" });
  },
};
