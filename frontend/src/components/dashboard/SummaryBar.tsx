import type { CSSProperties } from "react";

import type { SummaryStats } from "@/types/meeting";

import styles from "./Dashboard.module.css";

interface Stat {
  label: string;
  value: number;
  hint: string;
  accent: string;
}

export function SummaryBar({ summary }: { summary?: SummaryStats }) {
  if (!summary) {
    return null;
  }
  const { issues_by_severity: severities } = summary;
  const totalIssues = Object.values(severities).reduce((total, count) => total + count, 0);
  const stats: Stat[] = [
    {
      label: "Meetings",
      value: summary.total_meetings,
      hint: `${summary.crm_records} CRM + ${summary.calendar_records} calendar records`,
      accent: "var(--crm)",
    },
    { label: "Matched", value: summary.matched, hint: "Found in both sources", accent: "var(--match)" },
    { label: "CRM only", value: summary.crm_only, hint: "No calendar counterpart", accent: "var(--crm)" },
    {
      label: "Calendar only",
      value: summary.calendar_only,
      hint: "No CRM counterpart",
      accent: "var(--calendar)",
    },
    {
      label: "With conflicts",
      value: summary.with_conflicts,
      hint: "Sources disagree on a field",
      accent: "var(--conflict)",
    },
    {
      label: "With duplicates",
      value: summary.with_duplicates,
      hint: "Duplicate record inside one source",
      accent: "var(--variant)",
    },
    {
      label: "Data issues",
      value: totalIssues,
      hint: `${severities.error} errors, ${severities.warning} warnings, ${severities.info} info`,
      accent: "var(--muted)",
    },
  ];

  return (
    <section className={styles.summary} aria-label="Sync summary">
      {stats.map((stat) => (
        <div
          key={stat.label}
          className={styles.stat}
          title={stat.hint}
          style={{ "--accent": stat.accent } as CSSProperties}
        >
          <div className={styles.statValue}>{stat.value}</div>
          <div className={styles.statLabel}>{stat.label}</div>
        </div>
      ))}
    </section>
  );
}
