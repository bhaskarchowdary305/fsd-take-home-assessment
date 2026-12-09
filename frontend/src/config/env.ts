const DEFAULT_SEARCH_DEBOUNCE_MS = 250;

function toPositiveInt(value: string | undefined, fallback: number): number {
  const parsed = Number.parseInt(value ?? "", 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

export const appConfig = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "Event Sync Service",
  apiBasePath: (process.env.NEXT_PUBLIC_API_BASE_PATH ?? "/api").replace(/\/$/, ""),
  searchDebounceMs: toPositiveInt(
    process.env.NEXT_PUBLIC_SEARCH_DEBOUNCE_MS,
    DEFAULT_SEARCH_DEBOUNCE_MS,
  ),
} as const;
