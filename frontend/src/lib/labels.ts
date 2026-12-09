import type {
  FieldStatus,
  MeetingCategory,
  Severity,
  Source,
  SourceFilter,
} from "@/types/meeting";

export const SOURCE_LABELS: Record<Source, string> = {
  crm: "CRM",
  calendar: "Calendar",
};

export const FIELD_STATUS_LABELS: Record<FieldStatus, string> = {
  match: "Match",
  conflict: "Conflict",
  variant: "Differs",
  crm_only: "CRM only",
  calendar_only: "Calendar only",
  missing: "Missing",
};

export const FIELD_STATUS_HINTS: Record<FieldStatus, string> = {
  match: "Both sources agree",
  conflict: "Sources disagree on a fact that matters",
  variant: "Worded differently; not treated as a conflict",
  crm_only: "Only the CRM has this value",
  calendar_only: "Only the calendar has this value",
  missing: "Neither source has this value",
};

export const SEVERITY_LABELS: Record<Severity, string> = {
  error: "Error",
  warning: "Warning",
  info: "Info",
};

export const SOURCE_FILTER_OPTIONS: ReadonlyArray<{
  value: SourceFilter;
  label: string;
}> = [
  { value: "all", label: "All sources" },
  { value: "both", label: "In both" },
  { value: "crm_only", label: "CRM only" },
  { value: "calendar_only", label: "Calendar only" },
];

export const CATEGORY_FILTER_OPTIONS: ReadonlyArray<{
  value: MeetingCategory | "";
  label: string;
}> = [
  { value: "", label: "All categories" },
  { value: "client", label: "Client" },
  { value: "internal", label: "Internal" },
];

export const MEETING_MODE_LABELS: Record<string, string> = {
  in_person: "In-person",
  virtual: "Virtual",
};
