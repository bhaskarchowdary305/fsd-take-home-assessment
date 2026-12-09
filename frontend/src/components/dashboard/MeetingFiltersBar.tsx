"use client";

import { CATEGORY_FILTER_OPTIONS, SOURCE_FILTER_OPTIONS } from "@/lib/labels";
import type { MeetingCategory, MeetingFilters, SourceFilter } from "@/types/meeting";

import styles from "./Dashboard.module.css";

interface MeetingFiltersBarProps {
  filters: MeetingFilters;
  onChange: (filters: MeetingFilters) => void;
}

export function MeetingFiltersBar({ filters, onChange }: MeetingFiltersBarProps) {
  const update = <K extends keyof MeetingFilters>(key: K, value: MeetingFilters[K]) =>
    onChange({ ...filters, [key]: value });

  return (
    <section className={styles.filters} aria-label="Filters">
      <label className={styles.field}>
        <span>Sources</span>
        <select
          value={filters.source}
          onChange={(event) => update("source", event.target.value as SourceFilter)}
        >
          {SOURCE_FILTER_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label className={styles.field}>
        <span>Category</span>
        <select
          value={filters.category}
          onChange={(event) =>
            update("category", event.target.value as MeetingCategory | "")
          }
        >
          {CATEGORY_FILTER_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label className={styles.field}>
        <span>Search</span>
        <input
          type="search"
          value={filters.search}
          placeholder="Title, client, company, owner"
          onChange={(event) => update("search", event.target.value)}
        />
      </label>
      <label className={styles.checkbox}>
        <input
          type="checkbox"
          checked={filters.conflictsOnly}
          onChange={(event) => update("conflictsOnly", event.target.checked)}
        />
        Conflicts only
      </label>
    </section>
  );
}
