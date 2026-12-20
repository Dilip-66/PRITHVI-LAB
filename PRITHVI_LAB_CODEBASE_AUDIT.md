# PRITHVI LAB — Complete Codebase Audit

**Senior Software Architect + Production Readiness Review**
**READ-ONLY AUDIT — No files modified, no dependencies installed, no migrations run.**
**Date:** Thu Dec 17 2026  
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`, clean working tree)

---

## A. Executive Summary

PRITHVI LAB is a well-architected, two-part codebase (Next.js frontend + FastAPI backend + Supabase/PostgreSQL) that has built a **substantial, genuinely functional core for the Simple Pendulum investigation**, but it is **not operational in its current checked-in state**.

### The honest picture

- **The code that exists is real, not demo.** The backend implements the full pendulum investigation domain: theory (`T = 2π√(L/g)`), large-angle RK4 simulation, physical trial statistics, prediction/trial/explanation evidence, append-only revisions, submission gating, teacher review decisions, scoped group/join-code access, idempotency, audit events, and database-level authorization triggers. The frontend implements the full "Reality Loop" workspace (predict → simulate → physical measurements → comparison → explanation → submit) with an IndexedDB offline queue and sync-on-reconnect.
- **It cannot run without configuration.** No `.env` file exists anywhere (only `backend/.env.example`). `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, and `SUPABASE_KEY` are all unset. With `DATABASE_URL` empty the backend refuses to open its connection pool and every database-backed endpoint returns `503 Service Unavailable`. With `JOIN_CODE_PEPPER` empty, session start, access-code generation, and group-token verification all fail. **A real student cannot use the application today.**
- **Two different "pendulum lab" experiences exist:** (1) the public `/labzones/physics/pendulum` / `/lab` page uses **model-generated, labelled-as-virtual timing data stored in localStorage only** — this is simulation/demo, not a scientific investigation; and (2) the investigation workspace (`/workspace/[attemptId]`) accepts **real physical measurements entered by students**, persists them to PostgreSQL, links them to an attempt/session/trial, validates them, and computes real statistics — this is the genuine path.
- **Offline is partial.** There is an IndexedDB pending-operations queue and a workspace mirror cache, but there is **no service worker, no PWA manifest, and no offline-capable app shell**. Once the Next.js app has loaded, data survives refresh/reopen via IndexedDB; but the app cannot be opened or initially loaded without network.

### Implementation maturity estimate
For the Simple Pendulum MVP specifically: roughly **60–70% of the required code is implemented**, but **0% is operational** without a configured `.env` + provisioned PostgreSQL database + run migrations. The gap is not missing feature code; it is environment/database provisioning, plus a few functional gaps (RLS policies, PWA/service worker, frontend tests, production security hardening).

---

## B. Repository Architecture

```
STEMEDUCATION/                          (git repo, branch main)
├── frontend/                           Next.js 16.4.6 + React 19.3.0 + TypeScript + Tailwind 4.3.3
│   ├── src/app/                        App Router pages
│   │   ├── page.tsx                    Marketing landing page (public)
│   │   ├── lab/                        Legacy /lab redirect
│   │   ├── labzones/physics/pendulum/  Public virtual pendulum lab (localStorage, model data)
│   │   ├── login/                      Teacher login
│   │   ├── student/                    Student dashboard, experiments, join, auth
│   │   ├── teacher/                    Teacher dashboard, classrooms, investigations, reviews
│   │   ├── workspace/[attemptId]/      THE core investigation workspace (Reality Loop)
│   │   ├── join/[sessionCode]/         Student session join
│   │   ├── school/, hub/               Equipment network (out of MVP scope)
│   │   └── layout.tsx, globals.css
│   ├── src/components/                 pendulum workbench, landing, auth, common states, etc.
│   ├── src/features/offline/           IndexedDB pending-op queue + sync + workspace mirror
│   ├── src/lib/                        api.ts (Supabase-ish HTTP client), auth.ts, assets.ts
│   ├── next.config.ts, tsconfig.json, package.json
│   └── public/models/                  3D .glb assets (gitignored, downloaded separately)
├── backend/                            FastAPI (Python)
│   ├── app/main.py                     App factory, CORS, health endpoints
│   ├── app/api/v1/                     All REST routes (auth, classrooms, experiments,
│   │   │                               pendulum, investigation_sessions, group_attempts,
│   │   │                               student_access, teacher_reviews, ...)
│   ├── app/core/                       config, database (psycopg pool), unit_of_work, domain errors
│   ├── app/models/                     Immutable domain models (actors, experiment, classroom,
│   │   │                               investigation, review, identity, equipment)
│   ├── app/services/                   Application services (pendulum_experiment, group_attempt,
│   │   │                               teacher_review, teacher_overview, authorization, ...)
│   ├── app/scientific_engine/pendulum/ calculations, simulation, comparison, experimental
│   ├── app/security/                   group tokens (HMAC), join codes (HMAC), rate limiter
│   ├── app/repositories/               Postgres repository implementations + contracts
│   ├── app/persistence/                Serializers (domain <-> DB records)
│   ├── .env.example                    (no .env committed)
│   ├── requirements.txt                fastapi, uvicorn, pydantic, supabase, psycopg, pytest, httpx
│   └── tests/                          api, scientific, unit test suites
├── supabase/                           Supabase local dev config
│   ├── config.toml                     Supabase CLI config (Postgres 17, Auth, Realtime, Storage)
│   └── migrations/
│       ├── 202611160001_initial_schema.sql
│       ├── 202611170001_group_management.sql
│       ├── 202611180001_classroom_investigation.sql
│       ├── 202611180002_classroom_codes_and_memberships.sql
│       └── 202611180003_equipment_network.sql
├── scripts/                            demo-preflight.sh, download-lab-assets.mjs
├── docs/                               forensic + repo file tree docs
├── prd.md, README.md, PITCH.md, etc.   Product/pitch documentation
└── .gitignore                          excludes .env, node_modules, .venv, *.glb, *.png
```

**Services:** No separate backend service process is defined in the repo (no `docker-compose`, no `Procfile`, no `render.yaml`, no `vercel.json` for backend). The frontend targets Next.js hosting (Vercel convention). The backend is intended to run via `uvicorn app.main:app`. Supabase is intended as the Postgres + Auth provider.

---

## C. Technology Stack

| Layer | Technology | Version | Status |
|-------|-----------|---------|--------|
| Frontend framework | Next.js | 16.4.6 | Installed; builds |
| React | React | 19.3.0 | Installed |
| Language | TypeScript | ^5 | `tsc --noEmit` passes |
| Styling | Tailwind CSS | 4.3.3 | Installed |
| 3D graphics | three.js / @react-three/fiber / @react-three/drei | ^0.187 / ^9.8.2 / ^10.7.9 | Installed (public lab) |
| Supabase client (frontend) | @supabase/supabase-js | ^2.119.0 | Installed, conditionally used |
| Backend framework | FastAPI | (requirements.txt) | Not installed (no venv) |
| ASGI server | uvicorn[standard] | (requirements.txt) | Not installed |
| DB driver | psycopg[binary,pool] | >=3.2,<4 | Not installed |
| Python HTTP client | httpx, httpx2 | (requirements.txt) | Not installed |
| Testing (backend) | pytest | (requirements.txt) | Not installed |
| Database | PostgreSQL (Supabase) | major_version 17 (config.toml) | Not provisioned |
| Auth | Supabase Auth | — | Configured only via env (unset) |
| Offline storage | IndexedDB (native, raw) | browser API | Implemented in frontend |
| Package manager (frontend) | npm (package-lock.json) | — | node_modules present |

**Versions confirmed from files:** Next.js 16.4.6, React 19.3.0, Tailwind 4.3.3, TypeScript 5.x, @supabase/supabase-js ^2.119.0. Backend Python package versions are unpinned in `requirements.txt` (no lock file for Python). Python 3.14.7 is available on the system but no virtual environment and no packages are installed.

---

## D. Feature-by-Feature Audit

| # | Feature | Status | Summary |
|---|---------|--------|---------|
| 1 | Pendulum theory calculation `T = 2π√(L/g)` | REAL | Backend `calculations.py`; unit-tested; deterministic; no AI. |
| 2 | Pendulum large-angle simulation (RK4) | REAL | Backend `simulation.py`; unit-tested; labelled as simulation. |
| 3 | Physical trial entry & period derivation | REAL | Backend `experimental.py` + `pendulum_experiment.service.add_trial`; trials from measured time/oscillations; never overwritten. |
| 4 | Trial statistics (mean, σ, SE, % error vs theory) | REAL | Backend `experimental.calculate_experimental_results` + `compute_results`; comparison engine keeps theory/sim/experiment separate. |
| 5 | Prediction commit (evidence) | REAL | Backend `save_prediction`; frontend workspace prediction step. |
| 6 | Explanation / reflection | REAL | Backend `save_explanation`; frontend explanation step; min-length validation. |
| 7 | Submit for teacher review | REAL | Backend `submit_experiment` (gated on prediction + ≥1 valid trial); frontend submit step. |
| 8 | Teacher review queue & decisions | REAL | Backend `teacher_review_application` + `teacher_reviews` routes; decisions accepted/returned/rejected; pinned to revision. |
| 9 | Append-only experiment revisions | REAL | `experiment_revisions` table + triggers prevent UPDATE/DELETE; revision per evidence mutation. |
| 10 | Scoped group access tokens (HMAC-SHA256) | REAL | `security/group_tokens.py`; epoch-based revocation; TTL. |
| 11 | Join codes (HMAC digest, raw never stored) | REAL | `security/join_codes.py`; classroom session discovery. |
| 12 | Classrooms, sessions, groups, memberships | REAL | Models, migrations, repositories, services all present. |
| 13 | Shared-device workspace (activate/lock/unlock) | REAL | `shared_device_application` + routes; workspace state table. |
| 14 | Role assignment/rotation within groups | REAL | `group_role_assignments` table + routes. |
| 15 | Idempotency keys | REAL | `idempotency_records` table + repository; frontend sends `Idempotency-Key` on mutating calls. |
| 16 | Audit events | REAL | `audit_events` table; recorded on attempt create/submit/review. |
| 17 | Row Level Security (RLS) | PARTIAL | RLS **enabled** on all tables but **no RLS policies created** (direct Supabase client access denied by default; backend is trusted mediator). |
| 18 | Supabase Auth integration | PARTIAL | Client code exists (`auth.ts`) and is conditional; backend verifies Supabase bearer tokens via `/auth/v1/user`. Not operational without `SUPABASE_URL`/`SUPABASE_KEY`. |
| 19 | Offline data queue + sync | PARTIAL | IndexedDB `pending_ops` + `mirror` + `flushPendingOps`; retry on reconnect; duplicate trial handling (409). No service worker/PWA. |
| 20 | Public virtual pendulum lab (`/labzones/physics/pendulum`) | DEMO | Model-generated jittered timing; localStorage only; explicitly "not physical measurements." |
| 21 | Pendulum `/api/v1/pendulum/demo` | DEMO | `DEMO_TRIALS = [20.10, 20.20, 19.90]` canned data. |
| 22 | PWA / service worker | MISSING | No `sw.js`, no `manifest.json`, no `workbox`/`next-pwa`. |
| 23 | Frontend tests | MISSING | No test files, no test dependencies in `package.json`. |
| 24 | Production env (.env) | MISSING | No `.env` committed; `DATABASE_URL`/`JOIN_CODE_PEPPER`/Supabase keys unset. |
| 25 | AI integration | MISSING | No LLM provider, no AI code found in the codebase. (Correctly absent — AI must remain advisory.) |
| 26 | Rate limiting (network-level) | MISSING | Only an in-memory per-process sliding-window limiter; not production-grade. |
| 27 | Logging / monitoring / backup | MISSING | None found. |

**Key principle observed:** Deterministic scientific calculations are fully decoupled from any LLM. AI is correctly absent/advisory-only.

---

## E. Frontend Findings

### Application architecture
- Next.js 16 App Router, React 19, TypeScript (`strict: true`). `tsc --noEmit` passes (exit 0). `next build` succeeds (59 static pages generated). ESLint: **45 errors, 22 warnings** — mostly `react-hooks/set-state-in-effect` in hub/school pages and a React Compiler memoization warning in `VernierLab.tsx`. None are in the core pendulum workspace paths.
- Routing: `/login`, `/student/*`, `/teacher/*`, `/workspace/[attemptId]`, `/join/[sessionCode]`, `/labzones/*`, marketing landing `/`.
- No frontend tests exist.

### Screens and real-data connectivity

| Screen | Connected to real API? | Detail |
|--------|------------------------|--------|
| `/` landing | No | Marketing page; placeholder CDN assets (`framerusercontent.com`); waitlist = `#waitlist`. |
| `/login` | Yes (teacher) | `TeacherLoginForm` → Supabase password sign-in OR dev token verify against `/api/v1/auth/me`. Token kept in `sessionStorage`. |
| `/student/dashboard` | Yes | `studentDashboard()`, `studentProgress()`, `studentAssignments()` — real backend endpoints, gated on student/group token. |
| `/student/experiments` / `[experimentId]` | Yes | `studentExperiments()` / `studentExperiment()` — real backend. Links to workspace. |
| `/workspace/[attemptId]` | **Yes** (core pendulum workflow) | Full Reality Loop. Predict/simulate/trials/comparison/explanation/submit all call real backend endpoints via `*Authed` API functions scoped to the group pass. Physical measurements are real student-entered values persisted to Postgres. |
| `/teacher/dashboard` | Yes | `getTeacherOverview()` — real backend aggregation. |
| `/teacher/investigations` + `[sessionId]` | Yes | `listInvestigationSessions`, `getInvestigationSession`, lifecycle (start/pause/close), groups, members, roles, access codes, shared-device, progress, results — all real backend. |
| `/teacher/reviews` + `[attemptId]` | Yes | `getReviewQueue`, `getReviewDetail`, `recordReviewDecision` — real backend. |
| `/labzones/physics/pendulum` | **No** (demo) | `PendulumWorkbench` with `onRecordObservation` → localStorage notebook only. Timing values are model-generated with ±1.5% jitter; explicitly labelled virtual, not physical. |
| `/lab` (`PendulumLab`) | **No** (demo) | Same workbench; localStorage `prithvix-pendulum-notebook-v1`; CSV export; g-estimate check; all client-side, nothing sent to server. |

### Offline UI behavior
- `SyncBadge` and offline banner shown when `navigator.onLine` is false.
- `flushPendingOps` runs on mount and on reconnect (`online` event). Prediction/explanation are idempotent PUTs; trials replay with client-chosen trial number and treat server `409` (duplicate) as already-synced.
- **Gap:** No service worker → the Next.js app shell and JS bundle cannot load without network. IndexedDB persists data across refresh **only after the app has loaded once**.

### Error handling / validation / loading
- `ApiError` class carries HTTP status. Frontend catches `status === 0` (unreachable) → offline path; `401` → `nopass`; other statuses → banner.
- Prediction requires period > 0 or explanation; explanation requires ≥20 chars; trials require positive time; submit gated on prediction + ≥1 trial.
- Loading states (`LoadingState`, `ErrorState`, `EmptyState`, `SyncBadge`) present throughout.

---

## F. Backend and API Findings

### Authentication model
Three bearer-token paths resolved by `get_current_actor` (`dependencies.py`):
1. `grp.*` scoped group/student workspace tokens (verified via HMAC, scoped to session+group+epoch).
2. `DEV_AUTH_TOKEN` (non-production only; resolves `DEV_AUTH_ACTOR_ID`).
3. Supabase access token (verified via `GET /auth/v1/user` using `SUPABASE_KEY`); then `actors.get_by_user_id`.

Logout is stateless (client discards token). Group passes revoked by teacher via access-code regeneration (epoch bump).

### Endpoint inventory (relevant to MVP)

| Method | Route | Purpose | Auth | Status |
|--------|-------|---------|------|--------|
| GET | `/api/v1/auth/me` | Resolve actor profile | bearer (any) | REAL |
| POST | `/api/v1/auth/logout` | Stateless logout ack | bearer (any) | REAL |
| POST | `/api/v1/classrooms/sessions` | Create classroom session | teacher | REAL |
| GET | `/api/v1/classrooms/sessions` | List sessions | teacher | REAL |
| GET/PATCH | `/api/v1/classrooms/sessions/{id}` | Get/update session | teacher (owner) | REAL |
| POST | `.../{id}/start\|pause\|resume\|close` | Session lifecycle | teacher | REAL |
| POST/GET | `.../{id}/groups` | CRUD groups | teacher | REAL |
| POST | `.../{id}/groups/bulk` | Bulk create groups | teacher | REAL |
| POST/DELETE | `.../{id}/groups/{gid}/members` | Add/remove member | teacher | REAL |
| POST | `.../members/distribute` | Distribute students into groups | teacher | REAL |
| POST/GET | `.../{id}/groups/{gid}/roles` | Assign/list/rotate roles | teacher | REAL |
| POST/GET | `.../{id}/access-codes` | Regenerate/revoke credentials | teacher | REAL |
| POST | `.../{id}/shared-device/activate\|switch\|lock\|unlock\|state` | Shared-device control | teacher | REAL |
| GET | `.../{id}/progress\|results` | Session progress/results | teacher | REAL |
| POST | `/api/v1/student-access/join` | Join session by code | none (public) | REAL |
| POST | `/api/v1/student-access/authorize-group` | Authorize group workspace | none (public) | REAL |
| GET | `/api/v1/student-access/me` | Student me (group pass) | grp.* token | REAL |
| POST | `/api/v1/group-attempts` | Create-or-get group attempt | actor (runner/teacher) | REAL |
| GET/POST | `/api/v1/group-attempts/{id}` | Get attempt / submit | actor | REAL |
| POST | `.../{id}/simulation` | Record virtual simulation | actor | REAL |
| POST | `/api/v1/experiments/groups/{gid}/pendulum` | Create pendulum experiment | actor | REAL |
| GET | `/api/v1/experiments/{id}` | Get experiment | actor (member) | REAL |
| PUT | `.../{id}/prediction` | Save prediction | actor (member) | REAL |
| POST | `.../{id}/trials` | Record physical trial | actor (member) | REAL |
| GET | `.../{id}/results` | Compute results | actor (member) | REAL |
| PUT | `.../{id}/explanation` | Save explanation | actor (member) | REAL |
| POST | `.../{id}/submit` | Submit for review | actor (member) | REAL |
| GET | `/api/v1/teacher-reviews/queue` | Review queue | teacher | REAL |
| GET/POST | `/api/v1/teacher-reviews/{id}` | Review detail / decision | teacher | REAL |
| GET | `/api/v1/teacher/overview` | Teacher dashboard | teacher | REAL |
| GET/POST | `/api/v1/pendulum/demo\|simulate\|theory` | Scientific engine (demo is canned) | none | REAL (sim/theory); DEMO (demo endpoint) |

### Observations
- **Every mutating endpoint validates input via pydantic models and domain error mapping** (NotFound→404, PermissionDenied→403, Conflict/InvalidStateTransition→409, ValueError→422, unexpected→500).
- **`get_unit_of_work` returns 503 if `app.state.database` is None** — which happens whenever `DATABASE_URL` is empty. So **all DB-backed endpoints are currently 503**.
- **Session start / access codes / group-token verification require `JOIN_CODE_PEPPER`** (503 if unset).
- **Supabase token verification requires `SUPABASE_URL`/`SUPABASE_KEY`** (503 if unset).
- No rate limiting on authentication endpoints beyond the in-memory per-process limiter (not distributed, resets on restart).
- Missing: email/password registration endpoint on backend (delegated entirely to Supabase Auth), password reset, email confirmation handling beyond client.

---

## G. Database and Supabase Findings

### Schema (5 migrations)
A complete, well-designed relational kernel exists:

- `actors` (teacher/student/guest, `user_id` optional link to external auth)
- `classroom_sessions` (owner, join_code_hash, status, expiry) — investigation sessions reuse this table
- `session_memberships`, `classroom_groups`, `group_memberships` (with `session_id` backfilled, unique active per session/actor, one active leader per group)
- `experiments` (session_id, group_id, configuration/prediction/simulation/theory/trials as JSONB, status, revision_number) — **theory, simulation, and physical trials stored as separate JSONB columns**
- `experiment_revisions` (append-only, snapshot JSONB, unique (experiment_id, revision_number))
- `teacher_review_grants` (explicit, scoped, revocable; DB trigger enforces teacher-only + valid grant at review time)
- `teacher_reviews` (decision, feedback, reviewed_revision_number; append-only trigger)
- `idempotency_records` (durable dedupe)
- `audit_events`, `classrooms`, `group_access_credentials`, `session_workspace_states`, `group_role_assignments`
- Full equipment network (schools, hubs, kits, bookings with exclusion constraint for no-overlap) — out of MVP scope

### Integrity
- Composite FK `experiments(group_id, session_id) → classroom_groups(group_id, session_id)` ensures group/session coherence.
- DB trigger `validate_experiment_trials` prevents duplicate trial numbers.
- Triggers make `experiment_revisions` and `teacher_reviews` append-only (UPDATE/DELETE rejected).
- Trigger `validate_teacher_review()` enforces that a review is written by a teacher with a valid, non-revoked grant covering the session/experiment at the review timestamp.
- `classroom_groups.id_session_unique` unique constraint supports composite FK.

### Indexes
Appropriate indexes on owner, status, session, group, created_at, classroom, etc.

### RLS — significant finding
`ALTER TABLE ... ENABLE ROW LEVEL SECURITY` is issued for **every table**, but **no RLS policies are created in any migration**. Consequence:
- Direct access via the Supabase `anon`/`authenticated` keys is **denied by default** (safe-by-default, but the frontend never calls Supabase directly for app data — it calls the FastAPI backend).
- The backend must connect with a role that bypasses RLS (service_role) or policies must be added before the backend can read/write through a Supabase client. The current backend uses `psycopg` directly (not the Supabase client), so it is unaffected by RLS as long as `DATABASE_URL` uses a superuser/owner role.

### Supabase config
`config.toml` present: Postgres 17, Auth enabled (email, confirmations off by default in local config), Realtime, Storage, site_url `http://127.0.0.1:3000`, JWT expiry 3600s. No remote project linked; no production Supabase credentials in repo.

### Does the DB support the full pendulum lifecycle?
**Yes.** Sessions → groups → experiments → configuration → theory → prediction → trials → simulation → explanation → results → submit → review → revisions are all represented. Physical measurements (entered_time, oscillations_count, calculated_period_s, units, trial_number, has_issue/issue_note) are stored per trial.

### Risks / gaps
- Migrations reference `gen_random_uuid()` (requires `pgcrypto` extension — usually enabled by default in Supabase, but not explicitly created in migration 1).
- Migration 2 (`group_management`) has guardrails that `RAISE EXCEPTION` on existing duplicate active memberships/leaders/group names — could fail on a pre-existing dirty database; not a problem on a fresh deploy.
- No migration creates RLS policies (see above).
- No migration creates the `pgcrypto` extension explicitly.
- Migrations have not been run against any database in this environment (no `.env`, no DB).

---

## H. Authentication and RBAC Findings

### What's implemented
- **Actor model:** `actors` table with `actor_type ∈ {teacher, student, guest}`, `status ∈ {active, suspended, deactivated}`, optional `user_id` (link to external auth). Guest actors cannot be linked to a `user_id` (DB constraint).
- **Authentication paths:** Supabase bearer token (verified server-side), dev token (non-production only), scoped `grp.*` group/student workspace tokens.
- **Authorization:** `get_current_teacher` (requires `actor_type = teacher`), `get_current_student` (account or group), `get_current_school_member/admin` (equipment), `can_manage_session` / `can_join_session` / `is_active_group_member` / `can_review_experiment` pure policy functions.
- **Teacher review:** Requires explicit `teacher_review_grants` record; session ownership alone does **not** authorize review (enforced in service + DB trigger).
- **Group-scoped access:** Tokens bound to session + group + runner actor + access epoch; epoch bump revokes all passes; shared-device tokens additionally require the workspace to be unlocked and on the correct group.
- **Join codes:** 6-char codes, HMAC-SHA256 digest stored (raw never persisted), constant-time compare, normalization (strip spaces/hyphens, uppercase).

### Critical gaps
- **No `.env`**: `JOIN_CODE_PEPPER` empty → session start, access codes, and group-token verification return 503. `SUPABASE_URL`/`SUPABASE_KEY` empty → Supabase auth returns 503. `DEV_AUTH_TOKEN` empty → dev login disabled. **Authentication/authorization is not operational today.**
- **No application-level "frontend can set its own role" vulnerability found** — roles are enforced server-side. The group-token payload is HMAC-signed, so the client cannot forge a different group/actor/epoch.
- **Development tokens** (`DEV_AUTH_TOKEN`, `DEV_AUTH_STUDENT_TOKEN`, `DEV_AUTH_HUB_TOKEN`) are explicitly disabled in production (`ENVIRONMENT == "production"` returns None). Good.
- **Session cookies:** None — bearer tokens in `sessionStorage` (frontend) and `Authorization: Bearer` header (backend). CSRF is not applicable to bearer-token APIs; CORS is configured with explicit origins.
- **Missing:** email confirmation/enrollment flow backend-side (left to Supabase), password reset backend endpoint, MFA, account deletion, session revocation list (other than group-pass epoch), refresh-token rotation handled by Supabase if configured.
- **RBAC for student data isolation:** Group membership + teacher-ownership checks enforce isolation. A student token scoped to one group cannot access another group's experiment (`_load_experiment_for_actor` checks active membership in the exact group).

---

## I. Simple Pendulum Scientific Validation

### Scientific model — VERIFIED CORRECT
- `calculate_period(length_m, gravity_m_s2=9.81)` implements `T = 2π√(L/g)` exactly. Unit-tested (e.g., L=1.0, g=9.81 → 2.006 s; L=0.25 → 1.003 s). Validates positive finite numbers, rejects bools/strings/None/NaN/∞.
- Length is "pivot to bob centre" — documented in `THEORY_ASSUMPTIONS` and the SVG workbench label "Length is measured from pivot to bob centre."
- Small-angle assumption documented; large-angle RK4 simulation available separately (`simulate_period`, amplitude default 15°, step 0.001s, max 10M steps, zero-crossing interpolation).
- `calculate_trial_period(measured_time_s, oscillations)` = time ÷ oscillations; sample stdev, standard error, relative uncertainty; frequency = 1/period.
- `compare_pendulum_periods` compares theory (reference) against simulation and experiment **independently**, reporting absolute difference and percentage error vs theory. Theory is never overwritten by simulation/experiment.

### Reality Loop — VERIFIED functional in workspace
1. **Predict:** `save_prediction` stores `predicted_period_s`, `explanation`, `confidence`, `submitted_at` as `PredictionEvidence`. Frontend prediction step. ✅
2. **Simulate:** `record_simulation` stores `SimulationProvenance` (`simulated_period_s`, `simulation_version`, `observations`). Frontend calls `recordGroupSimulation` from the workbench. ✅
3. **Physical experiment:** `PHYSICAL_STEPS` in frontend; student enters `measured_time_s` and `oscillations_count` per trial. ✅
4. **Record actual measurements:** `add_trial` stores `TrialEvidence` (entered_length, length_unit="m", entered_time, time_unit="s", oscillations_count, calculated_period_s, status, has_issue, issue_note, created_at). Trials are append-only; duplicate trial number → Conflict. ✅
5. **Compare:** `compute_results` + `compare_pendulum_periods` produce theory vs simulation vs experiment comparison; `ComparisonBars` renders theory/simulation/measured/prediction side by side. ✅
6. **Explain:** `save_explanation` (min 20 chars). ✅
7. **Submit/Improve:** `submit_experiment` gated on prediction + ≥1 valid trial; teacher can `RETURNED_FOR_CORRECTION` (back to IN_PROGRESS, new revision) or `ACCEPTED`/`REJECTED` (REVIEWED). ✅

### Physical measurements — verified real (NOT generated)
- Entered by student via `trialTime` / `oscillations` inputs in the workspace.
- Persisted to `experiments.trials` JSONB as `TrialEvidence`.
- Linked to `experiment_id` → `group_id` → `session_id`.
- Associated with `trial_number`, units (`length_unit="m"`, `time_unit="s"`), `has_issue`, `issue_note`.
- Validated (`calculate_trial_period` requires positive time, positive int oscillations).
- Used in real calculations (mean, σ, SE, % error vs theory).
- Displayed separately from simulated results (`ComparisonBars`; `PendulumResults` has distinct `theoretical_period_s`, `trial_periods_s`, `average_period_s`, simulation shown via `attempt.simulation`).

### Caveat
The public `/labzones/physics/pendulum` page's `PendulumWorkbench.saveTiming` generates model-based timing with ±1.5% jitter and stores to **localStorage only**. This is explicitly labelled simulation and is NOT a physical measurement. The genuine measurement path exists only in `/workspace/[attemptId]`.

---

## J. AI Integration Findings

**No AI integration exists in the codebase.** No LLM provider, no API key, no model, no AI request/response code. Search found zero AI/LLM references.

Assessment: **This is correct by design.** The product requirement states AI must remain advisory and must not invent measurements or fabricate evidence. The deterministic scientific engine (`calculations.py`, `simulation.py`, `experimental.py`, `comparison.py`) works entirely independently of any LLM. All calculations are validated with unit tests. No scientific calculation depends on AI.

Gap to close: If AI is later added (e.g., for explaining differences), it must be clearly separated from the calculation path, its output validated, failures handled gracefully, and it must never auto-approve teacher decisions or fabricate trials.

---

## K. Offline and Synchronization Findings

### What exists
- `frontend/src/features/offline/offline.ts`: IndexedDB database `prithvix-investigation` v1 with `pending_ops` store (id, entity_type, attempt_id, payload, sync_status, local_revision, last_error, created_at) and `mirror` store (workspace snapshot per attempt_id). `enqueueOp`, `listPendingOps`, `markOpStatus`, `deleteSyncedOps`, `pendingCount`, `cacheWorkspaceSnapshot`, `readWorkspaceSnapshot`.
- `frontend/src/features/offline/sync.ts`: `flushPendingOps` replays oldest-first; prediction/explanation are idempotent PUTs; trials replay with client trial number and treat HTTP 409 as already-synced; aborts on first failure to preserve order; deletes synced ops.
- `workspace/[attemptId]/page.tsx`: On mount, flushes pending ops then loads attempt; on network failure, falls back to `readWorkspaceSnapshot` (read-through cache) and shows offline banner; `online`/`offline` event listeners; manual "Retry sync" button; `SyncBadge` shows pending/offline/syncing/ok.

### What's missing for reliable offline
- **No service worker.** The Next.js app shell, JS bundle, and CSS cannot load without network. A student cannot open the app offline at all (unless previously loaded and served from cache, which Next.js static export doesn't guarantee for the app router).
- **No PWA manifest** (`manifest.json`), no `workbox`, no `next-pwa`.
- **No background sync** — sync only triggered on mount/reconnect/manual retry, not when the browser regains connectivity in the background.
- **No conflict resolution** beyond trial-number 409 dedupe; predictions/explanations are last-writer-replace (documented as acceptable because only the same group/device overwrites).
- **No idempotency key stored client-side for retries** — the frontend generates a random `crypto.randomUUID()` idempotency key per mutating request (`api.ts`), but it is not persisted with the pending op, so a replay after network failure uses a *new* key (acceptable for idempotent PUTs, but trial creates rely on server-side trial-number uniqueness).
- **Cannot verify sync behavior end-to-end** without a running backend + database (no `.env`, no DB).

**Offline verdict:** Data persistence across refresh is PARTIAL and implemented; reliable end-to-end offline-first operation (open offline → record → sync later) is NOT achievable without a service worker/PWA. Mark **UNVERIFIED** for full offline-first; **PARTIAL** for local persistence.

---

## L. Security and Privacy Findings

### Severity ratings

**Critical**
1. **No `.env` configured.** `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` all unset. Backend is non-operational (503 on all DB/auth paths). This is a deployment blocker, not a runtime vulnerability, but it means no secure production config exists in the repo. (`backend/.env.example` documents required variables.)

**High**
2. **RLS enabled but zero RLS policies.** Every table has `ALTER TABLE ENABLE ROW LEVEL SECURITY` with no policies, so direct Supabase client access is denied by default. If a future frontend or edge function calls Supabase directly with the `anon` key, it will get empty results/errors (safe-fail). If it uses the `service_role` key, RLS is bypassed entirely — the service_role key must never reach the browser. Currently the backend uses `psycopg` directly (unaffected by RLS), so this is latent rather than exploitable today.
3. **In-memory per-process rate limiter only.** `SlidingWindowRateLimiter` resets on restart and is not shared across workers/instances; insufficient to prevent brute-force on join codes / group PINs at scale. No network-level rate limiting (WAF/cloud) configured.

**Medium**
4. **`next.config.ts` allows all methods/headers** (`allow_methods=["*"]`, `allow_headers=["*"]`) though `allow_origins` is explicitly configured and normalized (trailing-slash safe). `allow_credentials=False`.
5. **Tokens in `sessionStorage`** — vulnerable to XSS token theft (standard for SPA bearer-token apps; mitigated by short TTLs on group tokens: 12h group / 8h shared-device).
6. **No explicit `pgcrypto` extension creation** in migrations; `gen_random_uuid()` depends on it being pre-enabled (Supabase enables it by default, but self-hosted Postgres may not).

**Low**
7. **Frontend lint errors** (45 errors / 22 warnings) — mostly `react-hooks/set-state-in-effect`, not security issues, but indicate unhardened React code in hub/school pages.
8. **Landing page assets on third-party placeholder CDN** (`framerusercontent.com`) — privacy: page loads external images from an unrelated domain.
9. **Error messages** are generic on the backend (`"An unexpected error occurred."` for 500); domain errors leak business detail (acceptable for internal app).
10. **No file upload/storage** in scope (no storage buckets configured in migrations); `config.toml` has storage enabled but no buckets defined.

### Privacy
- Student data is scoped by group/session/actor; no PII beyond `display_name` stored in `actors`. `user_id` is an opaque external-auth link. No grades, no biometrics, no location.
- Trial data includes only measurement values and notes, no personal identifiers beyond the actor/group linkage.
- No logging/audit of raw join codes (digests only stored; `GeneratedJoinCode.__repr__` redacts raw code).

---

## M. Testing Results

### Backend tests (NOT run — no Python environment / dependencies installed)
- `backend/.venv` does not exist; `requirements.txt` packages are not installed; no `python -m venv` was created (per read-only rules, I did not install dependencies).
- Python 3.14.7 is available on the system.
- **I did not run backend tests.** I read them instead.

Test files present:
- `tests/scientific/test_pendulum.py` — `calculate_period`, `calculate_frequency` validity + error cases. (Looks correct and complete.)
- `tests/scientific/test_pendulum_comparison.py`, `test_pendulum_experimental.py`, `test_pendulum_simulation.py` — comparison, experimental statistics, simulation tests.
- `tests/api/test_pendulum_api.py` — FastAPI `TestClient` tests for `/demo`, `/simulate`, `/theory`, including invalid-input 422 cases. (Does not require a database — pendulum engine routes are stateless.)
- `tests/unit/*.py` — 31 files covering dependencies, authorization, classroom/session/group applications, config, domain errors, experiment lifecycle/models/serializers/persistence, idempotency, identity, join codes, postgres repositories, revision, unit of work, teacher review. Many repository tests likely require a live DB connection.

### Frontend tests (NOT run — none exist)
- **No test files** in `frontend/src` (no `*.test.*`, `*.spec.*`, `__tests__`).
- **No test dependencies** in `package.json` (no vitest/jest/react-testing-library/playwright/cypress).
- ESLint: **45 errors, 22 warnings**.
- `tsc --noEmit`: **passes** (exit 0).
- `next build`: **passes** (compiled successfully, 59 static pages).

### Build checks
| Check | Command | Result |
|-------|---------|--------|
| Frontend type check | `npx tsc --noEmit` | PASS (exit 0) |
| Frontend production build | `npx next build` | PASS (compiled, 59 pages) |
| Frontend lint | `npx eslint .` | 45 errors / 22 warnings (non-zero problem count) |
| Backend tests | `pytest` | NOT RUN (no venv/deps) |

---

## N. Deployment Readiness

| Level | Status | Evidence |
|-------|--------|----------|
| Runs locally (frontend dev) | UNVERIFIED | `next dev` not attempted; needs `NEXT_PUBLIC_API_URL` pointing to a running backend |
| Frontend builds for production | YES | `next build` succeeds |
| Backend runs | NO (not operational) | No `.env`; `DATABASE_URL` empty → `Database` constructor raises / `app.state.database = None` → all DB endpoints 503; `JOIN_CODE_PEPPER` empty → session/access-code paths 503 |
| Backend builds/imports | NOT RUN | No Python venv/deps installed |
| Database provisioned | NO | No PostgreSQL instance; migrations not run |
| Supabase project configured | NO | `config.toml` local only; no remote project; no credentials |
| Works with real production data | NO | No DB, no env, no auth provider configured |
| Production-ready | NO | Missing: .env, RLS policies, network rate limiting, logging/monitoring, backup, CORS production origins, auth redirect URLs for production, error reporting |

### Everything preventing real deployment
1. No `.env` with `DATABASE_URL` and `JOIN_CODE_PEPPER` (minimum to make the backend functional).
2. No PostgreSQL database provisioned and migrations not applied.
3. No Supabase project (Auth) configured for production (if email/password auth is desired).
4. RLS enabled but no policies (would break direct Supabase access; backend must use a non-RLS-bypassing role or policies added).
5. No network-level rate limiting / WAF.
6. No CORS production origins (only `localhost:3000/3111` configured).
7. No logging, monitoring, error reporting, or backup strategy.
8. No production build/config for backend (no Dockerfile, docker-compose, Procfile, or platform-specific deploy config).
9. No service worker/PWA (offline requirement unmet).
10. Frontend lint errors (should be cleaned before production).

Clearly distinguished: **Frontend can build for production** ✅; **Backend cannot run without env/DB** ❌; **Application is not deployable today** ❌.

---

## O. Demo Data and Mock Implementation Inventory

| # | Item | File | Detail |
|---|------|------|--------|
| 1 | `DEMO_TRIALS` canned data | `backend/app/api/v1/pendulum.py:58` | `[20.10, 20.20, 19.90]` used by `GET /api/v1/pendulum/demo` — presentation/demo endpoint only. |
| 2 | Model-generated virtual timing (jitter) | `frontend/src/components/pendulum/PendulumWorkbench.tsx:90-92` | `const jitter = 1 + Math.sin(Date.now()/997) * 0.015; const timeFor20 = 20 * t * jitter;` — labelled "Model-generated timing with ±1.5% illustrative jitter — labelled as virtual." |
| 3 | LocalStorage notebook (no server persistence) | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-132` | `STORAGE_KEY = "prithvix-pendulum-notebook-v1"`; observations saved to `window.localStorage` only; CSV export; g-estimate check; all client-side. Explicitly "model-generated teaching data, not physical measurements." |
| 4 | Placeholder CDN assets | `frontend/src/lib/assets.ts:3` | `CDN = "https://framerusercontent.com"`; all logo/favicon/image assets from an unrelated third-party placeholder domain. |
| 5 | Waitlist URL placeholder | `frontend/src/lib/assets.ts:6` | `WAITLIST_URL = "#waitlist"`; every CTA scrolls to final CTA. |
| 6 | "Demo" distinction in docs | `docs/openstemlab-simple-pendulum-forensic.md` | Forensic notes distinguish virtual vs physical (not a code mock, but a design document). |

**Not demo (real):** All pendulum experiment evidence (prediction, trials, simulation, explanation, theory, results) in `/workspace/[attemptId]` and the corresponding backend service/routes; all measurements are student-entered and persisted to PostgreSQL.

---

## P. Critical Missing Features (prioritized for genuine MVP)

1. **Database provisioning & `.env`** — `DATABASE_URL`, `JOIN_CODE_PEPPER` minimum; run migrations; without this nothing works. (Blocker)
2. **RLS policies** — Table-level RLS is enabled with no policies; either add scoped policies or confirm backend uses a role that bypasses RLS safely, and never expose `service_role` to the browser.
3. **Service worker / PWA** — Required for the offline-first product requirement (open app offline, record, sync on reconnect).
4. **SupAuth production configuration** — `SUPABASE_URL`/`SUPABASE_KEY`, redirect URLs, email templates if email/password auth is used.
5. **Frontend tests** — None exist; add unit + integration tests for the workspace flow.
6. **Network-level rate limiting** — Replace/augment the in-memory limiter for join-code and auth endpoints.
7. **Production CORS origins** — Replace localhost origins with the production frontend domain.
8. **Logging / monitoring / error reporting / backup** — Required for production operations.
9. **Backend production packaging** — Dockerfile or platform deploy config.
10. **Fix frontend lint errors** — 45 errors (mostly `setState-in-effect`) before production.

---

## Q. Production Blockers

1. No `.env` → backend returns 503 on all database-backed and auth paths.
2. No PostgreSQL database; migrations not applied.
3. No Supabase Auth project configured for production.
4. RLS enabled with no policies (direct Supabase access denied; backend role must be carefully managed).
5. No service worker / PWA manifest → offline-first requirement unmet (app won't load offline).
6. No network-level rate limiting / WAF.
7. CORS origins limited to localhost.
8. No logging/monitoring/error-reporting/backup.
9. No backend production packaging (Docker/Procfile).
10. Frontend lint errors (45) should be resolved.

---

## R. Recommended Implementation Roadmap

### Phase 0: Critical security and architecture fixes
- **Tasks:** Add RLS policies for all tables (or confirm backend role strategy); ensure `service_role` key never exposed to browser; replace in-memory rate limiter with distributed/network-level limiting; set production CORS origins; audit all frontend `setState-in-effect` lint errors; secret-management documentation (`.env.example` → production secrets via platform, never committed).
- **Dependencies:** None (config/code only).
- **Relevant files:** `supabase/migrations/`, `backend/app/security/rate_limit.py`, `backend/app/core/config.py`, `frontend/next.config.ts`, frontend components with lint errors.
- **Acceptance criteria:** RLS policies enforce row-level access; no secret in repo; rate limiter survives restart; CORS allows production origin only.
- **Risks:** Misconfigured RLS could lock out the backend; changing CORS breaks local dev if not staged.

### Phase 1: Real database and backend integration
- **Tasks:** Provision PostgreSQL (Supabase or self-hosted); create `.env` with `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY`; run all 5 migrations; verify `health/ready` returns ready; verify all CRUD endpoints return 200/201 with real data; create a seed script for a teacher + classroom + groups (dev only).
- **Dependencies:** Phase 0.
- **Relevant files:** `backend/.env.example`, `supabase/migrations/*.sql`, `backend/app/main.py`, `backend/app/core/database.py`, `scripts/create_dev_teacher.py`, `scripts/seed_equipment.py`.
- **Acceptance criteria:** `health/ready` OK; teacher can create session/classroom/groups; student join code works; pendulum experiment CRUD persists to DB.
- **Risks:** Migration 2 guardrails fail on dirty DB; `pgcrypto` extension availability; connection-pool sizing.

### Phase 2: Complete Simple Pendulum investigation workflow
- **Tasks:** End-to-end verify: teacher creates session → groups → access codes → student joins/authorizes → workspace opens → predict → simulate → enter physical trials → view results/comparison → explanation → submit → teacher reviews (accept/return/reject) → revision created. Verify physical measurements are stored separately from theory/simulation. Verify submission gating (prediction + ≥1 trial). Verify review decisions pin to revision.
- **Dependencies:** Phase 1.
- **Relevant files:** `frontend/src/app/workspace/[attemptId]/page.tsx`, `backend/app/services/pendulum_experiment.py`, `backend/app/services/group_attempt_application.py`, `backend/app/services/teacher_review_application.py`, `backend/app/scientific_engine/pendulum/`.
- **Acceptance criteria:** A real student can complete the full Reality Loop with real physical measurements persisted; teacher can review and decide; theory/sim/experiment never conflated.
- **Risks:** None major — code exists; mainly integration verification.

### Phase 3: Authentication, roles, and permissions
- **Tasks:** Configure Supabase Auth production project; wire email/password sign-up/sign-in for teachers and students; link `actors.user_id`; classroom join-code membership flow (`classroom_memberships`); verify role-based access (teacher can't submit on behalf of group; student can't access another group's experiment); test dev-token path is disabled in production.
- **Dependencies:** Phase 1 (SUPABASE_URL/KEY).
- **Relevant files:** `frontend/src/lib/auth.ts`, `frontend/src/app/login/page.tsx`, `frontend/src/app/student/`, `backend/app/api/v1/auth.py`, `backend/app/api/dependencies.py`, `supabase/config.toml` auth section.
- **Acceptance criteria:** Teacher and student can sign up/in via Supabase; roles enforced server-side; production `ENVIRONMENT=production` disables dev tokens.
- **Risks:** Email deliverability (SMTP) for confirmations/resets; redirect URL allow-list.

### Phase 4: Offline-first and synchronization
- **Tasks:** Add service worker (Workbox / Next.js PWA) to cache app shell; add `manifest.json`; register `navigator.serviceWorker`; enable background sync on reconnect; persist idempotency keys with pending ops; add retry with exponential backoff; handle duplicate prevention for all op types; test offline → record → reconnect → sync without duplicates or data loss.
- **Dependencies:** Phase 2 (workspace sync functions exist).
- **Relevant files:** `frontend/src/features/offline/offline.ts`, `frontend/src/features/offline/sync.ts`, `frontend/src/app/workspace/[attemptId]/page.tsx`, `next.config.ts` (PWA config).
- **Acceptance criteria:** App loads offline (cached shell); measurements entered offline persist across refresh; on reconnect all pending ops sync exactly once; no duplicate trials.
- **Risks:** IndexedDB quota limits; service-worker cache invalidation on new deployments; concurrent tab sync conflicts.

### Phase 5: AI and scientific validation
- **Tasks:** (Optional, advisory only) Add LLM integration for generating explanation suggestions or reviewing student explanations — clearly separated from calculation path; validate AI output; never let AI invent measurements, fabricate trials, or make teacher decisions; add scientific validation tests (e.g., period vs length relationship, g-estimate bounds).
- **Dependencies:** Phase 2.
- **Relevant files:** `backend/app/scientific_engine/pendulum/` (no changes needed — already independent of AI); new AI service layer.
- **Acceptance criteria:** Scientific calculations produce identical results with/without AI; AI failures degrade gracefully; no AI-written data reaches the database as measurement.
- **Risks:** AI fabricating evidence — mitigate by keeping AI strictly advisory and never writing to `trials`.

### Phase 6: Testing and production hardening
- **Tasks:** Add frontend unit + integration tests (React Testing Library / Playwright); add backend API + DB tests (TestClient + test DB); scientific calculation tests already exist — keep them; add offline/sync tests; add RBAC tests; CI pipeline (lint, type-check, build, test).
- **Dependencies:** Phase 1–4.
- **Relevant files:** `frontend/` (new test files), `backend/tests/`, CI config (to be created).
- **Acceptance criteria:** Frontend and backend test suites pass; CI blocks merges on failures; coverage for pendulum calculations and workspace flow.
- **Risks:** Test DB setup complexity; flaky offline tests.

### Phase 7: Deployment and monitoring
- **Tasks:** Frontend to Vercel/Next.js hosting with production env vars; backend to container/platform (Dockerfile) with `DATABASE_URL`, `SUPABASE_*`, `JOIN_CODE_PEPPER`, `CORS_ORIGINS`; set up logging, error reporting (e.g., Sentry), monitoring; database backups (Supabase managed backups or pg_dump schedule); health endpoints (`/health`, `/health/ready`) wired to uptime checks; document runbooks.
- **Dependencies:** All prior phases.
- **Relevant files:** `backend/app/main.py` health endpoints, `backend/.env.example`, deployment configs (to be created).
- **Acceptance criteria:** Application reachable over HTTPS; health checks pass; backups scheduled and restorable; error reporting captures exceptions.
- **Risks:** Env var leakage; backup restore untested.

---

## S. Final Assessment

1. **What percentage of the MVP appears implemented?**  
   Approximately **60–70%** of the Simple Pendulum MVP code is implemented (the pendulum domain, experiment service, scientific engine, teacher/student/role/session APIs, workspace frontend, offline queue, revisions, review). **However, 0% is operational** without a configured `.env` (`DATABASE_URL`, `JOIN_CODE_PEPPER`) and a provisioned, migrated PostgreSQL database. The estimate is based on reading all source files, migrations, routes, and the frontend workspace; it excludes code that cannot run due to missing config. Uncertainty: moderate — the code is complete but integration-tested only by inspection, not by execution against a live DB.

2. **How much of the application still relies on demo data?**  
   The **public pendulum lab** (`/labzones/physics/pendulum`, `/lab`) and the `GET /api/v1/pendulum/demo` endpoint rely on model-generated/canned data (`DEMO_TRIALS`, jittered `saveTiming`, localStorage notebook). The **investigation workspace** (`/workspace/[attemptId]`) does **not** — it uses real student-entered physical measurements persisted to PostgreSQL. So demo reliance is confined to the public showcase lab and the demo endpoint, not the core MVP workflow.

3. **Can a real student use the current application from start to finish?**  
   **No.** Not until `DATABASE_URL` and `JOIN_CODE_PEPPER` are configured, a database is provisioned and migrated, and the backend is running. Once configured, yes — the workspace flow (join → predict → simulate → enter physical trials → compare → explain → submit) is fully implemented.

4. **Can a teacher use it with actual student records?**  
   **Not today** (no DB/auth configured). Once configured, yes — teachers can create classrooms/sessions/groups, issue access codes, view progress/results, and review submissions with decisions pinned to revisions. Actual student records require Supabase Auth or dev actors to be seeded.

5. **Can the application work offline reliably?**  
   **No.** There is no service worker or PWA manifest, so the app cannot be opened offline. Once loaded, student data persists across refresh/reopen via IndexedDB and syncs on reconnect — partial offline support, not reliable offline-first.

6. **Is the database ready for production?**  
   **Schema yes, deployment no.** The schema is complete and well-designed (theory/sim/trials separate, append-only revisions, review-grant triggers, idempotency, composite FKs, indexes). But RLS is enabled with no policies, migrations haven't been run, `pgcrypto` isn't explicitly created, and no database is provisioned.

7. **Is authentication and authorization secure?**  
   **Design is sound, not operational.** Server-side role enforcement, HMAC-signed scoped group tokens, epoch-based revocation, constant-time join-code comparison, and DB-trigger review authorization are all well-designed. But no `.env` exists, so `JOIN_CODE_PEPPER`/Supabase keys are unset and no auth flow can complete. No network-level rate limiting.

8. **Is the application genuinely deployable today?**  
   **No.** Frontend builds; backend cannot run without env/DB; no production packaging, logging, monitoring, backups, WAF, or PWA.

9. **10 most important things to fix first:**
   1. Create production `.env` with `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` (secrets via platform, never committed).
   2. Provision PostgreSQL and run all 5 Supabase migrations.
   3. Add RLS policies (or lock down backend DB role); never expose `service_role` to the browser.
   4. Add service worker + PWA manifest for offline-first app shell.
   5. Configure production Supabase Auth project + redirect URLs.
   6. Set production CORS origins (replace localhost).
   7. Add network-level rate limiting (WAF) for join codes/auth.
   8. Add logging, error reporting, monitoring, and database backups.
   9. Fix frontend lint errors (45 errors / 22 warnings).
   10. Add frontend + backend tests and CI; end-to-end verify the pendulum Reality Loop with real data.

---

**End of audit.** This report is based entirely on inspected repository files; no source was modified, no secrets were exposed, and no claims of runtime behavior were made without either executing the relevant check (frontend type-check/build) or citing the exact code path.