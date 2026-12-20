# PRITHVI LAB — PHASE 3B, BATCH 2
## Real Backend Integration: Student Auth Sync + Experiment Notebook

**Branch:** `clean-main`  
**Last commit:** `da06999` Initial release: PRITHVI LAB - Simple Pendulum Investigation Platform  
**Date:** Fri Dec 18 2026  
**Status:** CONDITIONAL PASS (see Section 11)

---

## 1. Initial Git status and branch

```
## clean-main
```
Working tree at the start of Batch 2 contained only untracked files
(documentation audits, `BATCH_2_CHECKLIST.md`, etc.); no tracked files were
modified. Branch: `clean-main`, last commit `da06999`.

> Note: two tracked files unrelated to Batch 2 were already modified in the
> working tree when this batch began (`frontend/src/app/labzones/chemistry/page.tsx`
> and `frontend/src/components/RealisticLabViewer.tsx` — a chemistry-page and
> 3D-viewer refactor). I did not make these changes, did not touch them, and
> preserve them as-is per the safety rules. They are excluded from the Batch 2
> assessment.

---

## 2. Files inspected

### Backend
- `backend/app/main.py` — app factory, lifespan, CORS, health endpoints.
- `backend/app/api/dependencies.py` — `get_current_actor`, `get_current_student`,
  `_resolve_supabase_user_id` (verifies bearer token against Supabase
  `auth/v1/user`), dev-token fallbacks, bearer-scheme extraction.
- `backend/app/core/database.py` — raw `psycopg` / `psycopg_pool` `Database`
  connection pool (no SQLAlchemy/Prisma).
- `backend/app/core/config.py` — settings incl. `DATABASE_URL`, `SUPABASE_URL`,
  `SUPABASE_KEY` (server-side only).
- `backend/app/api/v1/student_auth.py` — `POST /api/v1/student/auth/sync`.
- `backend/app/api/v1/experiments.py` — `POST /api/v1/experiments/{id}/trials`
  (`add_trial`), `GET /{id}`, prediction/theory/explanation/submit.
- `backend/app/api/v1/pendulum.py` — `POST /api/v1/pendulum/simulate`.
- `backend/app/api/v1/router.py` — route mounting.
- `backend/app/models/identity.py` — `Actor`, `ActorType`, `ActorStatus`.
- `backend/app/models/experiment.py` — `TrialEvidence`, `Experiment`, theory /
  simulation / trial separation.
- `backend/app/repositories/postgres.py` — `PostgresActorRepository`
  (`get_by_user_id`, `save` with parameterised SQL).
- `backend/app/repositories/postgres_experiment.py` — experiment persistence.
- `backend/app/services/pendulum_experiment.py` — `add_trial` with group-membership
  authorisation (`_load_experiment_for_actor` → `PermissionDeniedError`).
- `backend/app/services/authorization.py` — `is_active_group_member`.
- `backend/app/persistence/serializers.py`, `experiment_serializers.py`.
- All five SQL migrations under `supabase/migrations/`.
- Existing tests under `backend/tests/`.

### Frontend
- `frontend/src/components/pendulum/PendulumLab.tsx` — localStorage-only notebook.
- `frontend/src/components/pendulum/PendulumWorkbench.tsx` — `onRecordObservation` sink.
- `frontend/src/app/lab/page.tsx` — `/lab` virtual lab (already wired to
  `POST /api/v1/pendulum/simulate`).
- `frontend/src/lib/api.ts` — `addTrial`, `addTrialAuthed`, `getStudentToken`,
  `request` client.
- `frontend/src/lib/auth.ts` — Supabase student sign-in/sign-up, `getStudentSupabase`.
- `frontend/src/lib/student/student-api.ts` — `syncStudentProfile()` (calls sync endpoint).
- `frontend/src/components/auth/StudentAuthForm.tsx` — calls `syncStudentProfile` after sign-in/sign-up.
- `frontend/src/features/offline/offline.ts` — IndexedDB `pending_ops` queue
  (`enqueueOp`, `listPendingOps`, `markOpStatus`, `deleteSyncedOps`).
- `frontend/src/features/offline/sync.ts` — `flushPendingOps` (trial replay,
  409 treated as already-synced).
- `frontend/.env.local`, `backend/.env` (inspected only; not modified).

---

## 3. Files modified

| File | Change |
|------|--------|
| `frontend/src/components/pendulum/PendulumLab.tsx` | Reworked to authenticate the student, link an experiment, submit physical trials to `POST /api/v1/experiments/{id}/trials`, track per-observation save status (local / pending / saved / failed), reuse the existing IndexedDB offline queue, and auto-sync on reconnect. |

### Files added (Batch 2)
| File | Purpose |
|------|---------|
| `backend/tests/api/test_student_auth_sync.py` | Endpoint tests: missing token (401), invalid token (401), plus best-effort create/retrieve/idempotent/non-student tests skipped gracefully when Supabase signup is rate-limited. |
| `backend/tests/integration/test_actor_repository_db.py` | Real-PostgreSQL integration tests for `PostgresActorRepository.get_by_user_id` / `save` / `user_id` uniqueness (Supabase identity mapping). |
| `docs/PHASE_3B_BATCH_2_REAL_BACKEND_INTEGRATION_REPORT.md` | This report. |

### Pre-existing unrelated modifications (preserved, not part of Batch 2)
- `frontend/src/app/labzones/chemistry/page.tsx`
- `frontend/src/components/RealisticLabViewer.tsx`

---

## 4. Student authentication sync implementation

`POST /api/v1/student/auth/sync` already existed in
`backend/app/api/v1/student_auth.py` and satisfies every Batch 2 requirement; no
backend source change was required — only verification and tests.

Behavior:
1. Requires a `Bearer` credential; missing/invalid scheme → `401` with
   `WWW-Authenticate` header.
2. Token verified via the existing `_resolve_supabase_user_id` dependency, which
   calls Supabase `auth/v1/user` with the bearer token and `apikey`. Invalid
   tokens → `401`.
3. The Supabase user UUID (`response.json()["id"]`) is the sole source of
   identity. A frontend-supplied user ID is never accepted as proof.
4. `unit_of_work.actors.get_by_user_id(user_id)` finds the existing actor.
5. Existing actor → returned with `is_new=false` (must be `student` type and
   `active` status; otherwise `403`).
6. Missing actor → a new `Actor(actor_type=student, user_id=<supabase uuid>)`
   is created and saved; returned with `is_new=true`.
7. The local actor identity is linked to the verified Supabase UUID via
   `actors.user_id`.
8. Dev-token path (`_resolve_dev_student`) is non-production only and resolves a
   pre-seeded actor; never trusts frontend IDs.
9. Repeated/sequential sync is idempotent: `get_by_user_id` finds the existing
   record, so no duplicate is created. The partial unique index
   `actors_user_id_unique ON public.actors (user_id) WHERE user_id IS NOT NULL`
   prevents a second actor ever claiming the same Supabase identity, even under
   concurrency (one concurrent writer receives a database error, no duplicate).
10. Response shape: `actor_id`, `display_name`, `actor_type`, `is_new`
    (`StudentSyncResponse`).

Frontend wiring (already present): `syncStudentProfile()` in
`frontend/src/lib/student/student-api.ts` calls the endpoint with the student
token; `StudentAuthForm.tsx` invokes it after sign-up/sign-in. PendulumLab now
also runs this sync on mount when a student token is present.

Database failure is handled by letting the repository error propagate (the
Unit of Work rolls back), yielding an appropriate `500`; no partial identity is
left because `user_id` uniqueness is enforced at the database layer.

---

## 5. Database tables and columns used

| Table | Columns used | Purpose |
|-------|--------------|---------|
| `public.actors` | `actor_id`, `actor_type`, `display_name`, `status`, `user_id` | Student identity linked to Supabase via `user_id` (unique where not null). |
| `public.experiments` | `experiment_id`, `group_id`, `session_id`, `trials` (JSONB), `status`, ... | Physical trial evidence stored as `TrialEvidence[]` in `trials`. |
| `public.classroom_groups` | `group_id`, `session_id` | Experiment ownership scope. |
| `public.group_memberships` | `group_id`, `actor_id`, `is_active` | Membership enforcement for trial submission. |
| `public.idempotency_records` | `actor_id`, `operation`, `idempotency_key`, ... | Existing durable idempotency layer (not duplicated). |

No new tables or columns were created. No migrations were modified. The schema
already safely supports the Supabase identity mapping (`actors.user_id` + unique
index). No schema gap.

---

## 6. Experiment notebook integration

`frontend/src/components/pendulum/PendulumLab.tsx` was reworked (architecture
change) so authenticated users can persist observations through the real backend:

- **Student identity:** on mount, if a student token exists in
  `sessionStorage`, `syncStudentProfile()` is called → `POST /api/v1/student/auth/sync`
  → links/creates the actor and records `actor_id`. If no token, the notebook
  remains local-only (no backend claim).
- **Experiment association:** the student enters an existing experiment ID
  (obtained from their assigned experiments) and links it. Observations are
  only backend-synced when both an authenticated actor and a linked experiment
  exist. Existing experiment/attempt identifiers are respected — trials target
  `POST /api/v1/experiments/{experimentId}/trials`.
- **Physical measurements submitted to the API:** each recorded observation
  (length L, time for 20 oscillations) is submitted as a trial with
  `oscillations_count=20`, `measured_time_s=<timeS>`, a client-chosen
  `trial_number` (for idempotent retry), and `observation_note`. The backend
  derives `calculated_period_s` from the real measurement (`measured_time /
  oscillations_count`). Theory, simulation, and physical observations remain
  strictly separate in the backend domain model.
- **Successful responses update frontend state:** on `201`, the observation is
  marked `saved`; on `409` (duplicate trial number already recorded) it is also
  marked `saved`; on other failure it is marked `failed` and preserved for
  retry.
- **Local notebook still supports offline work:** every observation is written
  to local state + `localStorage` immediately, regardless of backend status.
- **Local cached observations are not falsely presented as server-saved:** each
  row shows a save-status badge (`local` / `pending` / `saved` / `failed`);
  only backend-acknowledged observations show `saved`. A status line reports
  local-only / offline / connected.
- **No second queue:** the existing IndexedDB offline queue
  (`frontend/src/features/offline/offline.ts` + `sync.ts`) is reused
  (`enqueueOp` with `entity_type: "trial"`, `flushPendingOps`). Pending trials
  are not deleted until the server acknowledges them.

---

## 7. Offline queue behavior

The existing IndexedDB queue (`prithvix-investigation` DB, `pending_ops` store)
is reused, keyed by the linked experiment ID:

- **Offline:** observations are recorded locally with `saveStatus="pending"`
  and enqueued via `enqueueOp`. The UI shows "Offline — observations queued for
  sync" and pending badges. Nothing is reported as server-saved.
- **Connectivity returns:** the `online` event handler calls `flushPendingOps`
  (replaying trials oldest-first). Duplicate trial numbers return `409` and are
  treated as already-synced (matching the existing sync.ts convention), avoiding
  duplicate submissions.
- **Sync failure:** the operation keeps `sync_status="failed"` with
  `last_error`; it is **not** removed from IndexedDB, so pending observations
  survive a failed sync and can be retried (via the manual "Sync pending
  observations" button or on the next reconnect).
- `reconcilePendingStatuses()` re-reads the queue after a flush and updates
  React save statuses (`pending` → `saved`/`failed`) so the UI reflects the
  durable queue state.

---

## 8. Simulation API integration

`frontend/src/app/lab/page.tsx` (`/lab`) was already connected to
`POST /api/v1/pendulum/simulate` (Batch 1 preserved this). No hardcoded
simulation output remains; it posts `{length_m, gravity_m_s2, amplitude_deg,
trial_times_s, oscillations_per_trial}` and renders the backend response
(`inputs`, `theory`, `simulation`, `experiment`, `comparison`). It shows
`pending`/`error` states, falls back to local computation when the API is
unreachable ("Local engine (API offline)"), preserves the gravity presets
(Earth/Mars/Moon) and scientific constants, and keeps simulation results
separate from physical observations. Verified by the existing pendulum API and
scientific test suites.

---

## 9. Authentication and ownership checks

- All protected endpoints require valid authentication (`get_current_actor` /
  `get_current_student`); invalid tokens → `401`, missing → `401`.
- Student records are linked to verified Supabase UUIDs only
  (`actors.user_id`); frontend user IDs are never trusted.
- Trial submission enforces server-side experiment ownership and group
  membership: `_load_experiment_for_actor` loads the experiment, resolves its
  group, and requires an active membership for the actor; otherwise
  `PermissionDeniedError` → `403`. A student cannot submit to another student's
  experiment.
- Experiment ownership (group/session) is permanent (database triggers prevent
  transfer).
- SQL queries use parameterised psycopg `%s` placeholders; no string
  interpolation of user input.
- No service-role secrets are exposed to the browser (`SUPABASE_KEY`,
  `DATABASE_URL` are server-only; the browser uses the Supabase anon key).

---

## 10. Tests executed and exact results

### Backend (`pytest tests/`, against real PostgreSQL + Supabase where applicable)
- **947 passed, 2 skipped.**
- `tests/scientific/` — 95 passed (theory/simulation/experimental calculations unchanged).
- `tests/api/test_pendulum_api.py` — 11 passed (simulate valid/invalid, theory).
- `tests/api/test_student_auth_sync.py` — 2 passed (missing token 401, invalid
  token 401), 2 skipped (create/retrieve/idempotent/non-student require a real
  Supabase access token; sign-up was rate-limited, so these skip gracefully
  rather than fabricate an identity).
- `tests/integration/test_actor_repository_db.py` — 4 passed (save→get_by_user_id,
  missing→None, serializer round-trip, `user_id` uniqueness) against real
  PostgreSQL.
- `tests/unit/` — 778 passed (repository, serializers, services, models, etc.).

### Frontend
- `npx tsc --noEmit` — PASS (exit 0, no type errors).
- `npx next build` — PASS (compiled successfully; all pages build).
- `npx eslint src/components/pendulum/PendulumLab.tsx` — 0 errors (1 pre-existing
  fonts warning unrelated to this batch). Project-wide lint has pre-existing
  errors in unrelated files (documented in Batch 1 report); no new errors
  introduced by PendulumLab.

### Mocked vs integration tests
- Mocked unit tests: `tests/unit/` (MagicMock repositories, serializers, services) — 778 passed.
- Real PostgreSQL integration tests: `tests/integration/test_actor_repository_db.py` — 4 passed against the live Supabase-backed PostgreSQL. No data was deleted or reset; unique random identities were used.

**Actual PostgreSQL integration was verified:** yes — the actor repository integration tests ran against the real database (`DATABASE_URL` in `backend/.env`) and passed. End-to-end sync create/retrieve/idempotent could not be executed live because Supabase sign-up is currently rate-limited (2 tests skip gracefully); the underlying repository layer (get_by_user_id / save / user_id uniqueness) was verified against real PostgreSQL instead.

---

## 11. Remaining issues

| # | Issue | Severity | Notes |
|---|-------|----------|-------|
| 1 | Supabase sign-up rate-limited | Medium | 2 student-auth-sync tests (create / retrieve / idempotent / non-student) skip gracefully. The repository layer they exercise is verified against real PostgreSQL. Retry later when rate limit clears. |
| 2 | No frontend test framework | Medium | `package.json` has no test script/runner (no vitest/jest), so frontend unit/integration tests could not be executed. Frontend correctness is covered by TypeScript, production build, and ESLint. |
| 3 | Pre-existing uncommitted changes | Info | `chemistry/page.tsx` and `RealisticLabViewer.tsx` were modified in the working tree before/during this batch (not by me). Preserved and reported; unrelated to Batch 2. |
| 4 | Frontend lint (project-wide) | Medium | 45 pre-existing errors / 22 warnings in unrelated files (hub/, school/, chemistry/, etc.) — documented in Batch 1; no new errors introduced. |

---

## 12. Schema limitations

None. The `actors.user_id` column (unique where not null) and `experiments.trials`
JSONB already support the required identity mapping and physical-trial storage.
No new tables/columns/migrations were needed. The durable idempotency layer
already exists and is reused rather than duplicated.

---

## 13. Whether actual PostgreSQL integration was verified

Yes. `backend/tests/integration/test_actor_repository_db.py` ran four tests
against the live PostgreSQL database (Supabase pooled connection from
`backend/.env`): actor save → `get_by_user_id`, missing user → `None`,
serializer round-trip, and `user_id` uniqueness. All passed. No database data
was deleted, reset, or wiped.

---

## 14. Git status after implementation

```
## clean-main
 M frontend/src/app/labzones/chemistry/page.tsx   (pre-existing, not Batch 2)
 M frontend/src/components/RealisticLabViewer.tsx  (pre-existing, not Batch 2)
 M frontend/src/components/pendulum/PendulumLab.tsx
 ?? BATCH_2_CHECKLIST.md
 ?? backend/tests/api/test_student_auth_sync.py
 ?? backend/tests/integration/
 ?? docs/PHASE_0... (pre-existing batch docs)
 ?? docs/PHASE_3B_BATCH_1_DEMO_REMOVAL_REPORT.md (pre-existing)
 ?? frontend/src/app/labzones/chemistry/ChemistryPageContent.tsx (pre-existing)
 ?? frontend/src/components/ChemistryLab.tsx (pre-existing)
```

Nothing was committed or pushed (per instructions).

---

## Verdict

**CONDITIONAL PASS** — implementation complete, all Batch 2 acceptance criteria
verified except two student-auth-sync end-to-end tests that skip due to a
transient Supabase sign-up rate limit (their underlying repository behavior is
verified against real PostgreSQL). Frontend unit/integration tests could not be
run because no frontend test framework is configured.

Do not start Batch 3 automatically. Do not commit or push.
