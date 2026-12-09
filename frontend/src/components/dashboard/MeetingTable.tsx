"use client";

import { Badge, SourceBadge } from "@/components/ui/Badge";
import { EMPTY_VALUE, formatDate, formatTime, pluralize } from "@/lib/format";
import type { MeetingSummary } from "@/types/meeting";

import styles from "./Dashboard.module.css";

interface MeetingTableProps {
  meetings: MeetingSummary[];
  selectedId: string | null;
  timeZone?: string;
  onSelect: (id: string) => void;
}

function MeetingFlags({ meeting }: { meeting: MeetingSummary }) {
  return (
    <>
      {meeting.conflict_fields.length > 0 && (
        <Badge tone="conflict" title={meeting.conflict_fields.join(", ")}>
          {pluralize(meeting.conflict_fields.length, "conflict")}
        </Badge>
      )}
      {meeting.duplicate_count > 0 && (
        <Badge tone="duplicate">{pluralize(meeting.duplicate_count, "duplicate")}</Badge>
      )}
      {meeting.issue_count > 0 && (
        <Badge tone="neutral">{pluralize(meeting.issue_count, "issue")}</Badge>
      )}
    </>
  );
}

export function MeetingTable({ meetings, selectedId, timeZone, onSelect }: MeetingTableProps) {
  if (meetings.length === 0) {
    return <p className={styles.emptyState}>No meetings match the current filters.</p>;
  }

  return (
    <table className={styles.table}>
      <thead>
        <tr>
          <th scope="col">Date</th>
          <th scope="col">Time</th>
          <th scope="col">Title</th>
          <th scope="col">Client</th>
          <th scope="col">Owner</th>
          <th scope="col">Sources</th>
          <th scope="col">Flags</th>
        </tr>
      </thead>
      <tbody>
        {meetings.map((meeting) => (
          <tr
            key={meeting.id}
            className={meeting.id === selectedId ? styles.selected : undefined}
            aria-selected={meeting.id === selectedId}
            tabIndex={0}
            onClick={() => onSelect(meeting.id)}
            onKeyDown={(event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onSelect(meeting.id);
              }
            }}
          >
            <td className={styles.nowrap}>{formatDate(meeting.date)}</td>
            <td className={styles.nowrap}>{formatTime(meeting.start, timeZone)}</td>
            <td className={styles.titleCell}>{meeting.title ?? "(untitled)"}</td>
            <td>{meeting.client ?? meeting.company ?? EMPTY_VALUE}</td>
            <td>{meeting.owner ?? EMPTY_VALUE}</td>
            <td>
              {meeting.sources.map((source) => (
                <SourceBadge key={source} source={source} />
              ))}
            </td>
            <td>
              <MeetingFlags meeting={meeting} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
