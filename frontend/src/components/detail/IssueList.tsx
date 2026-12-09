import { SeverityBadge } from "@/components/ui/Badge";
import { SOURCE_LABELS } from "@/lib/labels";
import type { DataIssue } from "@/types/meeting";

import styles from "./MeetingDetail.module.css";

export function IssueList({ issues }: { issues: DataIssue[] }) {
  if (issues.length === 0) {
    return <p className={styles.muted}>No data quality issues.</p>;
  }
  return (
    <ul className={styles.issueList}>
      {issues.map((issue, index) => (
        <li key={`${issue.source}-${issue.record_id}-${issue.field}-${index}`}>
          <SeverityBadge severity={issue.severity} />
          <span className={styles.issueRef}>
            {SOURCE_LABELS[issue.source]} {issue.record_id} · {issue.field}
          </span>
          <span>{issue.message}</span>
        </li>
      ))}
    </ul>
  );
}
