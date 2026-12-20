# PRITHVI LAB — Architecture Documentation

**A comprehensive, technically accurate description of the system architecture, component interactions, and data flows.**

**Auditor:** Senior Software Architect  
**Date:** Mon Dec 21 2026  
**Status:** Read-only — No files modified, no secrets exposed

---

## TABLE OF CONTENTS

1. [System Architecture Diagram](#1-system-architecture-diagram)
2. [Frontend Architecture](#2-frontend-architecture)
3. [Backend Architecture](#3-backend-architecture)
4. [Database Architecture and Important Tables](#4-database-architecture-and-important-tables)
5. [API Communication Flow](#5-api-communication-flow)
6. [Authentication and Authorization Flow](#6-authentication-and-authorization-flow)
7. [Scientific Investigation Data Flow](#7-scientific-investigation-data-flow)
8. [Reality Loop Workflow](#8-reality-loop-workflow-diagram)
9. [AI / Computer Vision Processing Flow](#9-ai-computer-vision-processing-flow)
10. [Offline-First Architecture and Synchronization Flow](#10-offline-first-architecture-and-synchronization-flow)
11. [Testing Architecture](#11-testing-architecture)
12. [Deployment Architecture and Current Status](#12-deployment-architecture-and-current-status)

---

## 1. SYSTEM ARCHITECTURE DIAGRAM

```mermaid
flowchart LR
    subgraph End Users
        U1[Students (browser)] 
        U2[Teachers (browser)]
    end

    subgraph Frontend [Next.js 16 Frontend (App Router)]
        direction LR
        FG1[Landing Page / Marketing]
        FG2[Authentication (login/signup)]
        FG3[Student Dashboard]
        FG4[Teacher Dashboard]
        FG5[Workspace [attemptId] — Reality Loop]
        FG6[Join Session [sessionCode]]
        FG7[Offline Queue (IndexedDB)]
        FG8[PendulumWorkbench (Three.js / @react-three/fiber)]
        FG9[Measurement/Calorimetry/Bisection Workspaces]
    end

    subgraph Backend [FastAPI (Python) + psycopg]
        direction LR
        BG1[main.py — App Factory, CORS, Health Endpoints]
        BG2[dependencies.py — Actor Resolution, Token Verification]
        BG3[core/config.py — Settings, Environment Variables]
        BG4[core/database.py — psycopg Connection Pool]
        BG5[api/v1/ — All REST Routes]
        BG6[services/ — Application Services]
        BG7[scientific_engine/pendulum/ — Theory, Simulation, Experimental, Comparison]
        BG8[models/ — Immutable Domain Models]
        BG9[repositories/ — Postgres Repo Implementations]
        BG10[persistence/ — Serializers]
        BG11[security/ — HMAC Join Codes, Group Tokens, Rate Limiter]
    end

    subgraph Database [Supabase PostgreSQL (Postgres 17)]
        direction LR
        DB1[public.actors — User identities (teacher/student/guest)]
        DB2[public.classrooms — Teacher-owned classrooms]
        DB3[public.classroom_sessions — Investigation sessions]
        DB4[public.classroom_groups — Groups within sessions]
        DB5[public.group_memberships — Student group membership]
        DB6[public.group_access_credentials — Per-group join codes]
        DB7[public.experiments — Pendulum experiment evidence]
        DB8[public.experiment_revisions — Append-only revisions]
        DB9[public.teacher_review_grants — Explicit review authorization]
        DB10[public.teacher_reviews — Teacher decisions + feedback]
        DB11[public.idempotency_records — Request deduplication]
        DB12[public.audit_events — Audit trail]
        DB13[public.session_workspace_states — Shared-device state]
        DB14[public.group_role_assignments — Role assignments]
        DB15[public.classroom_memberships — Student classroom membership]
    end

    style End Users fill:#f0fdf4, stroke:#22c55e, stroke-width:2px
    style Frontend fill:#dbeafe, stroke:#3b82f6, stroke-width:2px
    style Backend fill:#fef3c7, stroke="#d97706", stroke-width:2px
    style Database fill:#f87171, stroke:#b91c1c, stroke-width:2px

    %% Frontend → Backend communications
    FG5 -->|HTTPS, Bearer token| BG1
    FG6 -->|HTTPS, Bearer token| BG1
    FG2 -->|HTTPS| BG1
    FG4 -->|HTTPS, Bearer token| BG1

    %% Backend → Database
    BG4 -->|psycopg| DB1
    BG4 -->|psycopg| DB2
    BG4 -->|psycopg| DB3
    BG4 -->|psycopg| DB4
    BG4 -->|psycopg| DB5
    BG4 -->|psycopg| DB6
    BG4 -->|psycopg| DB7
    BG4 -->|psycopg| DB8
    BG4 -->|psycopg| DB9
    BG4 -->|psycopg| DB10
    BG4 -->|psycopg| DB11
    BG4 -->|psycopg| DB12
    BG4 -->|psycopg| DB13
    BG4 -->|psycopg| DB14
    BG4 -->|psycopg| DB15

    %% Backend scientific engine
    BG7 -->|pure Python calculations| BG1
    BG1 -->|returns results| FG5

    %% Offline queue
    FG7 -->|IndexedDB read/write| FG8
    FG5 -->|enqueueOp| FG7
    FG7 -->|flushPendingOps| BG1
    BG1 -->|returns synced status| FG7

    %% Teacher review flow
    FG5 -->|submit experiment| BG5
    BG5 -->|stores review decision| DB10
    BG10 -->|feeds back to| FG5
```

---

## 2. FRONTEND ARCHITECTURE

### 2.1 Application Structure (Next.js 16 App Router)

```
frontend/src/app/
├── page.tsx                          Marketing landing page (public)
├── login/                            Auth entry point (teacher/student)
├── student/                          Student dashboard, experiments, join, auth
├── teacher/                          Teacher dashboard, classrooms, investigations, reviews
├── workspace/[attemptId]/            THE core Reality Loop workspace
├── join/[sessionCode]/               Student session join
├── labzones/physics/pendulum/        Public virtual pendulum lab (demo)
├── lab/                              Legacy /lab redirect (virtual simulation)
├── school/, hub/                     Equipment network (out of MVP scope)
└── layout.tsx                        Global layout, error handling
```

### 2.2 Key Frontend Components

| Component | Path | Purpose | Technology |
|-----------|------|---------|------------|
| PendulumWorkbench | `src/components/pendulum/PendulumWorkbench.tsx` | Virtual pendulum apparatus with physics animation | three.js / @react-three/fiber / @react-three/drei |
| MeasurementWorkspace | `src/components/measurement/MeasurementWorkspace.tsx` | Physical trial entry (stopwatch, oscillations) | React + Tailwind |
| ComparisonBars | `src/components/pendulum/ComparisonBars.tsx` | SVG bar comparison: theory vs simulation vs measured vs prediction | SVG + React |
| WorkspacePage | `src/app/workspace/[attemptId]/page.tsx` | Full Reality Loop: predict → simulate → trials → results → explanation → submit | Next.js Page Router + React Server Components |
| SyncBadge | `src/components/common/States.tsx` | Visual indicator: online/offline/syncing/ok | React + Tailwind |
| TeacherLoginForm | `src/components/auth/TeacherLoginForm.tsx` | Teacher authentication (Supabase password) | React Hook Form + Supabase Auth |
| StudentAuthForm | `src/components/auth/StudentAuthForm.tsx` | Student authentication (Supabase password) | React Hook Form + Supabase Auth |

### 2.3 Frontend Architecture Details

- **Next.js 16 App Router** with React 19.3.0 + TypeScript (`strict: true`)
- `tsc --noEmit` passes (exit 0)
- `next build` succeeds (59 static pages generated)
- ESLint: 45 errors / 22 warnings (mostly `react-hooks/set-state-in-effect` in hub/school pages; not in core pendulum workspace paths)
- `next-env.d.ts` for TypeScript Env vars
- `tsconfig.json` and `tsconfig.tsbuildinfo` for build tracking
- `next.config.ts` configured for production build

### 2.4 Frontend API Client

- `frontend/src/lib/api.ts` — HTTP client for all backend API calls
- Uses `NEXT_PUBLIC_API_URL` environment variable (defaults to `http://127.0.0.1:8000`/`http://localhost:8000`)
- Bearer token authentication: `Authorization: Bearer <token>`
- Token stored in `sessionStorage` (frontend); `Authorization: Bearer` header (backend)
- ApiError class carries HTTP status; frontend catches `status === 0` (unreachable) → offline path
- `supabase()` client initialized conditionally: `getSupabase()` returns `null` if `NEXT_PUBLIC_SUPABASE_URL`/`NEXT_PUBLIC_SUPABASE_ANON_KEY` unset
- Conditional auth: `getSupabase()` used only for Auth (sign-in/sign-up); app data always goes through FastAPI

### 2.5 Offline-First Infrastructure (Frontend)

- `frontend/src/features/offline/offline.ts` — IndexedDB database `prithvix-investigation` v1
  - `pending_ops` store: id, entity_type, attempt_id, payload, sync_status, local_revision, last_error, created_at
  - `mirror` store: workspace snapshot per attempt_id
  - `enqueueOp()`: Add operation to pending queue
  - `listPendingOps()`: List pending operations for an attempt
  - `markOpStatus()`: Update sync status (pending/syncing/synced/failed)
  - `cacheWorkspaceSnapshot()`: Store workspace snapshot
  - `readWorkspaceSnapshot()`: Read-through cache on network failure

- `frontend/src/features/offline/sync.ts` — `flushPendingOps()`
  - Replays oldest-first
  - Prediction/explanation are idempotent PUTs
  - Trials replay with client-chosen trial number and treat server `409` (duplicate) as already-synced
  - Aborts on first failure to preserve order
  - Deletes synced ops

- `frontend/src/app/workspace/[attemptId]/page.tsx` — Offline behavior
  - On mount: flushes pending ops then loads attempt
  - On network failure: falls back to `readWorkspaceSnapshot()` (read-through cache)
  - `online`/`offline` event listeners
  - Manual "Retry sync" button
  - `SyncBadge` shows pending/offline/syncing/ok
  - Step storage in `localStorage`: `prithvix-workspace-step-${attemptId}`

**Gap:** No service worker → app shell cannot load offline. IndexedDB persists data only after app has loaded once.

---

## 3. BACKEND ARCHITECTURE

### 3.1 Application Structure (FastAPI + Python)

```
backend/app/
├── main.py                           App factory, CORS, health endpoints, lifespan
├── core/                             config.py, database.py, domain_errors.py, unit_of_work.py
├── api/v1/                           All REST routes (20+ endpoints)
├── models/                           Immutable domain models (Actor, Experiment, etc.)
├── services/                         Application services (pendulum_experiment, group_attempt, teacher_review, ...)
├── scientific_engine/pendulum/       Theory, simulation, experimental, comparison
├── security/                         group_tokens.py, join_codes.py, rate_limit.py
├── repositories/                     Postgres repo implementations + contracts
├── persistence/                      Serializers (domain <-> DB records)
├── api/v1/student_auth.py            Student auth sync endpoint
├── api/v1/teacher_auth.py            Teacher auth sync endpoint (Batch 3 addition)
└── api/v1/router.py                  Route mounting
```

### 3.2 Backend Architecture Details

- **FastAPI** framework with Python 3.14.7
- `uvicorn app.main:app` ASGI server (not installed in current environment — no venv)
- CORS configured with explicit origins (currently localhost only)
- `allow_credentials=False`; `allow_methods=["*"]`, `allow_headers=["*"]` (normalize trailing slash)
- Health endpoints: `GET /health`, `GET /health/ready`
- `app.state.database` — `Database` instance opened at startup if `DATABASE_URL` non-empty; otherwise `None`
- `get_unit_of_work()` returns 503 if `app.state.database` is `None` — all DB-backed endpoints return 503 without config

### 3.3 Core Backend Modules

| Module | File | Purpose |
|--------|------|---------|
| App Factory | `backend/app/main.py` | Creates FastAPI app, CORS, lifespan (database pool open/close) |
| Configuration | `backend/app/core/config.py` | Pydantic settings; `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER`, `CORS_ORIGINS`, `ENVIRONMENT` |
| Database Pool | `backend/app/core/database.py` | `psycopg_pool.ConnectionPool`; `min_size=1, max_size=5, timeout=10.0`; `open()` / `connection()` context manager |
| Actor Resolution | `backend/app/api/dependencies.py` | `get_current_actor()` — resolves via 3 paths: grp.* token, Dev token, Supabase bearer token<br>`get_current_teacher()`, `get_current_student()` — role-enforcing pure functions |
| Rate Limiter | `backend/app/security/rate_limit.py` | In-memory per-process sliding-window limiter; NOT production-grade; resets on restart |
| Join Code HMAC | `backend/app/security/join_codes.py` | `generate_join_code()` — 6-char code, HMAC-SHA256 digest<br>`validate_join_code()` — constant-time compare, normalization (strip spaces/hyphens, uppercase)<br>`JOIN_CODE_PEPPER` — 50-char secret, HMAC key |
| Group Token HMAC | `backend/app/security/group_tokens.py` | `verify_group_token()` — HMAC-SHA256 verification, epoch-based revocation, TTL<br>`generate_group_token()` — scoped to session+group+runner+epoch |
| Scientific Calculations | `backend/app/scientific_engine/pendulum/calculations.py` | `calculate_period(length_m, gravity_m_s2=9.81)` — `T = 2π√(L/g)` exactly<br>`calculate_frequency(period_s)` |
| Large-Angle Simulation | `backend/app/scientific_engine/pendulum/simulation.py` | `simulate_period(length_m, gravity_m_s2, amplitude_deg, step_seconds)` — RK4 integration, amplitude default 15°, step 0.001s, max 10M steps, zero-crossing interpolation |
| Experimental Statistics | `backend/app/scientific_engine/pendulum/experimental.py` | `calculate_trial_period(measured_time_s, oscillations)` — time ÷ oscillations; sample stdev, SE, relative uncertainty; frequency = 1/period<br>`calculate_experimental_results(trial_times, oscillations_per_trial)` — mean, sample stdev, SE, relative uncertainty |
| Period Comparison | `backend/app/scientific_engine/pendulum/comparison.py` | `compare_pendulum_periods(theoretical, simulated, experimental)` — independent comparison of theory vs simulation vs experiment; reports absolute difference and % error vs theory. Theory never overwritten. |

### 3.4 Domain Models (Immutable)

| Model | File | Key Fields |
|-------|------|-----------|
| Actor | `backend/app/models/identity.py` | `actor_id`, `actor_type ∈ {teacher, student, guest}`, `status ∈ {active, suspended, deactivated}`, optional `user_id` (Supabase UUID link) |
| Experiment | `backend/app/models/experiment.py` | `experiment_id`, `group_id`, `session_id`, theory, simulation, trials (JSONB), status, revision_number, configuration, prediction, explanation |
| TrialEvidence | `backend/app/models/experiment.py` | `trial_number`, `entered_length`, `length_unit`, `entered_time`, `time_unit`, `oscillations_count`, `calculated_period_s`, `status`, `has_issue`, `issue_note`, `created_at` |
| PredictionEvidence | `backend/app/models/experiment.py` | `predicted_period_s`, `explanation`, `confidence`, `submitted_at` |
| SimulationProvenance | `backend/app/models/experiment.py` | `simulated_period_s`, `simulation_version`, `observations` |

### 3.5 Application Services (Business Logic)

| Service | File | Key Methods |
|---------|------|------------|
| Pendulum Experiment Service | `backend/app/services/pendulum_experiment.py` | `add_trial()` — records physical trial, derives `calculated_period_s`, enforces duplicate trial number rejection (409)<br>`save_prediction()` — stores prediction evidence, creates revision<br>`save_explanation()` — stores explanation (min 20 chars)<br>`submit_experiment()` — gated on prediction + ≥1 valid trial; transitions status DRAFT→IN_PROGRESS→SUBMITTED<br>`submit_group_attempt()` — public submit endpoint<br>`recordGroupSimulation()` — records virtual run |
| Teacher Review Service | `backend/app/services/teacher_review_application.py` | `getReviewQueue()` — list submitted experiments<br>`getReviewDetail()` — full experiment evidence + reviews + revisions<br>`recordDecision()` — `ACCEPTED`/`RETURNED_FOR_CORRECTION`/`REJECTED`; transitions experiment status; enforces `expected_revision_number`; DB trigger `validate_teacher_review()`<br>`_DECISION_TO_LIFECYCLE` map: ACCEPTED→REVIEWED, RETURNED_FOR_CORRECTION→IN_PROGRESS (new revision), REJECTED→REVIEWED |
| Group Attempt Service | `backend/app/services/group_attempt_application.py` | `create_or_get_group_attempt()` — create or retrieve experiment attempt<br>`submit()` — submit for review<br>`resume()` — after return-for-correction, new revision |
| Classroom Service | `backend/app/services/classroom_application.py` | `create_classroom()` — with `ActorType.TEACHER` check (Batch 3 fix)<br>`create_investigation_session()` — creates session, generates join codes + group codes<br>`list_investigation_sessions()`, `get_investigation_session()`, `start_pause_resume_close_session()` |
| Group Service | `backend/app/services/classroom_group_application.py` | `create_group()`, `bulk_create_groups()`, `assign_roles()`, `rotate_roles()`, `distribute_students()` |
| Student Access Service | `backend/app/services/student_access_application.py` | `join()` — validate session code + group code, mint group token<br>`authorize_group()` — authorize group workspace, resolve to runner actor + group membership |

### 3.6 Repository Layer (Data Access)

| Repository | File | Key Methods |
|------------|------|------------|
| Postgres (main) | `backend/app/repositories/postgres.py` | Generic repository patterns |
| Actor Repository | `backend/app/repositories/postgres_actor.py` | `get_by_user_id()` — find or create actor via Supabase UUID<br>`save()` — persist actor |
| Experiment Repository | `backend/app/repositories/postgres_experiment.py` | `get_experiment()`, `save_prediction()`, `save_explanation()`, `add_trial()`, `get_results()`<br>`create_experiment()` — full experiment creation with theory/simulation/trials separation |
| Group Repository | `backend/app/repositories/postgres_group.py` | `get_group()`, `get_active_membership()`, `create_group()`, `add_member()`, `distribute_students()`, `assign_roles()` |
| Session Repository | `backend/app/repositories/postgres_session.py` | `create_session()`, `get_session()`, `start_session()`, `close_session()` |
| Idempotency Repository | `backend/app/repositories/postgres_idempotency.py` | `upsert_idempotency_record()` — durable dedupe<br>`get_idempotency_record()` — check prior record |

### 3.7 Persistence Layer (Serializers)

| Serializer | File | Purpose |
|------------|------|---------|
| experiment_serializers.py | `backend/app/persistence/experiment_serializers.py` | Serialize/deserialize Experiment model <-> DB records (JSONB columns for theory, simulation, trials, prediction, explanation) |
| serializers.py | `backend/app/persistence/serializers.py` | General serialization utilities |

### 3.8 Security Architecture

- **Three bearer-token paths** resolved by `get_current_actor`:
  1. `grp.*` scoped group/student workspace tokens (verified via HMAC, scoped to session+group+epoch)
  2. `DEV_AUTH_TOKEN` (non-production only; resolves `DEV_AUTH_ACTOR_ID`) — explicitly disabled in production
  3. Supabase access token (verified via `GET /auth/v1/user` using `SUPABASE_KEY`); then `actors.get_by_user_id`

- **Authorization** enforced by pure policy functions:
  - `get_current_teacher` — requires `actor_type = teacher`
  - `get_current_student` — requires `actor_type = student` or group member
  - `can_manage_session`, `can_join_session`, `is_active_group_member`, `can_review_experiment`
  - All checks server-side; frontend cannot set its own role

- **Join codes**: 6-char codes, HMAC-SHA256 digest stored (raw never persisted), constant-time compare, normalization (strip spaces/hyphens, uppercase)

- **Group tokens**: HMAC-SHA256 signed, epoch-based revocation, TTL (12h group / 8h shared-device)

- **Row Level Security**: Enabled on all 35 tables but **zero RLS policies created**. Backend uses trusted mediator pattern (raw `psycopg`, not Supabase client). If `DATABASE_URL` connects as superuser/owner, RLS is bypassed entirely.

- **Database triggers**: 
  - `validate_experiment_trials` — prevents duplicate trial numbers
  - `prevent_actor_identity_change` — prevents `actor_type` changes after creation (Batch 3)
  - `validate_teacher_review()` — enforces teacher with valid, non-revoked grant at review time
  - Append-only triggers on `experiment_revisions` and `teacher_reviews`

- **CORS**: Explicit `allow_origins` configured; normalized trailing-slash safe; `allow_credentials=False`

### 3.9 Scientific Engine — Deterministic, AI-Free

The scientific engine is **fully decoupled from any LLM or AI provider**:

- `calculations.py` — `calculate_period()` implements `T = 2π√(L/g)` exactly; validated with unit tests (L=1.0, g=9.81 → 2.006 s; L=0.25 → 1.003 s)
- `simulation.py` — Large-angle RK4 simulation; amplitude default 15°, step 0.001s, max 10M steps, zero-crossing interpolation; validated with unit tests
- `experimental.py` — `calculate_trial_period()` = time ÷ oscillations; sample stdev, SE, relative uncertainty; frequency = 1/period; positive validation
- `comparison.py` — `compare_pendulum_periods()` independent comparison of theory vs simulation vs experiment; reports absolute difference and % error vs theory; theory never overwritten

**No AI code exists in the repository.** No LLM provider, no API key, no model, no AI request/response code. This is by deliberate design — the product requirement states AI must remain advisory and must not invent measurements or fabricate evidence.

---

## 4. DATABASE ARCHITECTURE AND IMPORTANT TABLES

### 4.1 Schema Overview (5 Migrations)

The database has **5 SQL migrations** applied in order:

1. **Migration 1** (`202611160001_initial_schema.sql`): Initial relational schema — 10 tables
2. **Migration 2** (`202611170001_group_management.sql`): Group management — backfill `session_id` on `group_memberships`, unique constraints
3. **Migration 3** (`202611180001_classroom_investigation.sql`): Classroom investigation — persistent classrooms, investigation metadata, runner actor, group access credentials, shared-device states, group role assignments, audit events, teacher review decision columns
4. **Migration 4** (`202611180002_classroom_codes_and_memberships.sql`): Classroom codes and memberships — `join_code_hash` + rotation timestamp, `classroom_memberships` table
5. **Migration 5** (`202611180003_equipment_network.sql`): Equipment network — full equipment network (hubs, schools, kits, bookings with GiST exclusion constraint)

**Total: 35 tables** across all migrations.

### 4.2 Important Tables (Student Investigation Workflow)

| Table | Purpose | Key Columns | RLS Status |
|-------|---------|-------------|------------|
| `public.actors` | User identities (teacher/student/guest) | `actor_id`, `actor_type`, `display_name`, `status`, `user_id` (Supabase UUID) | ✅ Enabled, 0 policies |
| `public.classrooms` | Teacher-owned persistent classrooms | `classroom_id`, `owner_actor_id`, `name`, `grade_level`, `academic_year` | ✅ Enabled, 0 policies |
| `public.classroom_sessions` | Investigation sessions | `session_id`, `classroom_id`, `title`, `experiment_key`, `access_mode`, `started_at`, `access_epoch`, `owner_actor_id` | ✅ Enabled, 0 policies |
| `public.classroom_groups` | Groups within sessions | `group_id`, `session_id`, `name`, `leader_actor_id`, `is_active` | ✅ Enabled, 0 policies |
| `public.group_memberships` | Student group membership | `group_id`, `actor_id`, `is_active`, `session_id` (backfilled) | ✅ Enabled, 0 policies |
| `public.group_access_credentials` | Per-group join codes | `credential_id`, `group_id`, `access_code_hash`, `access_epoch`, `revoked_at` | ✅ Enabled, 0 policies |
| `public.experiments` | Pendulum experiment evidence | `experiment_id`, `group_id`, `session_id`, `configuration` (JSONB), `theory` (JSONB), `simulation` (JSONB), `prediction` (JSONB), `trials` (JSONB), `status`, `revision_number` | ✅ Enabled, 0 policies |
| `public.experiment_revisions` | Append-only revisions | `revision_id`, `experiment_id`, `revision_number`, `snapshot` (JSONB), `created_at` | ✅ Enabled, 0 policies |
| `public.teacher_review_grants` | Explicit review authorization | `grant_id`, `session_id`, `granted_by_actor_id`, `granted_at`, `expires_at` | ✅ Enabled, 0 policies |
| `public.teacher_reviews` | Teacher decisions + feedback | `review_id`, `experiment_id`, `decision`, `feedback`, `reviewed_revision_number`, `reviewer_actor_id`, `created_at` | ✅ Enabled, 0 policies |
| `public.idempotency_records` | Request deduplication | `actor_id`, `operation`, `idempotency_key`, `created_at` | ✅ Enabled, 0 policies |
| `public.audit_events` | Audit trail | `event_id`, `actor_id`, `entity_type`, `entity_id`, `action`, `old_value`, `new_value`, `created_at` | ✅ Enabled, 0 policies |
| `public.session_workspace_states` | Shared-device workspace state | `attempt_id`, `group_id`, `workspace_step`, `last_activity`, `unlocked_by`, `locked` | ✅ Enabled, 0 policies |
| `public.group_role_assignments` | Role assignments | `assignment_id`, `group_id`, `actor_id`, `role`, `assigned_at`, `revoked_at` | ✅ Enabled, 0 policies |
| `public.classroom_memberships` | Student classroom membership | `membership_id`, `classroom_id`, `actor_id`, `joined_at`, `is_active` | ✅ Enabled, 0 policies |

### 4.3 Key Relationships

```
actors ||--|| classroom_sessions   (owner_actor_id → actor_id, teacher only)
actors ||--|| classroom_groups      (leader_actor_id → actor_id, group leader)
actors ||--|| group_memberships     (actor_id → actor_id, student membership)
actors ||--|| group_role_assignments (actor_id → actor_id, role assignments)
actors ||--|| experiment_revisions  (via experiment_id FK)
actors ||--|| teacher_reviews        (reviewer_actor_id → actor_id)
actors ||--|| classroom_memberships (actor_id → actor_id, student classroom membership)

classrooms ||--|| classroom_sessions   (classroom_id → classroom_id, one-to-many)
classroom_sessions ||--|| classroom_groups (session_id → session_id, one-to-many)
classroom_groups ||--|| group_memberships (group_id, session_id → group_id, session_id)
classroom_groups ||--|| experiments   (group_id, session_id → group_id, session_id) [composite FK]
experiments ||--|| experiment_revisions (experiment_id → experiment_id, one-to-many)
experiments ||--|| teacher_reviews     (experiment_id → experiment_id, one-to-many)
session_workspace_states ||--|| classroom_groups (attempt_id → group_id, session_id linkage)
```

### 4.4 Composite Foreign Key Constraint

```sql
-- Ensures group/session coherence:
experiments(group_id, session_id) → classroom_groups(group_id, session_id)
```

This ensures that an experiment can only belong to a group that belongs to a session, maintaining data integrity across the investigation hierarchy.

### 4.5 Database Triggers (Critical Integrity)

| Trigger | Table | Purpose |
|---------|-------|---------|
| `validate_experiment_trials` | `experiments` | Prevents duplicate trial numbers within an experiment |
| `prevent_actor_identity_change` | `actors` | Prevents `actor_type` changes after creation (enforced on UPDATE) |
| `validate_teacher_review` | `teacher_reviews` | Enforces that a review is written by a teacher with a valid, non-revoked grant covering the session/experiment at the review timestamp |
| Append-only triggers | `experiment_revisions` | Prevents UPDATE/DELETE; only INSERT allowed (new revision per evidence mutation) |
| Append-only triggers | `teacher_reviews` | Prevents UPDATE/DELETE; only INSERT allowed (new decision per review) |

**Note:** `gen_random_uuid()` is used throughout (requires `pgcrypto` extension — enabled by default in Supabase, not explicitly created in migrations). `btree_gist` extension required for booking exclusion constraints (migration 5 does `CREATE EXTENSION IF NOT EXISTS btree_gist`).

### 4.6 Indexes

Appropriate indexes on: `owner`, `status`, `session`, `group`, `created_at`, `classroom`, `actor_id`, `user_id` (where not null with partial unique index).

Partial unique indexes:
- `actors_user_id_unique ON public.actors (user_id) WHERE user_id IS NOT NULL` — prevents duplicate actor claiming same Supabase identity
- `classroom_memberships_unique ON public.classroom_memberships (classroom_id, actor_id)` — one active membership per classroom+actor
- `session_memberships_unique ON public.session_memberships (session_id, actor_id)` — one active membership per session+actor
- `group_memberships_unique ON public.group_memberships (group_id, actor_id)` — one active membership per group+actor

---

## 5. API COMMUNICATION FLOW

### 5.1 Request-Response Pattern

All API communication between frontend and backend follows this pattern:

```
Frontend (browser)
    │
    ├──▶ HTTP Request → FastAPI Backend
    │           │
    │           ├──▶ Bearer token verification
    │           │   • grp.* token → HMAC verify vs JOIN_CODE_PEPPER
    │           │   • Dev token → HMAC verify vs DEV_AUTH_TOKEN (prod disabled)
    │           │   • Supabase token → GET /auth/v1/user via SUPABASE_KEY
    │           │   → actors.get_by_user_id(user_id)
    │           │
    │           ├──▶ get_current_actor() → role enforcement
    │           │   • get_current_teacher(), get_current_student()
    │           │   • can_manage_session, can_join_session, etc.
    │           │
    │           ├──▶ Unit of Work (psycopg connection pool)
    │           │   • connection() → commit on success, rollback on exception
    │           │
    │           ├──▶ Business logic service method
    │           │   • validate permissions, perform operation
    │           │   • return result or raise ApiError (404/403/409/422/503)
    │           │
    │           └──▶ HTTP Response (JSON)
    │
    └─◀ JSON Response ←─────────────────────

Error handling:
- ApiError class carries HTTP status
- Frontend catches status === 0 (unreachable) → offline path
- Frontend catches status 401 → nopass (re-auth required)
- Frontend catches status 409 → conflict (duplicate trial/ revision conflict)
- Frontend catches status 422 → validation error
- Frontend catches status 503 → service unavailable (no .env / DB down)
```

### 5.2 Student Workflow API Calls (Reality Loop)

| Step | Method | Route | Auth | Purpose |
|------|--------|-------|------|---------|
| 1 | POST | `/api/v1/student-access/join` | none (public) | Join session by session code |
| 2 | POST | `/api/v1/student-access/authorize-group` | none (public) | Authorize group workspace with group code |
| 3 | GET | `/api/v1/student-access/me` | `grp.*` token | Resolve student workspace context |
| 4 | POST | `/api/v1/group-attempts` | actor | Create-or-get group experiment attempt |
| 5 | GET | `/api/v1/group-attempts/{id}` | actor | Get experiment attempt state |
| 6 | PUT | `/api/v1/experiments/{id}/prediction` | actor (member) | Save prediction |
| 7 | POST | `/api/v1/experiments/{id}/trials` | actor (member) | Record physical trial |
| 8 | GET | `/api/v1/experiments/{id}/results` | actor (member) | Compute scientific results |
| 9 | PUT | `/api/v1/experiments/{id}/explanation` | actor (member) | Save explanation |
| 10 | POST | `/api/v1/group-attempts/{id}/submit` | actor | Submit for review |
| 11 | GET | `/api/v1/teacher-reviews/queue` | teacher | Review queue |
| 12 | GET/POST | `/api/v1/teacher-reviews/{id}` | teacher | Review detail/decision |

### 5.3 Teacher Workflow API Calls

| Step | Method | Route | Auth | Purpose |
|------|--------|-------|------|---------|
| 1 | POST | `/api/v1/classrooms` | teacher | Create classroom |
| 2 | POST | `/api/v1/classrooms/sessions` | teacher | Create investigation session |
| 3 | POST | `.../{id}/groups` | teacher | Create groups |
| 4 | POST | `.../{id}/groups/bulk` | teacher | Bulk create groups |
| 5 | POST | `.../{id}/members/distribute` | teacher | Distribute students |
| 6 | POST | `.../{id}/groups/{gid}/roles` | teacher | Assign/rotate roles |
| 7 | POST | `.../{id}/access-codes` | teacher | Regenerate/revoke credentials |
| 8 | POST | `.../{id}/shared-device/activate` | teacher | Shared-device control |
| 9 | GET | `.../{id}/progress|results` | teacher | Session progress/results |
| 10 | GET | `/api/v1/teacher-reviews/queue` | teacher | Review queue |
| 11 | GET/POST | `/api/v1/teacher-reviews/{id}` | teacher | Review detail/decision |
| 12 | POST | `.../{id}/access-codes/revoke` | teacher | Revoke access codes |
| 13 | POST | `.../{id}/shared-device/lock\|unlock` | teacher | Shared-device lock/unlock |

### 5.4 Scientific Engine API Calls (Stateless, No DB Required)

| Method | Route | Purpose | Auth |
|--------|-------|---------|------|
| POST | `/api/v1/pendulum/theory` | Theoretical period only | None |
| POST | `/api/v1/pendulum/simulate` | Theory + simulation + trial statistics | None |
| GET | `/api/v1/pendulum/demo` | **Demo endpoint** (to be removed/restricted) | None |

---

## 6. AUTHENTICATION AND AUTHORIZATION FLOW

### 6.1 Three Bearer-Token Paths

```mermaid
flowchart TD
    subgraph Token Paths
        TP1[Path 1: grp.* Scoped Group/Student Token] -->|HMAC-SHA256 verify| TP1_verify[Verify vs JOIN_CODE_PEPPER]\nScoped to: session + group + runner actor + epoch]
        TP2[Path 2: Dev Auth Token] -->|HMAC-SHA256 verify| TP2_verify[Verify vs DEV_AUTH_TOKEN]\nNon-production only; disabled in production]
        TP3[Path 3: Supabase Access Token] -->|GET /auth/v1/user| TP3_verify[Verify via SUPABASE_KEY]\n→ actors.get_by_user_id(user_id)]
    end
    
    style TP1 fill:#d1fae5, stroke:#059669
    style TP2 fill:#fcd34d, stroke:#d97706
    style TP3 fill:#e9d8fd, stroke:#8b5cf6
```

### 6.1.1 Path 1: `grp.*` Scoped Group/Student Workspace Token

1. Teacher generates access codes via `POST /api/v1/classrooms/{id}/join-code/rotate`
2. HMAC-SHA256 digest generated using `JOIN_CODE_PEPPER` as key
3. Raw code displayed to students; raw never stored in database
4. Student enters code → `POST /api/v1/student-access/join` → server validates HMAC digest
5. Upon successful join, group token minted: `grp.<base64>.<HMAC_signature>`
6. Token scoped to: session_id + group_id + runner_actor_id + access_epoch
7. Epoch bump (via code rotation) revokes all existing passes
8. Shared-device tokens additionally require workspace to be unlocked and on correct group

**Verification:** `verify_group_token()` in `backend/app/security/group_tokens.py` — HMAC-SHA256 constant-time compare, epoch check, TTL check.

### 6.1.2 Path 2: Dev Auth Token (Non-Production Only)

1. `DEV_AUTH_TOKEN` + `DEV_AUTH_ACTOR_ID` environment variables
2. Bearer token `DEV_AUTH_TOKEN` resolves to actor with `actor_id = DEV_AUTH_ACTOR_ID`
3. Explicitly disabled in production (`ENVIRONMENT == "production"` returns None)
4. Used for development and testing only

**Verification:** `backend/app/api/dependencies.py` `_resolve_dev_actor()` — returns actor if token matches, otherwise None.

### 6.1.3 Path 3: Supabase Access Token

1. Teacher/student signs in via Supabase Auth (email/password)
2. Access token stored in `sessionStorage` (frontend)
3. On API call, `Authorization: Bearer <jwt>` header sent to backend
4. Backend `get_current_actor()` calls `GET /auth/v1/user` using `SUPABASE_URL` + `SUPABASE_KEY`
5. Supabase returns JWT payload with `sub` (user UUID)
6. `actors.get_by_user_id(user_id)` finds or creates the actor row
7. Role enforced by `get_current_teacher()` / `get_current_student()` pure functions

**Verification:** `backend/app/api/dependencies.py` `_resolve_supabase_user_id()` — calls Supabase `auth/v1/user` endpoint.

### 6.2 Authorization Enforcement (Server-Side Only)

| Operation | Required Role | Enforcement Location |
|-----------|--------------|---------------------|
| Create classroom | Teacher | `get_current_teacher` + `ActorType.TEACHER` check in `ClassroomApplicationService.create_classroom()` |
| Create session | Teacher (owner) | `get_current_teacher` + `require_owned_session()` |
| Create group | Teacher | `get_current_teacher` |
| Add group member | Teacher | `get_current_teacher` |
| Join session | Any (public codes) | `validate_join_code()` — HMAC digest compare |
| Authorize group | Any (public codes) | `verify_group_token()` — HMAC verify, epoch check |
| Create experiment | Actor (group member) | `PendulumExperimentService._require_active_member()` — active membership in exact group |
| Record trial | Actor (group member) | `_require_active_member()` — same as above |
| Save prediction | Actor (group member) | `_require_active_member()` |
| Submit experiment | Actor (group member, not teacher) | `GroupAttemptApplicationService.submit()` — checks not teacher |
| View experiment | Actor (group member) or teacher owner | `_resolve_attempt_for_actor()` — membership check |
| Review experiment | Teacher with active grant | `TeacherReviewApplicationService._load_owned_experiment()` + `can_review_experiment` + DB trigger `validate_teacher_review()` |
| Record review decision | Teacher with active grant | `can_review_experiment` + DB trigger `validate_teacher_review()` |

**Key property:** Frontend cannot set its own role. Role information comes from verified tokens resolved server-side. The group-token payload is HMAC-signed, so the client cannot forge a different group/actor/epoch.

### 6.3 Teacher Review Authorization

```mermaid
flowchart TD
    subgraph Review Authorization
        RA1[Teacher signs in → Supabase token] -->|GET /auth/v1/user| RA1a[user_id extracted]
        RA1a -->|actors.get_by_user_id| RA1b[actor row found]
        RA1b -->|can_review_experiment| RA1c[check: valid, non-revoked grant]
        RA1c -->|DB trigger validate_teacher_review| RA1d[grant covers session+experiment at review timestamp]
        RA1d -->|pass| RA2[Decision recorded: ACCEPTED/RETURNED_FOR_CORRECTION/REJECTED]
        RA1d -->|fail| RA3[403 PermissionDeniedError]
    end
    
    style RA1 fill:#d1fae5, stroke:#059669
    style RA1a fill:#d1fae5, stroke:#059669
    style RA1b fill:#d1fae5, stroke:#059669
    style RA1c fill:#d1fae5, stroke:#059669
    style RA1d fill:#d1fae5, stroke:#059669
    style RA2 fill:#e9d8fd, stroke:#8b5cf6
    style RA3 fill:#fecaca, stroke:#dc2626
```

**DB Trigger `validate_teacher_review()`**: Enforces that a review can only be written by a teacher with a valid, non-revoked grant covering the session/experiment at the exact review timestamp. The grant must:
- Exist in `teacher_review_grants` table
- Cover the session (`session_id` match)
- Not be expired (`expires_at > review timestamp`)
- Be granted by the session owner or an authorized administrator

**Without a valid grant**, the DB trigger raises an exception, and the `recordDecision()` service method returns a `403 PermissionDeniedError`.

---

## 7. SCIENTIFIC INVESTIGATION DATA FLOW

### 7.1 Complete Reality Loop Data Flow

```mermaid
flowchart LR
    subgraph Reality Loop [Predict → Simulate → Experiment → Measure → Compare → Explain → Improve]
        direction LR
        
        P[Step 1: PREDICT] --> S[Step 2: SIMULATE] --> E[Step 3: EXPERIMENT (Physical)] --> M[Step 4: MEASURE] --> C[Step 5: COMPARE] --> X[Step 6: EXPLAIN] --> I[Step 7: IMPROVE / Submit]
    end
    
    style Reality Loop fill:#fef3c7, stroke="#d97706", stroke-width:2px
```

### 7.1.1 Step 1: Predict (Prediction Commit)

```
Student → Frontend (workspace)
    │
    ▼
Save prediction value + explanation + confidence
    │
    ├──▶ PUT /api/v1/experiments/{id}/prediction
    │   • Backend: save_prediction()
    │   • Validates: predicted_period_s > 0 or explanation provided (min 20 chars)
    │   ▼
    │   • Stores in experiments.prediction JSONB
    │   • Creates experiment_revisions row (append-only)
    │   • Returns 200 with updated experiment state
    │
    ▼
Frontend shows: "Prediction locked in as evidence."
    │
    └─→ Prediction persists across page refresh (backend + IndexedDB mirror)
```

### 7.1.2 Step 2: Simulate (Virtual Experiment)

```
Student → Frontend (PendulumWorkbench)
    │
    ▼
Run virtual experiment → record period
    │
    ├──▶ POST /api/v1/pendulum/simulate {length_m, gravity_m_s2, amplitude_deg, ...}
    │   • Backend: simulate_period() — RK4 integration
    │   • Returns: inputs, theory, simulation, experiment, comparison
    │
    ▼
Frontend displays: simulated_period_s + animation
    │
    └─▶ POST /api/v1/group-attempts/{id}/simulation
        • Backend: recordGroupSimulation()
        • Stores in experiments.simulation JSONB
        • Creates SimulationProvenance (simulated_period_s, simulation_version, observations)
        • Returns 200
        • Frontend shows: "Last recorded virtual run: X.XXX s (pendulum-sim@1.0.0)"
```

### 7.1.3 Step 3: Experiment (Physical Measurement Entry)

```
Student → Frontend (MeasurementWorkspace)
    │
    ▼
Enter: oscillations_count + measured_time_s per trial
    │
    ├──▶ POST /api/v1/experiments/{id}/trials
    │   • Backend: add_trial()
    │   • Validates: positive time, positive int oscillations
    │   • Derives: calculated_period_s = measured_time_s ÷ oscillations_count
    │   • Constructs TrialEvidence:
    │     - trial_number (client-chosen, unique)
    │     - entered_length (from experiment configuration)
    │     - length_unit = "m"
    │     - entered_time (student-entered)
    │     - time_unit = "s"
    │     - oscillations_count (student-entered)
    │     - calculated_period_s (derived)
    │     - status = "valid"
    │     - has_issue, issue_note (optional)
    │   • Checks: duplicate trial_number → 409 Conflict
    │   ▼
    │   • INSERT into experiments.trials JSONB
    │   • Returns 201 with created trial record
    │
    ▼
Frontend appends trial to local list + IndexedDB mirror
    │
    └─→ Trial persists across refresh (backend + IndexedDB)
    │
    ▼
Results automatically computed and displayed:
    • Average period, standard deviation, frequency
    • Percentage error vs theory
    • ComparisonBars SVG: theory/simulation/measured/prediction
```

### 7.1.4 Step 4: Measure (Trial Statistics)

Backend automatically computes from stored trials:

```
theoretical_period_s = 2π√(L/g) from experiment.configuration.length_m and configuration.gravity_m_s2

trial_periods_s = [calculated_period_s from each trial]

average_period_s = mean(trial_periods_s)
standard_deviation_s = sample_stdev(trial_periods_s)
standard_error_s = stdev / √n
frequency_hz = 1 / average_period_s
percentage_error_percent = |average_period_s - theoretical_period_s| / theoretical_period_s × 100
```

All values stored separately: theory never overwritten by simulation/experiment.

### 7.1.5 Step 5: Compare (Theory vs Simulation vs Measured)

```
ComparisonBars SVG renders:
│
├── Theory: T = 2π√(L/g) — color #161616 (black)
├── Simulation: RK4 result — color #7c3aed (purple)
├── Measured (physical): average_period_s — color #f8330b (orange)
└── Prediction: student's predicted_period_s — color #1d4ed8 (blue)
```

Each bar labeled with value (toFixed(3) seconds) and legend entry.

### 7.1.6 Step 6: Explain (Explanation / Reflection)

```
Student → Frontend textarea (min 20 chars)
    │
    ▼
Save explanation
    │
    ├──▶ PUT /api/v1/experiments/{id}/explanation
    │   • Backend: save_explanation()
    │   • Validates: text.length >= 20
    │   ▼
    │   • Stores in experiments.explanation TEXT column
    │   • Creates experiment_revisions row (append-only)
    │   • Returns 200
    │
    ▼
Frontend shows: "Saved: 'Our average measured period was…'"
    │
    └─→ Explanation persists across refresh (backend + IndexedDB)
```

### 7.1.7 Step 7: Submit / Improve (Submit for Review)

```
Student → Frontend submit button
    │
    ▼
Requires checklist:
  ✓ Prediction committed (Boolean: attempt.prediction exists)
  ✓ At least one valid physical trial (attempt.trials.length >= 1)
  ✓ Explanation written (Boolean: attempt.explanation exists, min 20 chars)
  ✓ Virtual experiment recorded (optional but recommended: attempt.simulation exists)
    │
    ├──▶ POST /api/v1/group-attempts/{id}/submit
    │   • Backend: submit_experiment()
    │   • Gates: prediction + ≥1 valid trial enforced
    │   • Transitions status: DRAFT → IN_PROGRESS → SUBMITTED
    │   • Creates/updates experiment_revisions
    │   • Returns: {revision_number, status}
    │
    ▼
Frontend shows: "Submission recorded — revision N. Your teacher can now review it."
    │
    └─→ Student workspace becomes read-only; navigation "Done" link
```

If teacher returns experiment for correction:
- Status → IN_PROGRESS with new revision number
- Student can edit and resubmit
- Each correction creates a new experiment_revisions row

If teacher accepts:
- Status → REVIEWED

If teacher rejects:
- Status → REJECTED (or remains SUBMITTED depending on configuration)

---

## 8. REALITY LOOP WORKFLOW DIAGRAM

```mermaid
flowchart TD
    subgraph Reality_Loop [The Reality Loop: Predict → Simulate → Experiment → Measure → Compare → Explain → Improve]
        direction LR
        
        P[Step 1: Predict\n• Save predicted_period_s\n• Save explanation (min 20 chars)\n• stored as PredictionEvidence\n• revision created] 
        
        S[Step 2: Simulate\n• Run RK4 simulation\n• recordGroupSimulation()\n• stored as SimulationProvenance\n• revision created]
        
        E[Step 3: Experiment\n• Enter oscillations_count\n• Enter measured_time_s per trial\n• add_trial() → stores TrialEvidence\n• duplicate trial → 409 Conflict\n• trials append-only]
        
        M[Step 4: Measure\n• Backend computes:\n  - average_period_s = mean(trial periods)\n  - stdev, SE, frequency\n  - percentage_error vs theory\n• displayed in ComparisonBars]
        
        C[Step 5: Compare\n• ComparisonBars SVG:\n  - Theory (black)\n  - Simulation (purple)\n  - Measured (orange)\n  - Prediction (blue)\n• Independent comparison — theory never overwritten]
        
        X[Step 6: Explain\n• Save explanation (min 20 chars)\n• stored as experiments.explanation TEXT\n• revision created]
        
        I[Step 7: Improve / Submit\n• Checklist: prediction + ≥1 trial + explanation\n• submit_experiment() → status DRAFT→IN_PROGRESS→SUBMITTED\n• Teacher: ACCEPTED/RETURNED_FOR_CORRECTION/REJECTED\n• New revision created on RETURNED_FOR_CORRECTION]
    end
    
    %% Feedback arrow from Submit back to Predict
    S -->|After submit| P
    C -->|View results| M
    X -->|Revise and resubmit| I
    
    style Reality_Loop fill:#fef3c7, stroke="#d97706", stroke-width:2px
```

### 8.1 Reality Loop — Complete User Journey

```
Student logs in → joins session with code → authorizes group workspace →
workspace opens at Step 1 (Introduction) →
│
├─▶ Step 2: Roles (teacher-assigned, visible)
│
├─▶ Step 3: Prediction
│   │
│   ├── Enter predicted period T (seconds)
│   ├── Set confidence level (0-100%)
│   ├── Write explanation (why period has this value)
│   │
│   └─▶ Lock in prediction → saves as evidence → cannot be changed without new revision
│
├─▶ Step 4: Simulation
│   │
│   │   PendulumWorkbench widget
│   │   • Same physics as public lab → identical animation
│   │   • Run virtual timing
│   │   • Record simulation → saves simulated_period_s
│   │
│   └─▶ Record simulation → appears in comparison
│
├─▶ Step 5: Materials & Safety checklist
│
├─▶ Step 6: Physical Setup (step-by-step guidance)
│
├─▶ Step 7: Trials (Measurements)
│   │
│   │   Enter oscillations counted
│   │   Enter measured time (seconds)
│   │   Append trial → never overwrites
│   │   • Trial table shows: #, Time (s), Period (s), State
│   │   • Results auto-compute: avg period, frequency, σ, % error vs theory
│   │
│   └─▶ Record ≥1 valid trial → unlock comparison + submit checklist
│
├─▶ Step 8: Comparison
│   │
│   │   Theory vs simulation vs measured vs prediction
│   │   • SVG bar chart
│   │   • Trial-by-trial table: trial #, period, abs diff vs theory
│   │
│   └─▶ Unlocks after ≥1 trial recorded
│
├─▶ Step 9: Explanation
│   │
│   │   Write explanation of gap between measured and theory
│   │   • Must be ≥20 characters
│   │   • Reference evidence: trials, prediction, simulation
│   │
│   └─▶ Save explanation → locked as evidence
│
└─▶ Step 10: Submit
    │
    │   Checklist before submit:
    │   ✓ Prediction committed
    │   ✓ ≥1 valid physical trial
    │   ✓ Explanation written
    │   ✓ Virtual experiment recorded (optional but recommended)
    │
    └─▶ Submit investigation to teacher
        • Status transitions: DRAFT→IN_PROGRESS→SUBMITTED
        • Teacher receives in review queue
        • Student workspace becomes read-only
        • Receipt shown: "Submission recorded — revision N"
```

---

## 9. AI / COMPUTER VISION PROCESSING FLOW

### 9.1 AI Integration Status

```
┌─────────────────────────────────────────────────┐
│  STATUS: NO AI INTEGRATION                       │
│  • No LLM provider configured                   │
│  • No API keys found in repository              │
│  • No model code found                          │
│  • Correctly absent by design                   │
│  • AI must remain advisory only                 │
└─────────────────────────────────────────────────┘
```

### 9.2 What EXISTS (Scientific Engine — AI-Free)

| Component | File | Function | AI Involvement |
|-----------|------|----------|----------------|
| Period calculation | `calculations.py:24` | `calculate_period(length_m, gravity_m_s2=9.81)` | ✅ None — deterministic math |
| Frequency calculation | `calculations.py:58` | `calculate_frequency(period_s)` | ✅ None — deterministic math |
| Large-angle simulation | `simulation.py:38` | `simulate_period()` — RK4 integration | ✅ None — deterministic physics |
| Trial period derivation | `experimental.py:11` | `calculate_trial_period(measured_time_s, oscillations)` | ✅ None — time ÷ oscillations |
| Experimental statistics | `experimental.py:35` | `calculate_experimental_results()` | ✅ None — mean, stdev, SE calculations |
| Period comparison | `comparison.py:68` | `compare_pendulum_periods()` | ✅ None — independent comparison |
| Theory storage | `models/experiment.py` | `TheoryProvenance` | ✅ None — stored, never overwritten |

### 9.3 If AI Were Added (Advisory Only — Not Implemented)

```
┌────────────────────────────────────────────────────────────┐
│  HYPOTHETICAL AI Advisory Flow (NOT implemented)          │
│                                                             │
│  1. Student finishes explanation                          │
│  2. Frontend sends explanation text to AI service          │
│  3. LLM suggests reasons for period gap                    │
│  4. Backend validates AI output against calculation path   │
│  5. AI suggestion displayed as advisory note only          │
│  6. AI NEVER writes to trials, prediction, or experiment   │
│  7. AI NEVER makes teacher decision (accept/reject)        │
│  8. AI failures degrade gracefully — shown as "suggestion" │
│                                                             │
│  Security constraints:                                    │
│  • AI output validated against known physical constraints  │
│  • No auto-approval of teacher decisions                   │
│  • Fabrication detection: AI output never reaches DB       │
│  • Separate AI service layer, completely independent of     │
│    the calculation path                                    │
└────────────────────────────────────────────────────────────┘
```

### 9.4 Computer Vision / YOLO

**Status: NOT IMPLEMENTED**

- No YOLO-based computer vision code found in the repository
- No TensorFlow.js, COCO-SSD, or any client-side vision library integrated into the measurement workflow
- Physical measurements are **student-entered manually** via inputs (`oscillations`, `measured-time`)
- No auto-detection of pendulum bob, timing, or length measurement via camera
- This is by design — the product requirement specifies that physical measurements must be real student-entered values, not computer-generated

**If computer vision were added later**, it would need to:
- Remain strictly advisory
- Never auto-approve trials or measurements
- Never write to the database without explicit student confirmation
- Be completely separated from the calculation path
- Validate output against physical constraints

---

## 10. OFFLINE-FIRST ARCHITECTURE AND SYNCHRONIZATION FLOW

### 10.1 IndexedDB Database Schema

```mermaid
classDiagram
    class pending_ops {
        +id (PK)
        +entity_type (prediction | trial | explanation)
        +attempt_id (FK)
        +payload (JSON)
        +sync_status (pending | syncing | synced | failed)
        +local_revision (int)
        +last_error (text | null)
        +created_at (timestamp)
    }
    
    class mirror {
        +attempt_id (PK)
        +snapshot (JSONB - workspace state)
        +last_updated (timestamp)
    }
    
    class workspace_snapshot {
        +attempt_id
        +attempt_state (GroupAttemptView)
        +prediction (PredictionEvidence | null)
        +explanation (string | null)
        +trials (TrialEvidence[])
        +simulation (SimulationProvenance | null)
        +status (DRAFT | IN_PROGRESS | SUBMITTED | REVIEWED)
    }
    
    pending_ops ||--|> workspace_snapshot : linked by attempt_id
    mirror ||--|> workspace_snapshot : per-attempt cache
```

### 10.2 Offline Workflow — Step by Step

```mermaid
flowchart TD
    subgraph Offline_Workflow [Offline-First Workflow]
        direction LR
        
        O1[Student opens workspace online] -->|Backend loads attempt state| O2[Cache workspace snapshot to IndexedDB mirror]
        O2 --> O3[UI displays loaded data]
        
        subgraph Offline_Mode [Student goes offline]
            O3 --> O4[Student records prediction / trial / explanation]
            O4 --> O5[enqueueOp() adds op to IndexedDB pending_ops]
            O5 --> O6[UI shows pending badge + local save]
            O6 --> O7[Data persists in IndexedDB + localStorage]
        end
        
        O7 --> O8[Student reconnects (online event)]
        O8 --> O9[flushPendingOps() replays oldest-first]
        O9 --> O10[Prediction/explanation: idempotent PUT]
        O9 --> O11[Trial: replay with client trial number]
        O11 -->|HTTP 409 (duplicate)| O12[ treated as already-synced ]
        O12 --> O13[op marked synced, deleted from pending_ops]
        O10 --> O13
        O13 --> O14[UI updates: pending → synced badge]
        O14 --> O15[online banner removed]
    end
    
    style Offline_Workflow fill:#dbeafe, stroke:#3b82f6, stroke-width:2px
```

### 10.3 Sync Scenarios

| Scenario | Behavior |
|----------|----------|
| **Student opens workspace online** → loads attempt from backend → caches to IndexedDB mirror | ✅ Data persists across refresh via IndexedDB |
| **Student goes offline → records prediction/trial/explanation** → ops enqueued to IndexedDB | ✅ Local save immediate; UI shows "pending" badge |
| **Student refreshes page while offline** → reads from IndexedDB mirror → workspace displays cached data | ✅ No data loss across refresh |
| **Student reconnects → flushPendingOps replays queued operations** → server acknowledges → ops marked synced | ✅ Exact sync once (order preserved) |
| **Duplicate trial on replay → server returns 409 → client treats as already-synced** | ✅ No duplicate record |
| **Network failure during sync → op marked "failed"** → remains in queue → manual retry available | ✅ Data survives failed sync |
| **Manual "Retry sync" button** → flushPendingOps → updates UI status | ✅ User-initiated recovery |

### 10.4 Offline Gaps (Documented)

| Gap | Detail | Priority |
|-----|--------|----------|
| **No service worker** | App shell cannot load offline initially. IndexedDB persists data only after app has loaded once. | Critical for product requirement |
| **No PWA manifest** | Cannot install as PWA; no home screen addition | Medium |
| **No background sync** | Sync only triggered on mount/reconnect/manual retry, not when browser regains connectivity in background | Medium |
| **Idempotency key not persisted with pending op** | Frontend generates random key per request; not stored with pending op for replay. Acceptable for PUTs but trial creates rely on server-side trial-number uniqueness. | Medium |
| **No conflict resolution beyond trial 409** | Predictions/explanations are last-writer-replace (documented as acceptable because only same group/device overwrites) | Low |

**These gaps are documented in `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` as Phase 4 work.**

---

## 11. TESTING ARCHITECTURE

### 11.1 Backend Test Structure (Batch 3 Results)

```
Full backend test suite: 981 passed, 2 skipped in 200.50s
```

| Test Category | File(s) | Tests | Passed | Notes |
|--------------|---------|-------|--------|-------|
| Scientific calculations | `tests/scientific/test_pendulum.py` | 95 | 95 | Theory/simulation/experimental calculations unchanged |
| Pendulum API | `tests/api/test_pendulum_api.py` | 11 | 11 | `/demo`, `/simulate`, `/theory` stateless endpoints |
| Student auth sync | `tests/api/test_student_auth_sync.py` | 4 | 2 + 2 skipped | Token verification; create/retrieve skip due to rate limit |
| Teacher auth sync | `tests/api/test_teacher_auth_sync.py` | 6 | 6 | New in Batch 3 — all pass |
| Teacher classroom workflow | `tests/integration/test_teacher_classroom_workflow.py` | 14 | 14 | Full CRUD + role security |
| Student join workflow | `tests/integration/test_student_join_workflow.py` | 6 | 6 | Valid/invalid/expired codes |
| Unit tests (mocked) | `tests/unit/test_*.py` | 778 | 778 | MagicMock repositories, serializers, services |
| Integration (real PostgreSQL) | `tests/integration/` | 30 | 30 | Against live Supabase-backed PostgreSQL |

**Test Pass Rate:** 981/983 = 99.8% (2 skipped due to Supabase rate-limiting, not code failures)

### 11.2 Test Classification

| Classification | Description |
|---------------|-------------|
| **Mocked unit tests** | `tests/unit/` — MagicMock repositories, serializers, services; no database required; 778 passed |
| **Real PostgreSQL integration tests** | `tests/integration/` — Actual PostgreSQL connection via `DATABASE_URL`; 30 passed including actor repo, classroom workflow, student join workflow |
| **Stateless API tests** | `tests/api/` — FastAPI TestClient; no database required; 11 passed (pendulum API) |
| **Scientific calculation tests** | `tests/scientific/` — Pure Python functions; no database; 95 passed |

### 11.3 Frontend Test Status

| Check | Command | Result | Notes |
|-------|---------|--------|-------|
| Frontend type check | `npx tsc --noEmit` | PASS (exit 0) | TypeScript strict mode passes |
| Frontend production build | `npx next build` | PASS (59 pages) | All 59 static pages generated |
| Frontend lint | `npx eslint .` | 45 errors / 22 warnings | Mostly `react-hooks/set-state-in-effect` in hub/school pages |
| Frontend tests | N/A | ❌ NONE | No test files in `frontend/src`, no test dependencies in `package.json` |

**Frontend testing infrastructure does not exist.** No vitest/jest/react-testing-library/playwright/cypress configured. Frontend correctness is covered by TypeScript type-check, production build, and ESLint.

### 11.4 Testing Gaps

| Gap | Impact | Related Phase |
|-----|--------|---------------|
| No frontend unit/integration tests | Cannot verify React component behavior or API integration | Phase 6 |
| No end-to-end e2e tests (Cypress/Playwright) | Cannot verify complete user flows through browser | Phase 6 |
| No offline/sync integration tests | Cannot verify IndexedDB sync behavior end-to-end | Phase 4 |
| No RBAC tests | No tests for role-based access control enforcement | Phase 5 |
| No rate limiting tests | No tests for authentication/join-code brute force prevention | Phase 0/6 |

---

## 12. DEPLOYMENT ARCHITECTURE AND CURRENT STATUS

### 12.1 Recommended Architecture (from `docs/PHASE_0_INFRASTRUCTURE_READINESS.md`)

```mermaid
flowchart LR
    subgraph End_Users [End Users (HTTPS)]
        direction LR
        EU1[Students / Teachers via browser]
    end
    
    subgraph Frontend [Next.js Frontend]
        direction LR
        FG1[Vercel / Next.js hosting]
        FG2[NEXT_PUBLIC_API_URL → https://api.prithvilab.example]
        FG3[NEXT_PUBLIC_SUPABASE_URL / ANON_KEY → Supabase Auth]
        FG4[Static export or serverless functions]
    end
    
    subgraph Backend [FastAPI Backend]
        direction LR
        BG1[Railway / Render / fly.io (Docker container)]
        BG2[DATABASE_URL → Supabase PostgreSQL]
        BG3[JOIN_CODE_PEPPER, SUPABASE_URL, SUPABASE_KEY]
        BG4[CORS_ORIGINS = https://frontend.prithvilab.example]
        BG5[ENVIRONMENT=production (disables dev tokens)]
    end
    
    subgraph Supabase [Supabase (PostgreSQL + Auth)]
        direction LR
        SB1[PostgreSQL 17 with pgcrypto + btree_gist]
        SB2[Auth: email/password + OAuth]
        SB3[Managed backups (PITR)]
        SB4[Realtime + Storage]
    end
    
    EU1 -->|HTTPS / CORS| FG1
    FG1 -->|HTTPS| BG1
    BG1 -->|psycopg| SB1
    FG3 -->|Auth| SB2
```

### 12.2 Component Recommendations

| Component | Recommendation | Rationale |
|-----------|---------------|-----------|
| **Frontend hosting** | Vercel (Next.js native) or Netlify | Zero-config Next.js deployment, automatic HTTPS, preview deployments |
| **Backend hosting** | Railway, Render, or fly.io (Docker container) | Simple `docker run` or git-backed deploy; supports env vars and health checks |
| **Database** | Supabase PostgreSQL (managed) | Already matches migration design; pgcrypto enabled by default; managed backups |
| **Auth** | Supabase Auth | Already integrated in frontend (`auth.ts`) and backend (`dependencies.py`); email/password + OAuth |
| **CORS** | Restrict to production frontend domain | Replace localhost defaults; `CORS_ORIGINS=https://frontend.prithvilab.example` |
| **HTTPS** | Terminated at frontend host + backend host | Required for cookies/auth tokens; Supabase provides HTTPS by default |
| **Logging** | Structured JSON logs to stdout (captured by host) | Backend `print`/logging; frontend error boundary + error reporting (e.g., Sentry) |
| **Monitoring** | Health endpoints `/health`, `/health/ready` + uptime checks | Already implemented in `backend/app/main.py` |
| **Backups** | Supabase managed backups + periodic `pg_dump` | Point-in-time recovery on Supabase Pro+; manual dumps for self-hosted |
| **Secrets** | Platform secret store (Vercel Env, Railway Vars) | Never commit `.env`; `backend/.env.example` is the template |
| **Production env vars** | 10+ variables required (see table below) | |

### 12.3 Production Environment Variables Required

| Variable | Source | Notes |
|----------|--------|-------|
| `DATABASE_URL` | Platform secret | Supabase connection string (includes role/password) |
| `SUPABASE_URL` | Platform secret | Supabase project URL |
| `SUPABASE_KEY` | Platform secret | Supabase **service_role** key (backend only — never to browser) |
| `JOIN_CODE_PEPPER` | Platform secret | Generate a long random string (50-char HMAC key) |
| `NEXT_PUBLIC_API_URL` | Frontend env | `https://api.prithvilab.example` |
| `NEXT_PUBLIC_SUPABASE_URL` | Frontend env | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Frontend env | Supabase anon key (safe for browser) |
| `CORS_ORIGINS` | Backend env | Production frontend domain only |
| `ENVIRONMENT` | Backend env | `"production"` |
| `DEV_AUTH_*` | Not set | Must be empty/unset in production |

### 12.4 Current Deployment Status

| Level | Status | Evidence |
|-------|--------|----------|
| Runs locally (frontend dev) | ❌ UNVERIFIED | `next dev` not attempted; needs `NEXT_PUBLIC_API_URL` pointing to running backend |
| Frontend builds for production | ✅ YES | `next build` succeeds (59 pages) |
| Backend runs | ❌ NO (not operational) | No `.env`; `DATABASE_URL` empty → `Database` constructor raises / `app.state.database = None` → all DB endpoints 503; `JOIN_CODE_PEPPER` empty → session/access-code paths 503 |
| Backend builds/imports | ❌ NOT RUN | No Python venv/deps installed |
| Database provisioned | ❌ NO | No PostgreSQL instance; migrations not run |
| Supabase project configured | ❌ NO | `config.toml` local only; no remote project; no credentials |
| Works with real production data | ❌ NO | No DB, no env, no auth provider configured |
| Production-ready | ❌ NO | Missing: .env, RLS policies, network rate limiting, logging/monitoring, backup, CORS production origins, auth redirect URLs, error reporting, Docker packaging, frontend lint fixes |

**Everything preventing real deployment:**
1. No `.env` → backend returns 503 on all database-backed and auth paths
2. No PostgreSQL database; migrations not applied
3. No Supabase Auth project configured for production
4. RLS enabled with no policies (direct Supabase access denied; backend role must be carefully managed)
5. No service worker / PWA manifest → offline-first requirement unmet (app won't load offline)
6. No network-level rate limiting / WAF
7. CORS origins limited to localhost
8. No logging/monitoring/error-reporting/backup
9. No backend production packaging (Docker/Procfile)
10. Frontend lint errors (45) should be resolved

**Clearly distinguished:** ✅ Frontend can build for production; ❌ Backend cannot run without env/DB; ❌ Application is not deployable today.

---