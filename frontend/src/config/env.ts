const DEFAULT_SEARCH_DEBOUNCE_MS = 250;
const DEFAULT_PAGE_SIZE_OPTIONS = [10, 25, 50];

function toPositiveInt(value: string | undefined, fallback: number): number {
  const parsed = Number.parseInt(value ?? "", 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : fallback;
}

function toPositiveIntList(value: string | undefined, fallback: number[]): number[] {
  const parsed = (value ?? "")
    .split(",")
    .map((item) => Number.parseInt(item.trim(), 10))
    .filter((item) => Number.isFinite(item) && item > 0);
  return parsed.length ? parsed : fallback;
}

const pageSizeOptions = toPositiveIntList(
  process.env.NEXT_PUBLIC_PAGE_SIZE_OPTIONS,
  DEFAULT_PAGE_SIZE_OPTIONS,
);

export const appConfig = {
  appName: process.env.NEXT_PUBLIC_APP_NAME ?? "Event Sync Service",
  apiBasePath: (process.env.NEXT_PUBLIC_API_BASE_PATH ?? "/api").replace(/\/$/, ""),
  searchDebounceMs: toPositiveInt(
    process.env.NEXT_PUBLIC_SEARCH_DEBOUNCE_MS,
    DEFAULT_SEARCH_DEBOUNCE_MS,
  ),
  pageSizeOptions,
  defaultPageSize: pageSizeOptions[0],
} as const;
