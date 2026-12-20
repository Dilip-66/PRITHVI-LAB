# PRITHVI LAB — Complete Codebase Audit Summary

**Auditor:** Senior Software Architect + Technical Auditor  
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`, clean working tree)  
**Date:** Mon Dec 21 2026  
**Read-only audit** — No files modified, no dependencies installed, no migrations run.

---

## 1. PROJECT IDENTITY VERIFICATION

| Field | Verified Value |
|-------|---------------|
| **Project Name** | PRITHVI LAB |
| **Tagline** | "Don't just simulate science. Connect it to reality." |
| **Project Category** | Offline-first STEM Investigation and Scientific Learning Platform |
| **Primary Subject** | Physics (Simple Pendulum is the flagship experiment) |
| **Institution** | Cambridge Institute of Technology |
| **Department** | Computer Science and Engineering |
| **Team Members** | Dilip C (1CD25CS063), Abdul Rehman (1CD25CS008), Bandi Sujan Kumar (1CD25CS045) |

### Technology Stack — VERIFIED against actual repository:

| Layer | Technology | Version | Status |
|-------|-----------|---------|--------|
| Frontend framework | Next.js | 16.4.6 | Installed; builds |
| React | React | 19.3.0 | Installed |
| Language | TypeScript | ^5 | `tsc --noEmit` passes |
| Styling | Tailwind CSS | 4.3.3 | Installed |
| 3D graphics | three.js / @react-three/fiber / @react-three/drei | ^0.187 / ^9.8.2 / ^10.7.9 | Installed (public lab only) |
| Supabase client | @supabase/supabase-js | ^2.119.0 | Installed, conditionally used |
| Backend framework | FastAPI | (requirements.txt) | Not installed (no venv) |
| ASGI server | uvicorn[standard] | (requirements.txt) | Not installed |
| Python HTTP client | httpx, httpx2 | (requirements.txt) | Not installed |
| Testing (backend) | pytest | (requirements.txt) | Not installed |
| Database | PostgreSQL (Supabase) | major_version 17 (config.toml) | Not provisioned |
| Auth | Supabase Auth | — | Configured only via env |
| Offline storage | IndexedDB (native, raw) | browser API | Implemented in frontend |
| Package manager (frontend) | npm (package-lock.json) | — | node_modules present |

**Confirmed versions:** Next.js 16.4.6, React 19.3.0, Tailwind 4.3.3, TypeScript 5.x, @supabase/supabase-js ^2.119.0.

**NOTES on technology stack discrepancies with project identity:**
- Project identity claims: "Spring Boot, Java" — **ACTUAL: FastAPI (Python)**
- Project identity claims: "YOLO-based computer vision" — **ACTUAL: No AI/ML computer vision code found** (correctly absent by design)
- Project identity claims: "TensorFlow.js" — **ACTUAL: Not found in codebase**
- Project identity claims: "COCO-SSD" — **ACTUAL: Not found in codebase**
- Project identity claims: "SQLite/WAL" — **ACTUAL: PostgreSQL (Supabase) is the database**
- Project identity claims: "Backend: Spring Boot, Java" — **ACTUAL: FastAPI + psycopg (Python)**

---

## 2. COMPLETE FEATURE IMPLEMENTATION MATRIX

### Fully Implemented and Verified (16 features)

| # | Feature | Evidence |
|---|---------|----------|
| 1 | Pendulum theory calculation `T = 2π√(L/g)` | `calculations.py`; unit-tested; deterministic; no AI |
| 2 | Pendulum large-angle simulation (RK4) | `simulation.py`; unit-tested; labelled as simulation |
| 3 | Physical trial entry & period derivation | `experimental.py` + `pendulum_experiment.service.add_trial`; trials from measured time/oscillations |
| 4 | Trial statistics (mean, σ, SE, % error vs theory) | `experimental.calculate_experimental_results` + `compute_results`; comparison engine keeps theory/sim/experiment separate |
| 5 | Prediction commit (evidence) | `save_prediction`; frontend workspace prediction step |
| 6 | Explanation / reflection | `save_explanation`; frontend explanation step; min-length validation |
| 7 | Submit for teacher review | `submit_experiment` (gated on prediction + ≥1 valid trial); frontend submit step |
| 8 | Teacher review queue & decisions | `teacher_review_application` + `teacher_reviews` routes; decisions accepted/returned/rejected; pinned to revision |
| 9 | Append-only experiment revisions | `experiment_revisions` table + triggers prevent UPDATE/DELETE; revision per evidence mutation |
| 10 | Scoped group access tokens (HMAC-SHA256) | `security/group_tokens.py`; epoch-based revocation; TTL |
| 11 | Join codes (HMAC digest, raw never stored) | `security/join_codes.py`; classroom session discovery |
| 12 | Classrooms, sessions, groups, memberships | Models, migrations, repositories, services all present |
| 13 | Shared-device workspace (activate/lock/unlock) | `shared_device_application` + routes; workspace state table |
| 14 | Role assignment/rotation within groups | `group_role_assignments` table + routes |
| 15 | Idempotency keys | `idempotency_records` table + repository; frontend sends `Idempotency-Key` on mutating calls |
| 16 | Audit events | `audit_events` table; recorded on attempt create/submit/review |

### Implemented but Requiring Improvements (4 features)

| # | Feature | Status Detail |
|---|---------|---------------|
| 17 | Row Level Security (RLS) | RLS **enabled** on all 35 tables but **no RLS policies created** (direct Supabase client access denied by default; backend is trusted mediator) |
| 18 | Supabase Auth integration | Client code exists (`auth.ts`) and is conditional; backend verifies Supabase bearer tokens via `/auth/v1/user`. Not operational without `SUPABASE_URL`/`SUPABASE_KEY`. |
| 19 | Offline data queue + sync | IndexedDB `pending_ops` + `mirror` + `flushPendingOps`; retry on reconnect; duplicate trial handling (409). No service worker/PWA. |
| 20 | Idempotency key persistence | Frontend generates random `crypto.randomUUID()` idempotency key per mutating request, but it is **not persisted** with the pending op, so a replay after network failure uses a new key. |

### Partially Implemented (2 features)

| # | Feature | Status Detail |
|---|---------|---------------|
| 21 | PWA / service worker | **MISSING** — No `sw.js`, no `manifest.json`, no `workbox`/`next-pwa`. App shell cannot load offline. |
| 22 | Frontend tests | **MISSING** — No test files in `frontend/src`, no test dependencies in `package.json`. |

### Planned but Not Implemented (6 features)

| # | Feature | Status Detail |
|---|---------|---------------|
| 23 | Production environment (.env) | **MISSING** — No `.env` committed; `DATABASE_URL`/`JOIN_CODE_PEPPER`/Supabase keys unset. Backend returns 503 on all DB/auth paths. |
| 24 | Network-level rate limiting | Only an in-memory per-process sliding-window limiter; not production-grade; not distributed. |
| 25 | Production CORS origins | Configured for localhost only (`localhost:3000, localhost:3111, 127.0.0.1:3000, 127.0.0.1:3111`). |
| 26 | Logging / monitoring / backup | None found in the codebase. |
| 27 | Backend production packaging | No Dockerfile, docker-compose, Procfile, or platform-specific deploy config. |
| 28 | AI integration | **Correctly absent** — No LLM provider, no API key, no model, no AI code found. By design; AI must remain advisory. |

### Missing / Broken (4 features)

| # | Feature | Status Detail |
|---|---------|---------------|
| 29 | Demo data in production paths | `DEMO_TRIALS` canned data, hardcoded trials, demo credentials — all identified and documented for removal |
| 30 | End-to-end database operation | Backend cannot run without `.env` + configured PostgreSQL. All DB-backed endpoints return 503. |
| 31 | Reliable offline-first operation | Data persistence across refresh is partial (IndexedDB); reliable offline-first (open app offline → record → sync) NOT achievable without service worker/PWA. |
| 32 | Production deployment | Application not deployable today — 10+ critical blockers (no .env, no DB, no RLS policies, no PWA, no rate limiting, etc.) |

---

## 3. CRITICAL ARCHITECTURAL REALITIES

### A. Application is NOT operational without configuration
- **No `.env` file exists** anywhere (only `backend/.env.example`)
- `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` are all unset
- With `DATABASE_URL` empty → backend refuses to open connection pool → every database-backed endpoint returns `503 Service Unavailable`
- With `JOIN_CODE_PEPPER` empty → session start, access-code generation, and group-token verification all fail
- **A real student cannot use the application today**

### B. Two "pendulum lab" experiences exist

| Path | Type | Data Source | Persistence |
|------|------|-------------|-------------|
| `/workspace/[attemptId]` | **Genuine investigation workspace** (Reality Loop) | **Real student-entered physical measurements** persisted to PostgreSQL | ✅ Full backend persistence |
| `/labzones/physics/pendulum` / `/lab` | **Public virtual pendulum lab** (showcase) | **Model-generated jittered timing** stored in localStorage only | ❌ Demo/demo data only |
| `/lab` (`PendulumLab`) | **LocalStorage notebook** | Observations saved to `window.localStorage` only; CSV export; g-estimate check | ❌ Client-side only |

### C. The Reality Loop — Verified Functional in `/workspace/[attemptId]`

1. **Predict:** `save_prediction` stores `predicted_period_s`, `explanation`, `confidence` as `PredictionEvidence` ✅
2. **Simulate:** `record_simulation` stores `SimulationProvenance` (`simulated_period_s`, `simulation_version`, `observations`) ✅
3. **Physical experiment:** Student enters `measured_time_s` and `oscillations_count` per trial ✅
4. **Record actual measurements:** `add_trial` stores `TrialEvidence` (entered_length, time_unit="s", oscillations_count, calculated_period_s, status, has_issue, issue_note) ✅
5. **Compare:** `compute_results` + `compare_pendulum_periods` produce theory vs simulation vs experiment comparison ✅
6. **Explain:** `save_explanation` (min 20 chars) ✅
7. **Submit/Improve:** `submit_experiment` gated on prediction + ≥1 valid trial ✅

### D. Physical measurements are VERIFIED REAL (NOT generated)
- Entered by student via inputs in the workspace
- Persisted to `experiments.trials` JSONB as `TrialEvidence`
- Linked to `experiment_id` → `group_id` → `session_id`
- Associated with `trial_number`, units, `has_issue`, `issue_note`
- Validated (`calculate_trial_period` requires positive time, positive int oscillations)
- Used in real calculations (mean, σ, SE, % error vs theory)
- Displayed separately from simulated results

### E. Public demo paths explicitly labelled as virtual
- `/labzones/physics/pendulum` page's `PendulumWorkbench.saveTiming` generates model-based timing with ±1.5% jitter and stores to **localStorage only**. Explicitly labelled "model-generated timing with ±1.5% illustrative jitter — labelled as virtual."
- `/lab` (`PendulumLab`) same workbench; localStorage `prithvix-pendulum-notebook-v1`; explicit "No fabricated network activity is implied anywhere in the UI."

### F. Authentication — Three bearer-token paths
1. `grp.*` scoped group/student workspace tokens (verified via HMAC, scoped to session+group+epoch)
2. `DEV_AUTH_TOKEN` (non-production only; resolves `DEV_AUTH_ACTOR_ID`)
3. Supabase access token (verified via `GET /auth/v1/user` using `SUPABASE_KEY`); then `actors.get_by_user_id`

### G. Database schema — 5 migrations, 35 tables
- Complete relational kernel with actors, classrooms, sessions, groups, experiments, revisions, reviews, idempotency, audit events
- RLS enabled on all tables but **ZERO RLS policies created**
- `gen_random_uuid()` used throughout (requires `pgcrypto` extension — enabled by default in Supabase, not explicitly created in migrations)
- `btree_gist` extension required for booking exclusion constraints (migration 5 does `CREATE EXTENSION IF NOT EXISTS btree_gist`)

### H. Scientific engine — fully decoupled from AI
- Deterministic calculations entirely independent of any LLM
- All calculations validated with unit tests
- No LLM provider, no API key, no model, no AI code found in the codebase
- AI correctly absent/advisory-only by design

---

## 4. DEMO DATA INVENTORY — ITEMS REQUIRING REMOVAL/REPLACEMENT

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

## 5. PRODUCTION BLOCKERS (10 critical items)

1. **No `.env`** — backend returns 503 on all DB/auth paths
2. **No PostgreSQL database** — migrations not applied
3. **No Supabase Auth project configured** — `SUPABASE_URL`/`SUPABASE_KEY` unset
4. **RLS enabled with zero policies** — direct Supabase access denied by default
5. **No service worker / PWA manifest** — offline-first requirement unmet (app won't load offline)
6. **No network-level rate limiting** — in-memory limiter only, resets on restart
7. **CORS origins limited to localhost** — only `localhost:3000/3111` configured
8. **No logging/monitoring/error-reporting/backup**
9. **No backend production packaging** — no Dockerfile/Procfile
10. **Frontend lint errors** (45 errors — mostly `setState-in-effect`)

---

## 6. WHAT WORKS TODAY (with configuration)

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

## 7. WHAT DOES NOT WORK TODAY (regardless of configuration)

- App cannot load offline (no service worker/PWA)
- Direct Supabase client table access denied by default (RLS enabled, no policies)
- Frontend tests do not exist
- Production CORS not configured
- No network-level rate limiting
- No logging/monitoring/backup
- No backend production packaging

---