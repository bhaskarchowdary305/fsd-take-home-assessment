import type { SummaryStats } from "@/types/meeting";

import styles from "./Dashboard.module.css";

export function SummaryBar({ summary }: { summary?: SummaryStats }) {
  if (!summary) {
    return null;
  }
  const totalIssues = Object.values(summary.issues_by_severity).reduce(
    (total, count) => total + count,
    0,
  );
  const stats: ReadonlyArray<[string, number, string]> = [
    ["Meetings", summary.total_meetings,
      `${summary.crm_records} CRM + ${summary.calendar_records} calendar records`],
    ["Matched", summary.matched, "Found in both sources"],
    ["CRM only", summary.crm_only, "No calendar counterpart"],
    ["Calendar only", summary.calendar_only, "No CRM counterpart"],
    ["With conflicts", summary.with_conflicts, "Sources disagree on a field"],
    ["With duplicates", summary.with_duplicates, "Duplicate record inside one source"],
    ["Data issues", totalIssues,
      `${summary.issues_by_severity.error} errors, ${summary.issues_by_severity.warning} warnings`],
  ];

  return (
    <section className={styles.summary} aria-label="Sync summary">
      {stats.map(([label, value, hint]) => (
        <div key={label} className={styles.stat} title={hint}>
          <div className={styles.statValue}>{value}</div>
          <div className={styles.statLabel}>{label}</div>
        </div>
      ))}
    </section>
  );
}
