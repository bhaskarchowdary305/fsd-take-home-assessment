# AI Collaboration Log

This project was built with an AI coding assistant (Claude). This document
records how the work was planned, what was decided and why, and where the
direction changed along the way.

## 1. Brief and constraints

Requirements taken from `problem_statement.md`, plus my own standards:

* Ingest both files, reconcile them, serve them through a REST API and a web UI,
  and show where data came from and where sources conflict.
* Start with a single command; detailed README; document the AI collaboration.
* My additional standards: PEP 8 for Python, **no hard-coded configuration**
  (everything through environment variables with an `.env.example`), a proper
  `.gitignore`, a clean frontend–backend contract, and production-quality structure.

## 2. Data analysis (before writing code)

Both files were read record by record, and every pair across them was
classified by hand. This produced the expected answer the code is tested against:

| CRM | Calendar | Observation |
| --- | --- | --- |
| 1001 | A1 | Clean match |
| 1002 | A2 | **Conflict:** In-Person/NYC vs Zoom |
| 1003 | — | CRM only |
| 1004 | A4 | A4 uses `Z` (UTC) while all other records are naive: **timezone trap** |
| 1005 | A5 + A6 | **Duplicate inside the calendar** (same client, overlapping time) |
| 1006 | A7 | Internal meeting, matched on time, location and owner |
| 1007 | A8 | CRM time is null |
| 1008 | A9 | **Malformed date** `03-15/2025` |
| 1009 | A10 | CRM *Cancelled* vs Calendar *confirmed* |
| 1010, 1020 | — | CRM only |
| 1011–1015, 1017–1019 | A12–A16, A20–A22 | Matches with differing titles and locations |
| 1016 | A17 | **2-hour time difference** |
| — | A3, A18 | Recurring instances: must *not* be treated as duplicates |
| — | A11 | Missing location, description and attendees; end time without seconds |
| — | A16, A20 | Invalid attendee emails (`[at]`, `external-guests`) |

## 3. Design options considered

**Matching strategy**
* *Exact key (date + time + client):* rejected. It breaks on the time
  mismatches and the missing CRM time.
* *Fuzzy title matching only:* rejected. Titles differ a lot
  ("Quarterly Business Review" vs "QBR - Q1 Wrap").
* **Chosen: weighted multi-signal score** (time, client, title, owner, location),
  restricted to the same date, with weights re-normalized when a signal is
  unavailable. It explains itself (the breakdown is shown in the UI) and is
  tunable through the environment.

**Duplicates:** delete vs keep. **Kept and attached** as "suspected duplicate",
because silently deleting upstream data is not reversible and hides the problem
from the user.

**Conflicts:** pick a winner silently vs show both. **Show both:** the unified
value comes from a configurable precedence rule (Calendar for scheduling, CRM for
business facts), and the other value is always visible. A distinction between
*conflict* and *variant* stops expected wording differences (titles, notes) from
burying real conflicts.

**Malformed data:** reject vs repair vs report. **Repair only when unambiguous**
(a date format from an allow-list), **report everything**, and never guess at
identities (an email with `[at]` is reported, not rewritten).

## 4. Iterations and course corrections

1. **First cut:** a FastAPI backend that also served a static HTML/JS page.
   The pipeline was checked against the table in section 2 before any UI work:
   all 17 expected matches, the A5/A6 duplicate and the four conflicts came out
   right on the first run.
2. **Direction change (mine):** a plain HTML page did not show frontend
   engineering skill. The frontend was rebuilt as a **Next.js + TypeScript**
   application, and the repository was split into `backend/` and `frontend/`.
3. **Frontend–backend contract:** rather than putting the backend URL into
   client code, Next.js rewrites `/api/*` to `BACKEND_API_URL`. The browser
   only knows a relative path, and CORS is unnecessary unless the two are
   deployed on different origins (then `CORS_ORIGINS` is used).
4. **Single command:** `npm start` runs a dependency-free Node launcher that
   creates the Python venv, installs dependencies only when the requirements
   file hash changes, creates env files from the examples, and supervises both
   processes.
5. **Clean-up found during verification:**
   * duplicated name-to-email-handle logic was consolidated into one helper;
   * a `virtual` keyword (`call`) was removed after realising substring matching could misclassify locations;
   * an unused setting was deleted rather than left as dead configuration;
   * `httpx` was replaced with `httpx2` after a Starlette deprecation warning;
   * the launcher stopped spawning `npm` through a shell, fixing a Node security deprecation warning;
   * the scaffold's `.gitignore` ignored `.env*`, which would have hidden `.env.example`. It was consolidated into one root `.gitignore` with an explicit exception.

## 5. Verification performed

* `npm test`: 43 pytest cases, flake8, ESLint and `tsc --noEmit`, all passing.
* `next build`: production build succeeds.
* End-to-end check through the Next.js proxy: `/api/health`, `/api/summary`,
  `/api/meetings?conflicts_only=true` (the 4 expected meetings), a meeting
  detail with per-field provenance, and `POST /api/sync`.

## 6. Where human judgement was applied

* Deciding the Calendar is authoritative for logistics and the CRM for business
  status.
* Treating CAL-A4's one-hour gap as a conflict to surface rather than "fixing"
  it by assuming EST. Hiding ambiguity felt worse than showing it.
* Choosing not to auto-repair malformed emails.
* Choosing the stack (Python backend for PEP 8, Next.js frontend) and the
  repository layout.
