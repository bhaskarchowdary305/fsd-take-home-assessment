"use client";

import { useState } from "react";

import { MeetingDetailPanel } from "@/components/detail/MeetingDetailPanel";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { appConfig } from "@/config/env";
import { useMeetingData } from "@/hooks/useMeetingData";
import { formatDateTime } from "@/lib/format";
import type { MeetingFilters } from "@/types/meeting";

import styles from "./Dashboard.module.css";
import { MeetingFiltersBar } from "./MeetingFiltersBar";
import { MeetingTable } from "./MeetingTable";
import { SummaryBar } from "./SummaryBar";

const INITIAL_FILTERS: MeetingFilters = {
  source: "all",
  category: "",
  conflictsOnly: false,
  search: "",
};

export function MeetingDashboard() {
  const [filters, setFilters] = useState<MeetingFilters>(INITIAL_FILTERS);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { summary, meetings, detail, sync, isSyncing, syncError } = useMeetingData(
    filters,
    selectedId,
  );

  const timeZone = summary.data?.timezone;
  const error = syncError ?? summary.error ?? meetings.error ?? detail.error;

  return (
    <div className={styles.page}>
      <header className={styles.topbar}>
        <h1>{appConfig.appName}</h1>
        <div className={styles.topbarActions}>
          {summary.data && (
            <span className={styles.muted}>
              Last sync {formatDateTime(summary.data.last_synced_at)} · times in{" "}
              {summary.data.timezone}
            </span>
          )}
          <button type="button" onClick={sync} disabled={isSyncing}>
            {isSyncing ? "Syncing…" : "Re-sync sources"}
          </button>
        </div>
      </header>

      <ErrorBanner message={error} />
      <SummaryBar summary={summary.data} />
      <MeetingFiltersBar filters={filters} onChange={setFilters} />

      <main className={styles.layout}>
        <section
          className={`${styles.panel} ${meetings.isLoading ? styles.loading : ""}`}
          aria-busy={meetings.isLoading}
          aria-label="Meetings"
        >
          {meetings.data ? (
            <MeetingTable
              meetings={meetings.data.items}
              selectedId={selectedId}
              timeZone={timeZone}
              onSelect={setSelectedId}
            />
          ) : (
            <p className={styles.muted}>Loading meetings…</p>
          )}
        </section>
        <aside className={`${styles.panel} ${styles.detail}`} aria-label="Meeting detail">
          <MeetingDetailPanel meeting={detail.data} isLoading={detail.isLoading} />
        </aside>
      </main>
    </div>
  );
}
