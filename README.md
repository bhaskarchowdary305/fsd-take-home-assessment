# Event Sync Service

Ingests meetings from a **CRM** export and a **Calendar** export, reconciles
records that describe the same real-world meeting, and serves one unified
meeting list through a REST API and a web UI. For every field the UI shows
which source the value came from, what each source said, and whether the
sources conflict.

| Layer    | Stack                                                    |
| -------- | -------------------------------------------------------- |
| Backend  | Python 3.11+, FastAPI, Pydantic v2 (PEP 8, flake8-clean) |
| Frontend | Next.js 16 (App Router), React 19, TypeScript (strict)   |
| Data     | `data/crm_events.json`, `data/calendar_events.json`      |

---

## 1. Quick start

**Prerequisites:** Python **3.11+** and Node.js **20.9+** (with npm).

```bash
npm start
```

Then open **http://localhost:3000**.

That single command:

1. creates `backend/.venv` and installs the Python dependencies (first run only),
2. installs the frontend packages (first run only),
3. creates `backend/.env` and `frontend/.env.local` from their `.env.example`
   files if they do not exist,
4. starts the FastAPI backend on `127.0.0.1:8000` and the Next.js dev server on
   `localhost:3000`, with both logs prefixed in one terminal. `Ctrl+C` stops both.

Other commands:

| Command              | What it does                                                         |
| -------------------- | -------------------------------------------------------------------- |
| `npm start`          | Set up (if needed) and run both services in development mode         |
| `npm run start:prod` | Same, but builds the frontend and serves it with `next start`        |
| `npm run setup`      | Install everything, including dev tools, without starting servers    |
| `npm test`           | Backend tests (pytest) + flake8 + ESLint + TypeScript type check     |
| `npm run lint`       | Linters and type check only                                          |

If Python is not on your `PATH` as `py` (Windows) or `python3`, set
`PYTHON=/path/to/python` before running.

API docs (Swagger UI): **http://localhost:8000/api/docs** (`/` and `/docs` redirect there)

### Running the services separately

```bash
cd backend
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt     # Windows: .venv\Scripts\pip
cp .env.example .env
.venv/bin/python -m app                           # http://127.0.0.1:8000

cd frontend
npm ci
cp .env.example .env.local
npm run dev                                       # http://localhost:3000
```

---

## 2. Architecture

```
Browser ──► Next.js (localhost:3000) ──/api/* rewrite──► FastAPI (127.0.0.1:8000/api)
                                                             │
                                          load ► normalize ► de-duplicate ► match ► merge
                                                             │
                                            data/crm_events.json, data/calendar_events.json
```

* **The frontend never hard-codes a backend URL.** The browser calls
  `NEXT_PUBLIC_API_BASE_PATH` (`/api`) on its own origin, and Next.js proxies it
  to `BACKEND_API_URL` through a rewrite in `next.config.ts`. This avoids CORS
  in the default setup. If the frontend is deployed on a different origin,
  set `CORS_ORIGINS` in the backend.
* **The backend reconciles once at startup** and keeps the result in memory
  (`MeetingStore`, guarded by a lock). `POST /api/sync` re-ingests on demand. If a
  sync fails (e.g. a missing or invalid file), the previous good snapshot keeps
  being served and the error is reported by `/api/health`.

### Project layout

```
backend/
  app/
    __main__.py          entry point: `python -m app`
    main.py              FastAPI app factory, CORS, lifespan sync
    config.py            all settings (env-driven, pydantic-settings)
    schemas.py           API response models
    api/routes.py        REST endpoints
    services/
      loaders.py         read and validate JSON source files
      normalizers.py     map CRM / Calendar records to one shape + data-quality issues
      duplicates.py      detect duplicates within one source
      matching.py        weighted scoring + one-to-one CRM ↔ Calendar matching
      merger.py          build unified meetings with per-field provenance and conflicts
      reconciler.py      orchestrates the pipeline
      store.py           thread-safe snapshot holder
    utils/               text similarity, tolerant date/time parsing
  tests/                 43 tests: reconciliation rules + API contract
frontend/
  src/
    app/                 layout + page (server component shell)
    components/          dashboard (summary, filters, table) and detail panel
    hooks/               data fetching with abort + debounce
    lib/api/             typed API client
    types/               TypeScript mirrors of the API schemas
    config/env.ts        typed access to public env vars
scripts/run.mjs          the single-command launcher (no extra dependencies)
data/                    the provided source files
docs/                    problem statement and AI collaboration notes
```

---

## 3. Approach

The pipeline runs in five stages (`backend/app/services/reconciler.py`).

### 3.1 Load
Each file must be a JSON array. A missing file, invalid JSON or a wrong top-level
type raises `SourceLoadError`, which the API turns into `503` (no data yet) or
`502` (a re-sync failed). Array entries that are not objects are rejected and
reported, not silently skipped.

### 3.2 Normalize
Both sources are mapped onto one `NormalizedEvent` shape: date, timezone-aware
start/end, client, company, owner, attendees, external attendee handles,
location, meeting mode (in-person or virtual), category (client or internal),
status and notes. **Nothing is dropped.** Every anomaly becomes a `DataIssue`
(severity `info`, `warning` or `error`) attached to its record and shown in the UI.

### 3.3 De-duplicate within each source
Two records from the same source are treated as duplicates when they fall on the
same date, start within `DUPLICATE_WINDOW_MINUTES` of each other, and share the
same client (the same external attendee or the same CRM client name). Duplicates
are clustered with union-find, so A~B~C forms a single group.

### 3.4 Match across sources
Each CRM group is scored against each Calendar group **on the same date**, using
weighted signals:

| Signal   | Weight | How it is computed                                                          |
| -------- | -----: | --------------------------------------------------------------------------- |
| time     |   0.35 | `1 − Δminutes / MATCH_TIME_WINDOW_MINUTES`, floored at 0                      |
| client   |   0.30 | 1.0 if the CRM client's `first.last` handle is an attendee email; 0.6 if the company name appears in the title or attendee domain |
| title    |   0.15 | Jaccard similarity of tokens, with stop words removed                       |
| owner    |   0.10 | the relationship owner is the organizer or an attendee                      |
| location |   0.10 | token containment                                                           |

A signal that cannot be computed (for example, the CRM time is missing, or both
sides are internal meetings with no client) is **left out, and the remaining
weights are re-normalized**. Missing data therefore neither helps nor hurts a
match. At least one of *time* or *client* must be available. Pairs at or above
`MATCH_THRESHOLD` (0.55) are assigned greedily, highest score first, one-to-one.
Each match exposes its score and per-signal breakdown in the API and UI.

### 3.5 Merge
For each field the merger records the CRM value, the Calendar value, the chosen
value, **which source it came from**, and a status:

| Status          | Meaning                                                                        |
| --------------- | ------------------------------------------------------------------------------ |
| `match`         | Both sources agree (with tolerance: times within 15 min, locations by containment) |
| `conflict`      | They disagree on a fact that matters: date, start time, mode, location, status |
| `variant`       | They are worded differently but that is expected (title, notes, owner format)  |
| `crm_only` / `calendar_only` | Only one source has a value (a gap filled from the other)          |
| `missing`       | Neither source has a value                                                     |

**Source precedence:** the Calendar wins for scheduling fields (`start_time`,
`end_time`, `location`, `attendees`), because it is what people actually join from.
The CRM wins for business fields (client, company, owner, status, mode, notes),
because it is the system of record for the relationship. The precedence list is
configurable (`CALENDAR_PRIORITY_FIELDS`), and the losing value is always shown
next to the winning one.

---

## 4. Key decisions: how each data problem is handled

| Problem in the data | Example | Decision |
| --- | --- | --- |
| No shared ID | — | Probabilistic matching on time, client, title, owner and location; explainable score per match. |
| Meeting in one source only | CRM-1003, CRM-1010, CRM-1020; CAL-A3, A11, A18, A19 | Kept as single-source meetings and labelled *CRM only* / *Calendar only*. |
| Timestamps don't match exactly | CRM-1016 13:00 vs CAL-A17 15:00 | Still matched (strong client + owner + location evidence); **start time flagged as a conflict**. |
| Mixed timezone formats | CAL-A4 `19:00:00Z` while all others are naive | Naive times are read as `SOURCE_TIMEZONE` (America/New_York); UTC values are converted. 19:00Z → 15:00 EDT (DST began 9 Mar 2025), against the CRM's 14:00, so it is **flagged rather than hidden**. If the CRM meant EST this is a data error upstream; the UI shows both values so a human can decide. |
| Field conflicts | CRM-1002 *In-Person, NYC Office* vs CAL-A2 *Zoom* | Location and meeting mode flagged as conflicts; the Calendar value is shown as unified, with the CRM value beside it. |
| Status conflict | CRM-1009 *Cancelled* vs CAL-A10 *confirmed* | Flagged. The CRM status wins (system of record); the calendar invite was probably never cancelled. |
| Duplicate inside one source | CAL-A5 and CAL-A6, both Pinnacle on 17 Mar, overlapping times, same client | Grouped. The member that best matches the CRM becomes primary; the other is attached as a *suspected duplicate* (never deleted) and both get a warning. |
| Recurring instances | CAL-A3 / CAL-A18 *Weekly Team Sync* | Different dates, so **not** duplicates; each instance is kept and marked recurring. |
| Malformed date | CRM-1008 `03-15/2025` | Parsed with fallback formats (`CRM_DATE_FORMATS`), recorded as a warning, and still matched to CAL-A9. Unparseable dates become errors and the record stays unmatched. |
| Missing time | CRM-1007 `meeting_time: null` | Matched on the other signals; the start time is filled from the Calendar (`calendar_only`). |
| Invalid emails | CAL-A16 `raj.patel[at]atlasvc.com`, CAL-A20 `external-guests` | Reported as warnings and excluded from matching. Not auto-repaired: guessing at identities is worse than surfacing them. |
| Missing or empty fields | CAL-A11: no attendees, location or description; end time without seconds | Each reported (`info` / `warning`); the record is kept. |
| Placeholder client | CRM-1017 `client_name: "Multiple"` | Flagged and ignored for name matching; company and title still match it to CAL-A20. |

**Result on the provided data:** 42 records → 24 meetings (17 matched,
3 CRM-only, 4 Calendar-only); 4 meetings with conflicts; 1 duplicate group;
14 data-quality findings.

---

## 5. API

Base path: `/api` (`API_PREFIX`). OpenAPI schema at `/api/openapi.json`.

| Method | Path                  | Description |
| ------ | --------------------- | ----------- |
| GET    | `/health`             | Liveness, whether data is loaded, last sync time and error |
| GET    | `/summary`            | Counts: matched / single-source / conflicts / duplicates / issues by severity |
| GET    | `/meetings`           | Paginated unified list. Query: `page` (default 1), `page_size` (default `DEFAULT_PAGE_SIZE`, capped at `MAX_PAGE_SIZE`), `source=all\|both\|crm_only\|calendar_only`, `category=client\|internal`, `conflicts_only=true`, `search=`. Returns `total`, `page`, `page_size`, `total_pages`, `items` |
| GET    | `/meetings/{id}`      | One meeting: per-field provenance, match breakdown, raw source records, issues |
| GET    | `/issues`             | All data-quality findings. Query: `severity`, `source` |
| POST   | `/sync`               | Re-ingest both files and rebuild the view |

Meeting IDs are deterministic (a hash of the contributing source record IDs), so
they stay stable across syncs and restarts.

Status codes: `404` unknown meeting, `422` invalid query parameter, `502` a sync
failed to read a source, `503` no successful sync yet.

---

## 6. Configuration

Nothing is hard-coded: paths, timezone, internal email domain, accepted date
formats, matching weights and thresholds, duplicate window, conflict tolerances,
field precedence and keyword lists are all environment variables. See:

* [`backend/.env.example`](backend/.env.example): every backend setting with its default
* [`frontend/.env.example`](frontend/.env.example): `NEXT_PUBLIC_APP_NAME`,
  `NEXT_PUBLIC_API_BASE_PATH`, `NEXT_PUBLIC_SEARCH_DEBOUNCE_MS`, `BACKEND_API_URL`

`.env` and `.env.local` are git-ignored; only the examples are committed.

---

## 7. Quality

* **Backend:** PEP 8 (flake8, 79-column limit), type hints throughout, layered
  modules (load → normalize → match → merge → serve), and pure functions in the
  pipeline so each stage can be tested on its own.
* **Frontend:** strict TypeScript, ESLint (`eslint-config-next`), typed API client,
  requests cancelled with `AbortController` when filters change, debounced
  search, server-side pagination (page size options from
  `NEXT_PUBLIC_PAGE_SIZE_OPTIONS`), a scrollable table with a sticky header, and
  accessible table rows (keyboard selectable, `aria-busy`).
* **Tests:** `npm test` runs 43 backend tests covering every data case in
  section 4, plus the API contract (filters, 404/422/502/503, sync), followed by
  all linters and the type check.

---

## 8. Assumptions and limitations

* Naive timestamps in both sources are in one business timezone
  (`SOURCE_TIMEZONE`). Real calendar APIs return explicit offsets; that would
  remove the ambiguity behind the CAL-A4 conflict.
* Matching requires the **same calendar date**. A meeting moved to another day in
  only one system will appear as two single-source meetings, which is the safer
  failure because nothing gets wrongly merged.
* Client-to-attendee matching assumes `first.last@domain` addresses, which holds
  for this data. Real data would need a contact directory.
* State is in memory, which suits two small files. It is not designed for large
  volumes or multiple backend instances.

## 9. What I would do with more time

* Persist snapshots (SQLite/Postgres) with sync history, so changes between syncs can be compared.
* Let a user resolve a conflict or confirm or reject a match in the UI, and store that override.
* Replace greedy assignment with optimal assignment (Hungarian algorithm) and
  calibrate weights against labelled matches.
* Pull from real APIs with incremental sync, retries and backoff instead of files.
* Frontend component tests (Vitest + Testing Library) and a Playwright smoke test;
  CI pipeline; Dockerfiles with `docker compose up` as an alternative single command.
* Authentication, and cursor-based pagination once data lives in a database.

---

## 10. Time spent

**Time spent:** _fill in the actual hours before submitting_

## 11. AI usage

AI assistance (Claude) was used for planning, implementation and review. The
data analysis, decisions and iterations are documented in
[`docs/AI_COLLABORATION.md`](docs/AI_COLLABORATION.md).
