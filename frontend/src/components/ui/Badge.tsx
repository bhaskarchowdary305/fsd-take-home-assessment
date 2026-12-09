import type { ReactNode } from "react";

import {
  FIELD_STATUS_HINTS,
  FIELD_STATUS_LABELS,
  SEVERITY_LABELS,
  SOURCE_LABELS,
} from "@/lib/labels";
import type { FieldStatus, Severity, Source } from "@/types/meeting";

import styles from "./Badge.module.css";

export type BadgeTone =
  | Source
  | FieldStatus
  | Severity
  | "duplicate"
  | "neutral";

interface BadgeProps {
  tone: BadgeTone;
  title?: string;
  children: ReactNode;
}

export function Badge({ tone, title, children }: BadgeProps) {
  return (
    <span className={`${styles.badge} ${styles[tone]}`} title={title}>
      {children}
    </span>
  );
}

export function SourceBadge({ source, title }: { source: Source; title?: string }) {
  return (
    <Badge tone={source} title={title}>
      {SOURCE_LABELS[source]}
    </Badge>
  );
}

export function FieldStatusBadge({ status }: { status: FieldStatus }) {
  return (
    <Badge tone={status} title={FIELD_STATUS_HINTS[status]}>
      {FIELD_STATUS_LABELS[status]}
    </Badge>
  );
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <Badge tone={severity}>{SEVERITY_LABELS[severity]}</Badge>;
}
