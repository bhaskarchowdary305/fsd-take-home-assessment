"use client";

import { useState } from "react";

import { MeetingDetailPanel } from "@/components/detail/MeetingDetailPanel";
import { ErrorBanner } from "@/components/ui/ErrorBanner";
import { appConfig } from "@/config/env";
import { useMeetingData } from "@/hooks/useMeetingData";
import { formatDateTime } from "@/lib/format";
import type { MeetingFilters, Pagination } from "@/types/meeting";

import styles from "./Dashboard.module.css";
import { MeetingFiltersBar } from "./MeetingFiltersBar";
import { MeetingTable } from "./MeetingTable";
import { PaginationBar } from "./PaginationBar";
import { SummaryBar } from "./SummaryBar";

const INITIAL_FILTERS: MeetingFilters = {
  source: "all",
  category: "",
  conflictsOnly: false,
  search: "",
};

const INITIAL_PAGINATION: Pagination = {
  page: 1,
  pageSize: appConfig.defaultPageSize,
};

export function MeetingDashboard() {
  const [filters, setFilters] = useState<MeetingFilters>(INITIAL_FILTERS);
  const [pagination, setPagination] = useState<Pagination>(INITIAL_PAGINATION);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const { summary, meetings, detail, sync, isSyncing, syncError } = useMeetingData(
    filters,
    pagination,
    selectedId,
  );

  const handleFiltersChange = (next: MeetingFilters) => {
    setFilters(next);
    setPagination((current) => ({ ...current, page: 1 }));
  };

  const timeZone = summary.data?.timezone;
  const error = syncError ?? summary.error ?? meetings.error ?? detail.error;
  const list = meetings.data;

  return (
    <div className={styles.page}>
      <header className={styles.topbar}>
        <div>
          <h1>{appConfig.appName}</h1>
          <p className={styles.subtitle}>
            CRM and Calendar meetings reconciled into one view
          </p>
        </div>
        <div className={styles.topbarActions}>
          {summary.data && (
            <span className={styles.syncMeta}>
              Last sync {formatDateTime(summary.data.last_synced_at)} · times in{" "}
              {summary.data.timezone}
            </span>
          )}
          <button
            type="button"
            className={styles.primaryButton}
            onClick={sync}
            disabled={isSyncing}
          >
            {isSyncing ? "Syncing…" : "Re-sync sources"}
          </button>
        </div>
      </header>

      <div className={styles.content}>
        <ErrorBanner message={error} />
        <SummaryBar summary={summary.data} />
        <MeetingFiltersBar filters={filters} onChange={handleFiltersChange} />

        <main className={styles.layout}>
          <section
            className={`${styles.panel} ${styles.listPanel}`}
            aria-busy={meetings.isLoading}
            aria-label="Meetings"
          >
            <div
              className={`${styles.tableScroll} ${meetings.isLoading ? styles.loading : ""}`}
            >
              {list ? (
                <MeetingTable
                  meetings={list.items}
                  selectedId={selectedId}
                  timeZone={timeZone}
                  onSelect={setSelectedId}
                />
              ) : (
                <p className={styles.emptyState}>Loading meetings…</p>
              )}
            </div>
            {list && (
              <PaginationBar
                page={list.page}
                pageSize={list.page_size}
                total={list.total}
                totalPages={list.total_pages}
                disabled={meetings.isLoading}
                onPageChange={(page) => setPagination((current) => ({ ...current, page }))}
                onPageSizeChange={(pageSize) => setPagination({ page: 1, pageSize })}
              />
            )}
          </section>
          <aside className={`${styles.panel} ${styles.detail}`} aria-label="Meeting detail">
            <MeetingDetailPanel meeting={detail.data} isLoading={detail.isLoading} />
          </aside>
        </main>
      </div>
    </div>
  );
}
