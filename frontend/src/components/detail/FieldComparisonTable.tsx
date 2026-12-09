import { FieldStatusBadge, SourceBadge } from "@/components/ui/Badge";
import { formatFieldValue } from "@/lib/format";
import type { FieldValue } from "@/types/meeting";

import styles from "./MeetingDetail.module.css";

export function FieldComparisonTable({ fields }: { fields: FieldValue[] }) {
  return (
    <table className={styles.fieldTable}>
      <thead>
        <tr>
          <th scope="col">Field</th>
          <th scope="col">Unified value</th>
          <th scope="col">CRM</th>
          <th scope="col">Calendar</th>
          <th scope="col">Status</th>
        </tr>
      </thead>
      <tbody>
        {fields.map((field) => (
          <tr
            key={field.name}
            className={field.status === "conflict" ? styles.conflictRow : undefined}
          >
            <th scope="row">{field.label}</th>
            <td>
              {formatFieldValue(field.value)}{" "}
              {field.source && (
                <SourceBadge source={field.source} title="Source of the unified value" />
              )}
            </td>
            <td>{formatFieldValue(field.crm_value)}</td>
            <td>{formatFieldValue(field.calendar_value)}</td>
            <td>
              <FieldStatusBadge status={field.status} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
