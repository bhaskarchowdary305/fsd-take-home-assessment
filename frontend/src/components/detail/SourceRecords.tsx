import { Badge, SourceBadge } from "@/components/ui/Badge";
import type { SourceRecord } from "@/types/meeting";

import styles from "./MeetingDetail.module.css";

export function SourceRecords({ records }: { records: SourceRecord[] }) {
  return (
    <div className={styles.records}>
      {records.map((record) => (
        <details key={`${record.source}-${record.record_id}`}>
          <summary>
            <SourceBadge source={record.source} />
            {record.record_id}
            {record.role === "duplicate" && (
              <Badge tone="duplicate">suspected duplicate</Badge>
            )}
          </summary>
          <pre>{JSON.stringify(record.raw, null, 2)}</pre>
        </details>
      ))}
    </div>
  );
}
