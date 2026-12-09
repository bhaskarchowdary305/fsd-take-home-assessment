export type Source = "crm" | "calendar";

export type Severity = "info" | "warning" | "error";

export type MeetingCategory = "client" | "internal";

export type FieldStatus =
  | "match"
  | "conflict"
  | "variant"
  | "crm_only"
  | "calendar_only"
  | "missing";

export type SourceFilter = "all" | "both" | "crm_only" | "calendar_only";

export type FieldPrimitive = string | number | boolean | null;

export type FieldContent = FieldPrimitive | FieldPrimitive[];

export interface FieldValue {
  name: string;
  label: string;
  value: FieldContent;
  source: Source | null;
  crm_value: FieldContent;
  calendar_value: FieldContent;
  status: FieldStatus;
}

export interface DataIssue {
  source: Source;
  record_id: string;
  field: string;
  severity: Severity;
  message: string;
}

export interface SourceRecord {
  source: Source;
  record_id: string;
  role: "primary" | "duplicate";
  raw: Record<string, unknown>;
}

export interface MeetingSummary {
  id: string;
  title: string | null;
  date: string | null;
  start: string | null;
  end: string | null;
  client: string | null;
  company: string | null;
  owner: string | null;
  location: string | null;
  meeting_mode: string | null;
  status: string | null;
  category: MeetingCategory;
  is_recurring: boolean | null;
  sources: Source[];
  match_confidence: number | null;
  conflict_fields: string[];
  duplicate_count: number;
  issue_count: number;
}

export interface MeetingDetail extends MeetingSummary {
  fields: FieldValue[];
  match_breakdown: Record<string, number>;
  records: SourceRecord[];
  issues: DataIssue[];
}

export interface MeetingList {
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  items: MeetingSummary[];
}

export interface Pagination {
  page: number;
  pageSize: number;
}

export interface SummaryStats {
  total_meetings: number;
  matched: number;
  crm_only: number;
  calendar_only: number;
  with_conflicts: number;
  with_duplicates: number;
  crm_records: number;
  calendar_records: number;
  issues_by_severity: Record<Severity, number>;
  timezone: string;
  last_synced_at: string | null;
}

export interface SyncResponse {
  status: string;
  synced_at: string;
  total_meetings: number;
}

export interface MeetingFilters {
  source: SourceFilter;
  category: MeetingCategory | "";
  conflictsOnly: boolean;
  search: string;
}
