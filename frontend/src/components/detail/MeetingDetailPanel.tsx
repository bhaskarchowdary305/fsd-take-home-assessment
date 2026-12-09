import { SourceBadge } from "@/components/ui/Badge";
import { formatScore } from "@/lib/format";
import { SOURCE_LABELS } from "@/lib/labels";
import type { MeetingDetail } from "@/types/meeting";

import { FieldComparisonTable } from "./FieldComparisonTable";
import { IssueList } from "./IssueList";
import styles from "./MeetingDetail.module.css";
import { SourceRecords } from "./SourceRecords";

function MatchSummary({ meeting }: { meeting: MeetingDetail }) {
  if (meeting.match_confidence === null) {
    const source = SOURCE_LABELS[meeting.sources[0]];
    return (
      <p className={styles.muted}>
        Found only in {source}; no record in the other source matched.
      </p>
    );
  }
  const breakdown = Object.entries(meeting.match_breakdown)
    .map(([signal, score]) => `${signal} ${formatScore(score)}`)
    .join(" · ");
  return (
    <p className={styles.muted}>
      Match confidence <strong>{formatScore(meeting.match_confidence)}</strong>
      {breakdown && ` (${breakdown})`}
    </p>
  );
}

interface MeetingDetailPanelProps {
  meeting?: MeetingDetail;
  isLoading: boolean;
}

export function MeetingDetailPanel({ meeting, isLoading }: MeetingDetailPanelProps) {
  if (!meeting) {
    return (
      <p className={styles.muted}>
        {isLoading
          ? "Loading meeting…"
          : "Select a meeting to see where each value came from and where the sources disagree."}
      </p>
    );
  }

  return (
    <article className={isLoading ? styles.loading : undefined} aria-busy={isLoading}>
      <h2 className={styles.title}>{meeting.title ?? "(untitled)"}</h2>
      <div>
        {meeting.sources.map((source) => (
          <SourceBadge key={source} source={source} />
        ))}
      </div>
      <MatchSummary meeting={meeting} />

      <h3 className={styles.heading}>Fields</h3>
      <FieldComparisonTable fields={meeting.fields} />

      <h3 className={styles.heading}>Data quality ({meeting.issues.length})</h3>
      <IssueList issues={meeting.issues} />

      <h3 className={styles.heading}>Source records</h3>
      <SourceRecords records={meeting.records} />
    </article>
  );
}
