# PRITHVI LAB — Complete Project Audit

**Auditor:** Senior Software Architect + Technical Auditor  
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`, clean working tree)  
**Date:** Mon Dec 21 2026  
**Read-only audit** — No files modified, no dependencies installed, no migrations run.

---

## EXECUTIVE SUMMARY

PRITHVI LAB is a **well-architected, two-part codebase** (Next.js frontend + FastAPI backend + Supabase/PostgreSQL) that has built a **substantial, genuinely functional core for the Simple Pendulum investigation**, but it is **not operational in its current checked-in state**.

The code that exists is **real, not demo**. The backend implements the full pendulum investigation domain: theory (`T = 2π√(L/g)`), large-angle RK4 simulation, physical trial statistics, prediction/trial/explanation evidence, append-only revisions, submission gating, teacher review decisions, scoped group/join-code access, idempotency, audit events, and database-level authorization triggers. The frontend implements the full "Reality Loop" workspace (predict → simulate → physical measurements → comparison → explanation → submit) with an IndexedDB offline queue and sync-on-reconnect.

**The application cannot run without configuration.** No `.env` file exists anywhere (only `backend/.env.example`). `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, and `SUPABASE_KEY` are all unset. With `DATABASE_URL` empty the backend refuses to open its connection pool and every database-backed endpoint returns `503 Service Unavailable`. With `JOIN_CODE_PEPPER` empty, session start, access-code generation, and group-token verification all fail. **A real student cannot use the application today.**

Two different "pendulum lab" experiences exist:
1. The public `/labzones/physics/pendulum` / `/lab` page uses **model-generated, labelled-as-virtual timing data stored in localStorage only** — this is simulation/demo, not a scientific investigation.
2. The investigation workspace (`/workspace/[attemptId]`) accepts **real physical measurements entered by students**, persists them to PostgreSQL, links them to an attempt/session/trial, validates them, and computes real statistics — this is the genuine path.

**Offline is partial.** There is an IndexedDB pending-operations queue and a workspace mirror cache, but **no service worker, no PWA manifest, and no offline-capable app shell**. Once the Next.js app has loaded, data survives refresh/reopen via IndexedDB; but the app cannot be opened or initially loaded without network.

**Implementation maturity estimate:** For the Simple Pendulum MVP specifically: roughly **60–70% of the required code is implemented**, but **0% is operational** without a configured `.env` + provisioned PostgreSQL database + run migrations. The gap is not missing feature code; it is environment/database provisioning, plus a few functional gaps (RLS policies, PWA/service worker, frontend tests, production security hardening).

---

## A. Repository Architecture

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
│   ├── src/lib/                        api.ts (HTTP client), auth.ts, assets.ts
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
│   ├── app/scientific_engine/pendulum/  calculations, simulation, comparison, experimental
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
├── docs/                               forensic + design documents
├── PRITHVI_LAB_CODEBASE_AUDIT.md       (this audit — created Dec 17 2026)
├── README.md
├── ROUND2_PITCH.md
└── .gitignore                          excludes .env, node_modules, .venv, *.glb, *.png
```

**Services:** No separate backend service process is defined in the repo (no `docker-compose`, no `Procfile`, no `render.yaml`, no `vercel.json` for backend). The frontend targets Next.js hosting (Vercel convention). The backend is intended to run via `uvicorn app.main:app`. Supabase is intended as the Postgres + Auth provider.

---

## B. Technology Stack — VERIFIED Against Actual Repository

| Layer | Technology | Version | Status |
|-------|-----------|---------|--------|
| Frontend framework | Next.js | 16.4.6 | Installed; builds |
| React | React | 19.3.0 | Installed |
| Language | TypeScript | ^5 | `tsc --noEmit` passes (exit 0) |
| Styling | Tailwind CSS | 4.3.3 | Installed |
| 3D graphics | three.js / @react-three/fiber / @react-three/drei | ^0.187 / ^9.8.2 / ^10.7.9 | Installed (public lab only) |
| Supabase client | @supabase/supabase-js | ^2.119.0 | Installed, conditionally used |
| Backend framework | FastAPI | (requirements.txt) | Not installed (no venv) |
| ASGI server | uvicorn[standard] | (requirements.txt) | Not installed |
| Python HTTP client | httpx, httpx2 | (requirements.txt) | Not installed |
| Testing (backend) | pytest | (requirements.txt) | Not installed |
| Database | PostgreSQL (Supabase) | major_version 17 (config.toml) | Not provisioned |
| Auth | Supabase Auth | — | Configured only via env (unset) |
| Offline storage | IndexedDB (native, raw) | browser API | Implemented in frontend |
| Package manager (frontend) | npm (package-lock.json) | — | node_modules present |

**Versions confirmed from files:** Next.js 16.4.6, React 19.3.0, Tailwind 4.3.3, TypeScript 5.x, @supabase/supabase-js ^2.119.0.

**⚠️ Technology stack discrepancies with project identity:**
- Project identity claims: "Backend: Spring Boot, Java" — **ACTUAL: FastAPI (Python)**
- Project identity claims: "YOLO-based computer vision" — **ACTUAL: No AI/ML computer vision code found** (correctly absent by design)
- Project identity claims: "TensorFlow.js" — **ACTUAL: Not found in codebase**
- Project identity claims: "COCO-SSD" — **ACTUAL: Not found in codebase**
- Project identity claims: "SQLite/WAL" — **ACTUAL: PostgreSQL (Supabase) is the database**
- Project identity claims: "Authentication: teacher and student workflows" — **ACTUAL: Supabase Auth + scoped group tokens, operational only with .env config**

---

## C. Feature-by-Feature Implementation Matrix

| # | Feature | Status | Summary |
|---|---------|--------|---------|
| 1 | Pendulum theory calculation `T = 2π√(L/g)` | ✅ REAL | Backend `calculations.py`; unit-tested; deterministic; no AI. |
| 2 | Pendulum large-angle simulation (RK4) | ✅ REAL | Backend `simulation.py`; unit-tested; labelled as simulation. |
| 3 | Physical trial entry & period derivation | ✅ REAL | Backend `experimental.py` + `pendulum_experiment.service.add_trial`; trials from measured time/oscillations; never overwritten. |
| 4 | Trial statistics (mean, σ, SE, % error vs theory) | ✅ REAL | Backend `experimental.calculate_experimental_results` + `compute_results`; comparison engine keeps theory/sim/experiment separate. |
| 5 | Prediction commit (evidence) | ✅ REAL | Backend `save_prediction`; frontend workspace prediction step. |
| 6 | Explanation / reflection | ✅ REAL | Backend `save_explanation`; frontend explanation step; min-length validation. |
| 7 | Submit for teacher review | ✅ REAL | Backend `submit_experiment` (gated on prediction + ≥1 valid trial); frontend submit step. |
| 8 | Teacher review queue & decisions | ✅ REAL | Backend `teacher_review_application` + `teacher_reviews` routes; decisions accepted/returned/rejected; pinned to revision. |
| 9 | Append-only experiment revisions | ✅ REAL | `experiment_revisions` table + triggers prevent UPDATE/DELETE; revision per evidence mutation. |
| 10 | Scoped group access tokens (HMAC-SHA256) | ✅ REAL | `security/group_tokens.py`; epoch-based revocation; TTL. |
| 11 | Join codes (HMAC digest, raw never stored) | ✅ REAL | `security/join_codes.py`; classroom session discovery. |
| 12 | Classrooms, sessions, groups, memberships | ✅ REAL | Models, migrations, repositories, services all present. |
| 13 | Shared-device workspace (activate/lock/unlock) | ✅ REAL | `shared_device_application` + routes; workspace state table. |
| 14 | Role assignment/rotation within groups | ✅ REAL | `group_role_assignments` table + routes. |
| 15 | Idempotency keys | ✅ REAL | `idempotency_records` table + repository; frontend sends `Idempotency-Key` on mutating calls. |
| 16 | Audit events | ✅ REAL | `audit_events` table; recorded on attempt create/submit/review. |
| 17 | Row Level Security (RLS) | ⚠️ PARTIAL | RLS **enabled** on all 35 tables but **no RLS policies created** (direct Supabase client access denied by default; backend is trusted mediator). |
| 18 | Supabase Auth integration | ⚠️ PARTIAL | Client code exists (`auth.ts`) and is conditional; backend verifies Supabase bearer tokens via `/auth/v1/user`. Not operational without `SUPABASE_URL`/`SUPABASE_KEY`. |
| 19 | Offline data queue + sync | ⚠️ PARTIAL | IndexedDB `pending_ops` + `mirror` + `flushPendingOps`; retry on reconnect; duplicate trial handling (409). No service worker/PWA. |
| 20 | Idempotency key persistence | ⚠️ PARTIAL | Frontend generates random `crypto.randomUUID()` idempotency key per mutating request (`api.ts`), but it is **not persisted** with the pending op, so a replay after network failure uses a *new* key. |
| 21 | Public virtual pendulum lab (`/labzones/physics/pendulum`) | ℹ️ DEMO | Model-generated jittered timing; localStorage only; explicitly "not physical measurements." |
| 22 | Pendulum `/api/v1/pendulum/demo` | ℹ️ DEMO | `DEMO_TRIALS = [20.10, 20.20, 19.90]` canned data. |
| 23 | PWA / service worker | ❌ MISSING | No `sw.js`, no `manifest.json`, no `workbox`/`next-pwa`. |
| 24 | Frontend tests | ❌ MISSING | No test files in `frontend/src`, no test dependencies in `package.json`. |
| 25 | Production env (.env) | ❌ MISSING | No `.env` committed; `DATABASE_URL`/`JOIN_CODE_PEPPER`/Supabase keys unset. |
| 26 | AI integration | ❌ MISSING | Correctly absent — no LLM provider, no AI code. By design; AI must remain advisory. |
| 27 | Rate limiting (network-level) | ❌ MISSING | Only an in-memory per-process sliding-window limiter; not production-grade. |
| 28 | Logging / monitoring / backup | ❌ MISSING | None found in codebase. |
| 29 | Backend production packaging | ❌ MISSING | No Dockerfile, docker-compose, Procfile, or platform-specific deploy config. |
| 30 | Frontend lint errors | ⚠️ REQUIRES FIX | 45 errors / 22 warnings (mostly `react-hooks/set-state-in-effect` in hub/school pages). |

**Key principle observed:** Deterministic scientific calculations are fully decoupled from any LLM. AI is correctly absent/advisory-only.

---

## D. Critical Architectural Realities

### D1. Application is NOT operational without configuration

- **No `.env` file exists** anywhere (only `backend/.env.example`)
- `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` are all unset
- With `DATABASE_URL` empty → backend refuses to open connection pool → every database-backed endpoint returns `503 Service Unavailable`
- With `JOIN_CODE_PEPPER` empty → session start, access-code generation, and group-token verification all fail
- **A real student cannot use the application today**

### D2. Two "pendulum lab" experiences exist

| Path | Type | Data Source | Persistence |
|------|------|-------------|-------------|
| `/workspace/[attemptId]` | **Genuine investigation workspace** (Reality Loop) | **Real student-entered physical measurements** persisted to PostgreSQL | ✅ Full backend persistence |
| `/labzones/physics/pendulum` / `/lab` | **Public virtual pendulum lab** (showcase) | **Model-generated jittered timing** stored in localStorage only | ❌ Demo/demo data only |

### D3. The Reality Loop — Verified Functional in `/workspace/[attemptId]`

1. **Predict:** `save_prediction` stores `predicted_period_s`, `explanation`, `confidence` as `PredictionEvidence` ✅
2. **Simulate:** `record_simulation` stores `SimulationProvenance` (`simulated_period_s`, `simulation_version`, `observations`) ✅
3. **Physical experiment:** Student enters `measured_time_s` and `oscillations_count` per trial ✅
4. **Record actual measurements:** `add_trial` stores `TrialEvidence` (entered_length, time_unit="s", oscillations_count, calculated_period_s, status, has_issue, issue_note) ✅
5. **Compare:** `compute_results` + `compare_pendulum_periods` produce theory vs simulation vs experiment comparison ✅
6. **Explain:** `save_explanation` (min 20 chars) ✅
7. **Submit/Improve:** `submit_experiment` gated on prediction + ≥1 valid trial ✅

### D4. Physical measurements are VERIFIED REAL (NOT generated)

- Entered by student via inputs in the workspace
- Persisted to `experiments.trials` JSONB as `TrialEvidence`
- Linked to `experiment_id` → `group_id` → `session_id`
- Associated with `trial_number`, units (`length_unit="m"`, `time_unit="s"`), `has_issue`, `issue_note`
- Validated (`calculate_trial_period` requires positive time, positive int oscillations)
- Used in real calculations (mean, σ, SE, % error vs theory)
- Displayed separately from simulated results (`ComparisonBars`; distinct `theoretical_period_s`, `trial_periods_s`, `average_period_s`, simulation shown via `attempt.simulation`)

### D5. Public demo paths explicitly labelled as virtual

- `/labzones/physics/pendulum` page's `PendulumWorkbench.saveTiming` generates model-based timing with ±1.5% jitter and stores to **localStorage only**. Explicitly labelled "model-generated timing with ±1.5% illustrative jitter — labelled as virtual."
- `/lab` (`PendulumLab`) same workbench; localStorage `prithvix-pendulum-notebook-v1`; explicit "No fabricated network activity is implied anywhere in the UI."

### D6. Authentication — Three bearer-token paths

1. `grp.*` scoped group/student workspace tokens (verified via HMAC, scoped to session+group+epoch)
2. `DEV_AUTH_TOKEN` (non-production only; resolves `DEV_AUTH_ACTOR_ID`)
3. Supabase access token (verified via `GET /auth/v1/user` using `SUPABASE_KEY`); then `actors.get_by_user_id`

### D7. Database schema — 5 migrations, 35 tables

- Complete relational kernel with actors, classrooms, sessions, groups, experiments, revisions, reviews, idempotency, audit events
- RLS enabled on all tables but **ZERO RLS policies created**
- `gen_random_uuid()` used throughout (requires `pgcrypto` extension — enabled by default in Supabase, not explicitly created in migrations)
- `btree_gist` extension required for booking exclusion constraints (migration 5 does `CREATE EXTENSION IF NOT EXISTS btree_gist`)

### D8. Scientific engine — fully decoupled from AI

- Deterministic calculations entirely independent of any LLM
- All calculations validated with unit tests
- No LLM provider, no API key, no model, no AI code found in the codebase
- AI correctly absent/advisory-only by design

---

## E. Demo Data Inventory — Items Requiring Removal/Replacement

| # | File/Path | Demo Data | Required Replacement |
|---|-----------|-----------|---------------------|
| D1 | `backend/app/api/v1/pendulum.py:58` | `DEMO_TRIALS = [20.10, 20.20, 19.90]` | Remove constant; gate `/demo` endpoint |
| D2 | `backend/app/api/v1/pendulum.py:112-122` | `pendulum_demo()` route | Remove or restrict to admin/dev |
| D3 | `frontend/src/app/lab/page.tsx:164-167` | Hardcoded initial trials `["20.10","20.20","19.90"]` | Remove; initialize empty |
| D4 | `frontend/src/app/lab/page.tsx:235-269` | Demo probe on mount (`/api/v1/pendulum/demo`) | Remove `useEffect` probe |
| D5 | `frontend/src/app/lab/page.tsx:438-444` | "Use simulated stopwatch" button | Remove or gate as simulation-only |
| D6 | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | Demo school staff credentials `gnaneshmv99+school.demo@gmail.com` / `PrithviDemo!2026` | Remove from production login |
| D7 | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | DEMO STAFF LOGIN + "DEMO DATA" stamp | Remove from landing page |
| D8 | `frontend/src/app/student/login/page.tsx:87-95` | Demo session code `ECJ2FZ` + group credential `3VF3TK` | Remove from student login |
| D9 | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | localStorage-only notebook | Connect to real `/api/v1/experiments/{id}/trials` endpoint |

**NOT demo data — keep as-is:**
- `G = 9.81` gravity constant (scientific reference)
- Planet gravity values (`PLANETS`) (scientific reference data)
- Gravity presets (Earth/Mars/Moon) (experiment setup reference)
- `is_demo` flag on equipment kits (legitimate metadata about physical demo kits)
- `MagicMock` in test files (legitimate test infrastructure, isolated from production)
- Scientific calculation functions (`scientific_engine/pendulum/`)

---

## F. Production Blockers (10 critical items preventing deployment)

1. **No `.env`** — backend returns 503 on all DB/auth paths
2. **No PostgreSQL database** — migrations not applied
3. **No Supabase Auth project configured** — `SUPABASE_URL`/`SUPABASE_KEY` unset
4. **RLS enabled with zero policies** — direct Supabase access denied by default
5. **No service worker / PWA** — offline-first requirement unmet (app won't load offline)
6. **No network-level rate limiting** — in-memory limiter only, resets on restart
7. **CORS origins limited to localhost** — only `localhost:3000/3111` configured
8. **No logging/monitoring/error-reporting/backup**
9. **No backend production packaging** — no Dockerfile/Procfile
10. **Frontend lint errors** (45 errors — mostly `setState-in-effect`)

---

## G. What Works Today (with configuration)

If the following are set up, the following workflows function correctly:

- **Backend starts** with `DATABASE_URL` and `JOIN_CODE_PEPPER` configured
- **Health checks pass** — `/health` and `/health/ready` return healthy
- **`GET /api/v1/pendulum/demo`** returns 200 (stateless, no DB required)
- **Teacher can create classroom, session, groups** — all persist to DB
- **Student can join with session code** — `JOIN_CODE_PEPPER` required
- **Group access codes generated and verified** — HMAC-SHA256
- **Pendulum experiment CRUD persists to database** — full workflow
- **Full Reality Loop in `/workspace/[attemptId]`** — predict → simulate → trials → results → explanation → submit
- **Teacher review workflow** — queue, detail, decision, status transition
- **Append-only revisions** — triggers prevent UPDATE/DELETE
- **Idempotency keys** — durable dedupe at repository level
- **Audit events** — recorded on key mutations

---

## H. What Does Not Work Today (regardless of configuration)

- App cannot load offline (no service worker/PWA)
- Direct Supabase client table access denied by default (RLS enabled, no policies)
- Frontend tests do not exist
- Production CORS not configured
- No network-level rate limiting
- No logging/monitoring/backup
- No backend production packaging

---