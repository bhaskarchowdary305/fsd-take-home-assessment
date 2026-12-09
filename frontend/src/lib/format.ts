import type { FieldContent } from "@/types/meeting";

import { MEETING_MODE_LABELS } from "./labels";

export const EMPTY_VALUE = "—";

export function formatTime(iso: string | null, timeZone?: string): string {
  if (!iso) {
    return EMPTY_VALUE;
  }
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    timeZone,
  }).format(new Date(iso));
}

export function formatDate(isoDate: string | null): string {
  if (!isoDate) {
    return EMPTY_VALUE;
  }
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, month - 1, day)));
}

export function formatDateTime(iso: string | null): string {
  if (!iso) {
    return "never";
  }
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(iso));
}

export function formatFieldValue(value: FieldContent): string {
  if (value === null || value === "") {
    return EMPTY_VALUE;
  }
  if (Array.isArray(value)) {
    return value.length ? value.map(String).join(", ") : EMPTY_VALUE;
  }
  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }
  return MEETING_MODE_LABELS[String(value)] ?? String(value);
}

export function formatScore(score: number): string {
  return `${Math.round(score * 100)}%`;
}

export function pluralize(count: number, noun: string): string {
  return `${count} ${noun}${count === 1 ? "" : "s"}`;
}
