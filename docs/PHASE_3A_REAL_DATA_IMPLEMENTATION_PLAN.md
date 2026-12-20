# PRITHVI LAB — Phase 3A Real Data Implementation Plan

**Implementation planning document — no source code modified in this phase.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Fri Dec 18 2026
**Status:** PLANNING COMPLETE — ready for implementation execution

---

## Infrastructure Status (Verified Complete)

| Item | Status | Evidence |
|------|--------|----------|
| Supabase PostgreSQL provisioned | ✅ PASS | Connected via `DATABASE_URL` |
| All 5 migrations applied | ✅ PASS | 35 tables, RLS enabled on all |
| Backend dependencies installed | ✅ PASS | `psycopg_pool` installed (was missing) |
| Backend `/health/ready` | ✅ PASS | Returns `{"status":"ready","database":"connected"}` |
| Backend `.env` configured | ✅ PASS | `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER`, `ENVIRONMENT`, `CORS_ORIGINS` |
| Frontend `.env.local` configured | ✅ PASS | `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` |

---

## 1. Current Implementation Status

### Architecture

| Layer | Technology | Status |
|-------|-----------|--------|
| Frontend | Next.js 16 + React 19 + TypeScript | Built successfully |
| Backend | FastAPI + psycopg_pool | Running, health endpoints pass |
| Database | PostgreSQL 17 (Supabase) | 35 tables, all migrations applied |
| Auth | Supabase Auth (email/password) | Configured, `.env` has keys |
| Offline storage | IndexedDB (raw, no service worker) | Implemented in workspace |

### What Already Works (Real Backend Integration)

The following workflows are **already connected to real backend APIs** with persistence to PostgreSQL:

| Workflow | Frontend Component | Backend Endpoint | DB Tables |
|----------|-------------------|-----------------|-----------|
| Student registration/login | `StudentAuthForm` | Supabase Auth + `syncStudentProfile` | `actors` (via Supabase Auth) |
| Teacher login | `TeacherLoginForm` | Supabase Auth | `actors` |
| Join session + authorize group | `studentJoin`/`studentAuthorizeGroup` | `POST /api/v1/student-access/join\|authorize-group` | `classroom_sessions`, `group_access_credentials` |
| Student dashboard | `StudentDashboardPage` | `GET /api/v1/student/dashboard\|progress\|assignments` | `classrooms`, `classroom_memberships`, `experiments` |
| View assigned experiments | `StudentExperimentDetailPage` | `GET /api/v1/student/experiments/{id}` | `experiments`, `groups` |
| Create investigation session | `NewInvestigationPage` | `POST /api/v1/investigation-sessions` | `classroom_sessions`, `classroom_groups` |
| Create groups/access codes | `NewInvestigationPage` | `POST .../groups`, `POST .../access-codes` | `classroom_groups`, `group_access_credentials` |
| Create-or-get pendulum attempt | `WorkspacePage` | `POST /api/v1/group-attempts` | `experiments` |
| Record physical trials | `WorkspacePage` | `POST /api/v1/experiments/{id}/trials` | `experiments.trials` JSONB |
| Save prediction | `WorkspacePage` | `PUT /api/v1/experiments/{id}/prediction` | `experiments.prediction` |
| Save explanation | `WorkspacePage` | `PUT /api/v1/experiments/{id}/explanation` | `experiments.explanation` |
| Compute scientific results | `WorkspacePage` | `GET /api/v1/experiments/{id}/results` | Computed from `experiments.trials` |
| Submit for review | `WorkspacePage` | `POST /api/v1/group-attempts/{id}/submit` | `experiments.status` |
| Teacher review queue/detail/decision | `ReviewsPage`/`[attemptId]` | `GET/POST /api/v1/teacher-reviews/...` | `teacher_reviews`, `experiment_revisions` |
| Teacher dashboard | `TeacherDashboard` | `GET /api/v1/teacher/overview` | Real aggregation |
| Teacher investigations list | `InvestigationsPage` | `GET /api/v1/investigation-sessions` | `classroom_sessions` |
| Teacher session detail | `[sessionId]` page | `GET .../progress\|results` | Real aggregation |
| Shared device activate/lock | `SessionDetailPage` | `POST .../shared-device/activate\|lock\|unlock` | `session_workspace_states` |
| Offline queue + sync | `WorkspacePage` | `flushPendingOps` → `/api/v1/experiments/.../trials\|prediction\|explanation` | IndexedDB → PostgreSQL |

### What Is Demo Data (Must Be Removed from Production)

| # | Demo Dependency | File | Current Behavior | Replacement |
|---|----------------|------|-----------------|-------------|
| D1 | `DEMO_TRIALS = [20.10, 20.20, 19.90]` | `backend/app/api/v1/pendulum.py:58` | Canned demo experiment | Remove `/demo` endpoint or gate behind dev flag |
| D2 | `GET /api/v1/pendulum/demo` route | `backend/app/api/v1/pendulum.py:112-122` | Returns canned demo experiment | Remove or restrict to admin/dev |
| D3 | Hardcoded initial trials `["20.10","20.20","19.90"]` | `frontend/src/app/lab/page.tsx:164` | Lab page loads with demo values | Initialize empty; connect to real API |
| D4 | Demo probe on mount (`/api/v1/pendulum/demo`) | `frontend/src/app/lab/page.tsx:235-269` | Probes demo endpoint on load | Remove probe; load empty state or real experiment |
| D5 | "Use simulated stopwatch" button | `frontend/src/app/lab/page.tsx:438-444` | Generates synthetic stopwatch readings | Remove or gate as simulation-only |
| D6 | Teacher demo credentials | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | Displays hardcoded email/password | Remove from production login form |
| D7 | Equipment Network demo login | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | Displays demo credentials + "DEMO DATA" stamp | Remove from landing page |
| D8 | Student demo session codes `ECJ2FZ`/`3VF3TK` | `frontend/src/app/student/login/page.tsx:87-95` | Displays hardcoded session code + group credential | Remove from student login |
| D9 | PendulumLab localStorage-only notebook | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | Observations saved to localStorage only | Connect observation recording to `/api/v1/experiments/{id}/trials` |

### What Is NOT Demo Data (Do NOT Remove)

| Item | File | Reason |
|------|------|--------|
| `G = 9.81` gravity constant | `PendulumWorkbench.tsx:22`, `calculations.py:5` | Legitimate scientific constant |
| Planet gravity values (`PLANETS`) | `PendulumWorkbench.tsx:24-28` | Legitimate scientific reference data |
| Gravity presets (Earth/Mars/Moon) | `lab/page.tsx:53-57` | Legitimate experiment setup reference |
| `is_demo` flag on equipment kits | Multiple equipment files | Legitimate metadata about physical demo kits |
| `MagicMock` in test files | `backend/tests/` | Legitimate test infrastructure |
| Scientific calculation functions | `scientific_engine/pendulum/` | Genuine application functionality |
| IndexedDB offline queue | `features/offline/` | Genuine offline-first infrastructure |

---

## 2. Workflow Dependency Map

### Workflow 1: Student Registration & Authentication

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Student signs up | `StudentAuthForm` (signup mode) | Supabase Auth `signUp` → `syncStudentProfile` POST `/api/v1/student/auth/sync` | `actors` (via Supabase Auth) | ✅ Implemented |
| Student logs in | `StudentAuthForm` (login mode) | Supabase Auth `signInWithPassword` | `actors` | ✅ Implemented |
| Session restoration | `sessionStorage` token + API calls | Validated via Supabase `/auth/v1/user` on each request | `actors` | ✅ Implemented |
| Password reset | `sendPasswordReset` | Supabase Auth `resetPasswordForEmail` | — | ✅ Implemented |

**Gap:** No backend endpoint for `POST /api/v1/student/auth/sync` exists yet — referenced in frontend but not implemented in backend routes.

### Workflow 2: Teacher Registration & Authentication

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Teacher signs in | `TeacherLoginForm` | Supabase Auth `signInWithPassword` | `actors` | ✅ Implemented |
| Dev token fallback | `verifyDevToken` | `GET /api/v1/auth/me` (verified via HMAC) | `actors` | ✅ Implemented (dev only) |

**Gap:** No backend registration endpoint for teachers exists (delegated entirely to Supabase Auth — acceptable for MVP).

### Workflow 3: Classroom Joining (Student)

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Student joins classroom | `JoinClassroomPage` → `joinStudentClassroom` | `POST /api/v1/student/classrooms/join` | `classrooms`, `classroom_memberships` | ✅ Implemented |
| View joined classrooms | `StudentDashboardPage` | `GET /api/v1/student/classrooms` | `classrooms`, `classroom_memberships` | ✅ Implemented |

### Workflow 4: Teacher Classroom Creation & Management

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Create classroom | `TeacherClassrooms` (not yet audited) | `POST /api/v1/classrooms` | `classrooms` | ✅ Backend exists |
| List classrooms | `TeacherDashboard` | `GET /api/v1/classrooms` | `classrooms` | ✅ Implemented |
| Create investigation session | `NewInvestigationPage` | `POST /api/v1/investigation-sessions` | `classroom_sessions` | ✅ Implemented |
| Start/pause/resume/close session | `SessionDetailPage` | `POST .../start\|pause\|resume\|close` | `classroom_sessions` | ✅ Implemented |
| Generate access codes | `SessionDetailPage` | `POST .../access-codes` | `group_access_credentials` | ✅ Implemented |

### Workflow 5: Student Membership & Group Assignment

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Join session by code | `studentJoin` | `POST /api/v1/student-access/join` | `classroom_sessions` (read) | ✅ Implemented |
| Authorize group | `studentAuthorizeGroup` | `POST /api/v1/student-access/authorize-group` | `group_access_credentials` (read/verify) | ✅ Implemented |
| View group members | `WorkspacePage` (via `getGroupAttempt`) | `GET /api/v1/group-attempts/{id}` | `groups`, `group_memberships` | ✅ Implemented |
| Teacher add member | `add_member` | `POST .../groups/{gid}/members` | `group_memberships`, `actors` | ✅ Backend exists |
| Teacher distribute students | `distributeStudents` | `POST .../members/distribute` | `group_memberships` | ✅ Backend exists |

### Workflow 6: Experiment Creation & Attempt Persistence

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Create-or-get attempt | `createOrGetGroupAttempt` | `POST /api/v1/group-attempts` | `experiments` | ✅ Implemented |
| View attempt state | `getGroupAttempt` | `GET /api/v1/group-attempts/{id}` | `experiments` | ✅ Implemented |
| View experiment detail | `getPendulumExperiment` | `GET /api/v1/experiments/{id}` | `experiments` | ✅ Implemented |

### Workflow 7: Physical Pendulum Trial Recording

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Enter trial time/oscillations | `WorkspacePage` trials section | `POST /api/v1/experiments/{id}/trials` | `experiments.trials` JSONB | ✅ Implemented |
| Offline trial queue | `enqueueOp({entity_type:"trial"})` | IndexedDB → sync on reconnect | IndexedDB → `experiments.trials` | ✅ Implemented |
| Trial duplicate prevention | Service layer + DB trigger | `409 Conflict` → treated as synced | `experiments.trials` | ✅ Implemented |

### Workflow 8: Scientific Calculations & Prediction Storage

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Save prediction | `savePredictionAuthed` | `PUT /api/v1/experiments/{id}/prediction` | `experiments.prediction` + `experiment_revisions` | ✅ Implemented |
| Compute results | `getPendulumResultsAuthed` | `GET /api/v1/experiments/{id}/results` | Computed from `experiments.trials` + `experiments.theory` | ✅ Implemented |
| Scientific engine | `calculations.py`, `simulation.py`, `experimental.py`, `comparison.py` | Stateless `/api/v1/pendulum/simulate\|theory` | None (computed on demand) | ✅ Implemented |

### Workflow 9: Experiment Submission

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Submit for review | `submitGroupAttempt` | `POST /api/v1/group-attempts/{id}/submit` | `experiments.status` → `submitted` + revision | ✅ Implemented (gated on prediction + ≥1 valid trial) |

### Workflow 10: Teacher Review & Feedback

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Review queue | `getReviewQueue` | `GET /api/v1/teacher-reviews/queue` | `experiments` (status=submitted) + `teacher_reviews` | ✅ Implemented |
| Review detail | `getReviewDetail` | `GET /api/v1/teacher-reviews/{id}` | Full experiment evidence + reviews + revisions | ✅ Implemented |
| Record decision | `recordReviewDecision` | `POST /api/v1/teacher-reviews/{id}/decision` | `teacher_reviews` (INSERT) + `experiments.status` transition | ✅ Implemented |
| Teacher dashboard overview | `getTeacherOverview` | `GET /api/v1/teacher/overview` | Real aggregation | ✅ Implemented |

### Workflow 11: Student Revision & Resubmission

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Return for correction | Teacher decision → `REVIEWED` → `IN_PROGRESS` | `recordReviewDecision` → `transition_experiment` | `experiments.status` → `in_progress` + new revision | ✅ Implemented |
| Resubmit after correction | `submitGroupAttempt` | `POST /api/v1/group-attempts/{id}/submit` | `experiments.status` → `submitted` + new revision | ✅ Implemented |

### Workflow 12: Offline Storage & Synchronization

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| Offline prediction entry | `enqueueOp({entity_type:"prediction"})` | IndexedDB → `PUT /api/v1/experiments/{id}/prediction` on sync | IndexedDB → `experiments.prediction` | ✅ Implemented |
| Offline trial entry | `enqueueOp({entity_type:"trial"})` | IndexedDB → `POST /api/v1/experiments/{id}/trials` on sync | IndexedDB → `experiments.trials` | ✅ Implemented |
| Offline explanation entry | `enqueueOp({entity_type:"explanation"})` | IndexedDB → `PUT /api/v1/experiments/{id}/explanation` on sync | IndexedDB → `experiments.explanation` | ✅ Implemented |
| Sync on reconnect | `flushPendingOps` | Replays pending ops in order | IndexedDB → PostgreSQL | ✅ Implemented |
| Duplicate trial prevention on sync | Server returns 409 → treated as synced | `experiments.trials` | `experiments.trials` | ✅ Implemented |

**Gap:** No service worker — app shell cannot load offline initially. IndexedDB persists data only after the app has loaded at least once.

### Workflow 13: Equipment Network (Real Records & Booking)

| Step | Frontend | Backend Endpoint | DB Tables | Status |
|------|----------|-----------------|-----------|--------|
| View equipment catalogue | `catalogue()` | `GET /api/v1/school/equipment/catalogue` | `equipment_kits` | ✅ Backend exists |
| View kit details | `getKit()` | `GET /api/v1/school/equipment/kits/{id}` | `equipment_kits`, `equipment_components` | ✅ Backend exists |
| Create booking | `createBooking()` | `POST /api/v1/school/equipment/bookings` | `equipment_bookings` | ✅ Backend exists |
| View my bookings | `listMyBookings()` | `GET /api/v1/school/equipment/bookings` | `equipment_bookings` | ✅ Backend exists |

**Status:** Backend exists but frontend pages for equipment network are partially implemented (`/school/equipment/*`, `/hub/*` routes exist). Out of MVP scope per PRD (§19.7: "This is a future module").

---

## 3. Demo Dependencies & Removal Plan

| # | Demo Dependency | File | Current Behavior | Required Replacement | Dependencies | Priority |
|---|----------------|------|-----------------|---------------------|------------|----------|
| D1 | `DEMO_TRIALS` constant | `backend/app/api/v1/pendulum.py:58` | Hardcoded `[20.10, 20.20, 19.90]` | Remove constant or gate behind `ENVIRONMENT != "production"` | None | P0 |
| D2 | `GET /api/v1/pendulum/demo` route | `backend/app/api/v1/pendulum.py:112-122` | Returns canned demo experiment | Remove route or restrict to admin/dev | None | P0 |
| D3 | Hardcoded initial trials | `frontend/src/app/lab/page.tsx:164` | `trials = ["20.10","20.20","19.90"]` | Remove hardcoded array; initialize empty | User-entered trials via real API | P0 |
| D4 | Demo probe on mount | `frontend/src/app/lab/page.tsx:235-269` | Probes `/api/v1/pendulum/demo` on mount | Remove demo probe; load empty state | `/api/v1/experiments/{id}` | P0 |
| D5 | "Use simulated stopwatch" | `frontend/src/app/lab/page.tsx:438-444` | Generates synthetic stopwatch readings | Remove button or gate as simulation-only | `/api/v1/experiments/{id}/trials` | P1 |
| D6 | Teacher demo credentials | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | Displays hardcoded email/password | Remove from production login form | None | P0 |
| D7 | Equipment Network demo login | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | Displays demo credentials + "DEMO DATA" stamp | Remove from landing page | None | P1 |
| D8 | Student demo session codes | `frontend/src/app/student/login/page.tsx:87-95` | Displays hardcoded session code `ECJ2FZ` + group credential `3VF3TK` | Remove from student login | None | P0 |
| D9 | PendulumLab localStorage notebook | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | Observations saved to localStorage only | Connect observation recording to `/api/v1/experiments/{id}/trials` | `/api/v1/experiments/{id}/trials`, IndexedDB sync | P1 |

---

## 4. Existing API Endpoint Inventory

### Student-Facing (Authenticated via Supabase bearer token or group pass)

| Method | Route | Auth | DB Tables | Status |
|--------|-------|------|-----------|--------|
| POST | `/api/v1/student-access/join` | None (public code) | `classroom_sessions` (read) | ✅ Implemented |
| POST | `/api/v1/student-access/authorize-group` | None (public code) | `group_access_credentials` (read/verify) | ✅ Implemented |
| GET | `/api/v1/student-access/me` | `grp.*` group token | `actors`, `groups`, `group_memberships` | ✅ Implemented |
| POST | `/api/v1/group-attempts` | Actor (runner/teacher) | `experiments` (INSERT) | ✅ Implemented |
| GET | `/api/v1/group-attempts/{id}` | Actor | `experiments` | ✅ Implemented |
| POST | `/api/v1/group-attempts/{id}/submit` | Actor | `experiments.status` | ✅ Implemented |
| POST | `/api/v1/group-attempts/{id}/simulation` | Actor | `experiments.simulation` | ✅ Implemented |
| POST | `/api/v1/experiments/groups/{gid}/pendulum` | Actor (member) | `experiments` (INSERT) | ✅ Implemented |
| GET | `/api/v1/experiments/{id}` | Actor (member) | `experiments` | ✅ Implemented |
| PUT | `/api/v1/experiments/{id}/prediction` | Actor (member) | `experiments.prediction` + revision | ✅ Implemented |
| POST | `/api/v1/experiments/{id}/trials` | Actor (member) | `experiments.trials` JSONB | ✅ Implemented |
| GET | `/api/v1/experiments/{id}/results` | Actor (member) | Computed from `experiments.trials` | ✅ Implemented |
| PUT | `/api/v1/experiments/{id}/explanation` | Actor (member) | `experiments.explanation` + revision | ✅ Implemented |
| GET | `/api/v1/student/dashboard` | Student account | Real aggregation | ✅ Implemented |
| GET | `/api/v1/student/experiments` | Student account | `experiments`, `groups`, `sessions` | ✅ Implemented |
| GET | `/api/v1/student/experiments/{id}` | Student account | Real experiment data | ✅ Implemented |
| GET | `/api/v1/student/assignments` | Student account | Real assignments | ✅ Implemented |
| GET | `/api/v1/student/progress` | Student account | Real history | ✅ Implemented |
| POST | `/api/v1/student/classrooms/join` | Student account | `classrooms`, `classroom_memberships` | ✅ Implemented |
| GET | `/api/v1/student/classrooms` | Student account | `classrooms`, `classroom_memberships` | ✅ Implemented |

### Teacher-Facing (Authenticated via Supabase bearer token)

| Method | Route | Auth | DB Tables | Status |
|--------|-------|------|-----------|--------|
| POST | `/api/v1/classrooms` | Teacher | `classrooms` (INSERT) | ✅ Backend exists |
| GET/PATCH | `/api/v1/classrooms/{id}` | Teacher (owner) | `classrooms` | ✅ Backend exists |
| POST | `/api/v1/classrooms/sessions` | Teacher | `classroom_sessions` (INSERT) | ✅ Implemented |
| GET/PATCH | `/api/v1/classrooms/sessions/{id}` | Teacher (owner) | `classroom_sessions` | ✅ Implemented |
| POST | `.../{id}/start\|pause\|resume\|close` | Teacher | `classroom_sessions.status` | ✅ Implemented |
| POST/GET | `.../{id}/groups` | Teacher | `classroom_groups` | ✅ Implemented |
| POST | `.../{id}/groups/bulk` | Teacher | `classroom_groups` (multiple) | ✅ Implemented |
| POST/DELETE | `.../{id}/groups/{gid}/members` | Teacher | `group_memberships`, `actors` | ✅ Backend exists |
| POST | `.../{id}/members/distribute` | Teacher | `group_memberships` | ✅ Backend exists |
| POST/GET | `.../{id}/groups/{gid}/roles` | Teacher | `group_role_assignments` | ✅ Backend exists |
| POST/GET | `.../{id}/access-codes` | Teacher | `group_access_credentials` | ✅ Implemented |
| POST | `.../{id}/shared-device/activate\|switch\|lock\|unlock\|state` | Teacher | `session_workspace_states` | ✅ Implemented |
| GET | `.../{id}/progress\|results` | Teacher | Real aggregation | ✅ Implemented |
| GET | `/api/v1/teacher-reviews/queue` | Teacher | `experiments` (status=submitted) + `teacher_reviews` | ✅ Implemented |
| GET/POST | `/api/v1/teacher-reviews/{id}` | Teacher | `teacher_reviews` (INSERT) + `experiments.status` | ✅ Implemented |
| GET | `/api/v1/teacher/overview` | Teacher | Real aggregation | ✅ Implemented |

### Scientific Engine (Stateless — No Database Required)

| Method | Route | Auth | Status |
|--------|-------|------|--------|
| POST | `/api/v1/pendulum/simulate` | None | ✅ Implemented |
| POST | `/api/v1/pendulum/theory` | None | ✅ Implemented |
| GET | `/api/v1/pendulum/demo` | None | ❌ **DEMO — remove** |

### Missing Endpoints (Identified Gaps)

| Endpoint | Purpose | Needed For |
|----------|---------|------------|
| `POST /api/v1/student/auth/sync` | Sync student profile after Supabase signup | Student registration flow (`syncStudentProfile` in frontend calls this) |
| `GET /api/v1/student/experiments` | List assigned experiments (referenced in frontend but backend route exists at `/api/v1/student/experiments`) | Student experiment browsing |
| `GET /api/v1/student/auth/sync` | Sync student profile | Student registration |

---

## 5. Database Table Mapping

| Table | Purpose | Used by Student | Used by Teacher | Offline Sync |
|-------|---------|-----------------|---------------|--------------|
| `public.actors` | User identities | ✅ Auth identity | ✅ Auth identity | No |
| `public.classrooms` | Persistent classrooms | ✅ View | ✅ Create/manage | No |
| `public.classroom_memberships` | Student classroom membership | ✅ View | ✅ Manage | No |
| `public.classroom_sessions` | Investigation sessions | ✅ Join | ✅ Create | No |
| `public.classroom_groups` | Groups within sessions | ✅ View | ✅ Create/manage | No |
| `public.group_memberships` | Student group membership | ✅ View | ✅ Manage | No |
| `public.group_access_credentials` | Per-group join codes | ✅ Authorize | ✅ Generate | No |
| `public.session_workspace_states` | Shared-device workspace state | ✅ Activate/switch | ✅ Lock/unlock | No |
| `public.group_role_assignments` | Group roles | ✅ View | ✅ Assign/rotate | No |
| `public.experiments` | Pendulum experiment evidence | ✅ Create/view/edit | ✅ View | ✅ Yes (pending_ops) |
| `public.experiment_revisions` | Immutable experiment revisions | ✅ View | ✅ View | No (server-side only) |
| `public.teacher_review_grants` | Explicit teacher review authorization | ❌ | ✅ Create/manage | No |
| `public.teacher_reviews` | Teacher review decisions | ❌ | ✅ Record | No |
| `public.idempotency_records` | Durable request deduplication | ✅ Internal | ✅ Internal | No (server-side only) |
| `public.audit_events` | Audit trail | ✅ Internal | ✅ Internal | No (server-side only) |

**No new tables required.** All workflows supported by existing schema.

---

## 6. Missing Backend Functionality

| # | Missing Item | File | Priority | Description |
|---|-------------|------|----------|-------------|
| M1 | `POST /api/v1/student/auth/sync` | `backend/app/api/v1/student_auth.py` (new) | P0 | Frontend `syncStudentProfile()` calls this but no backend route exists |
| M2 | RLS policies on all 35 tables | `supabase/migrations/` | P1 | RLS enabled but zero policies; backend is trusted mediator (acceptable for MVP) |
| M3 | `DEMO_TRIALS` removal | `backend/app/api/v1/pendulum.py:58` | P0 | Hardcoded demo data in production API |
| M4 | `/api/v1/pendulum/demo` removal | `backend/app/api/v1/pendulum.py:112-122` | P0 | Demo endpoint returns canned data |

---

## 7. Missing Frontend Integration

| # | Missing Item | File | Priority | Description |
|---|-------------|------|----------|-------------|
| F1 | Remove `/demo` probe on mount | `frontend/src/app/lab/page.tsx:235-269` | P0 | Loads canned demo data on page load |
| F2 | Remove hardcoded initial trials | `frontend/src/app/lab/page.tsx:164` | P0 | `trials = ["20.10","20.20","19.90"]` |
| F3 | Remove "Use simulated stopwatch" | `frontend/src/app/lab/page.tsx:438-444` | P1 | Generates synthetic stopwatch readings |
| F4 | Connect PendulumLab localStorage to API | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | P1 | Observations stored only in localStorage |
| F5 | Remove teacher demo credentials | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | P0 | Displays hardcoded email/password |
| F6 | Remove Equipment Network demo login | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | P1 | Displays demo credentials + "DEMO DATA" stamp |
| F7 | Remove student demo session codes | `frontend/src/app/student/login/page.tsx:87-95` | P0 | Displays hardcoded session code `ECJ2FZ` |
| F8 | Add `syncStudentProfile` backend endpoint call | `frontend/src/lib/student/student-api.ts:44` | P0 | Calls `POST /api/v1/student/auth/sync` which doesn't exist |
| F9 | Fix frontend lint errors | Multiple files | P2 | 45 errors / 22 warnings (mostly `setState-in-effect`) |

---

## 8. Authentication & Authorization Gaps

| # | Gap | File | Severity | Description |
|---|-----|------|----------|-------------|
| A1 | No backend student registration endpoint | `backend/app/api/v1/student_auth.py` (new) | P0 | Frontend `signUpStudentWithPassword` → Supabase Auth, then `syncStudentProfile` → `POST /api/v1/student/auth/sync` which doesn't exist |
| A2 | RLS enabled but zero policies | `supabase/migrations/*.sql` | P1 | All 35 tables have RLS enabled but no policies; backend is trusted mediator (superuser bypasses RLS) |
| A3 | No `service_role` key restriction documented | `backend/.env` | P1 | `SUPABASE_KEY` (service_role) must never reach browser; currently only used in backend |
| A4 | Frontend tokens in sessionStorage | `frontend/src/lib/api.ts:13-42` | P2 | Bearer tokens in sessionStorage vulnerable to XSS (standard for SPA, mitigated by short TTLs) |

**Key security property verified:** Frontend never supplies user IDs or roles. All identity resolved server-side from verified Supabase bearer tokens or HMAC-signed `grp.*` group tokens.

---

## 9. Offline Synchronization Gaps

| # | Gap | File | Severity | Description |
|---|-----|------|----------|-------------|
| O1 | No service worker | `frontend/` | P1 | App shell cannot load offline; IndexedDB persists data only after app has loaded once |
| O2 | No PWA manifest | `frontend/` | P1 | Cannot install as PWA |
| O3 | No background sync | `frontend/src/features/offline/sync.ts` | P1 | Sync only on mount/reconnect/manual retry |
| O4 | Idempotency key not persisted with pending op | `frontend/src/features/offline/offline.ts` | P2 | Frontend generates random key per request; not stored with pending op for replay |

These are documented as Phase 4 work in `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` and are out of scope for Phase 3A MVP.

---

## 10. Prioritized Implementation Batches

### Batch 1: Remove Demo Data from Production Paths (P0)

| Task | File | Acceptance Criteria |
|------|------|---------------------|
| B1.1 | Remove `DEMO_TRIALS` constant | `backend/app/api/v1/pendulum.py:58` | `DEMO_TRIALS` no longer exists; `/demo` returns 404 or is gated |
| B1.2 | Remove `/api/v1/pendulum/demo` route | `backend/app/api/v1/pendulum.py:112-122` | Endpoint returns 404 or restricted to admin; `_build_payload()` helper retained |
| B1.3 | Remove hardcoded initial trials | `frontend/src/app/lab/page.tsx:164` | `trials` initializes empty; no hardcoded values |
| B1.4 | Remove demo probe on mount | `frontend/src/app/lab/page.tsx:235-269` | No `fetch` to `/api/v1/pendulum/demo` on mount; loads empty state |
| B1.5 | Remove teacher demo credentials | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | No hardcoded email/password displayed |
| B1.6 | Remove student demo session codes | `frontend/src/app/student/login/page.tsx:87-95` | No hardcoded session code `ECJ2FZ` or group credential `3VF3TK` |
| B1.7 | Remove Equipment Network demo login | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | No demo credentials or "DEMO DATA" stamp |

**Dependencies:** None  
**Verification:** Load each page in browser; confirm no demo data displayed; confirm no demo API calls in DevTools Network tab

### Batch 2: Connect Frontend to Real Backend APIs (P0)

| Task | File | Acceptance Criteria |
|------|------|---------------------|
| B2.1 | Create `POST /api/v1/student/auth/sync` backend endpoint | `backend/app/api/v1/student_auth.py` (new) | Endpoint returns `200` with `actor_id`, `display_name`, `actor_type`, `is_new`; links `actors.user_id` to Supabase Auth UUID |
| B2.2 | Connect PendulumLab localStorage to API | `frontend/src/components/pendulum/PendulumLab.tsx` | Observations POSTed to `/api/v1/experiments/{id}/trials`; localStorage used as offline cache only |
| B2.3 | Connect `/lab` page to real simulate API | `frontend/src/app/lab/page.tsx` | Trial values entered by user sent to `/api/v1/pendulum/simulate`; results displayed from API response |

**Dependencies:** Batch 1 (remove demo endpoints first)  
**Verification:** Record a trial in workspace; confirm it persists in PostgreSQL; refresh page; confirm data loads from backend

### Batch 3: Authentication & Student Onboarding Completion (P0)

| Task | File | Acceptance Criteria |
|------|------|---------------------|
| B3.1 | Test student registration flow end-to-end | `frontend/src/app/student/signup/page.tsx` → Supabase Auth → `POST /api/v1/student/auth/sync` → `/student/dashboard` | New student can sign up, sign in, and view their dashboard with real classroom data |
| B3.2 | Test student classroom join flow | `frontend/src/app/student/join-classroom/page.tsx` → `POST /api/v1/student/classrooms/join` | Student can join a classroom with a real 6-character code; classroom appears in dashboard |
| B3.3 | Test teacher classroom creation flow | `frontend/src/app/teacher/investigations/new/page.tsx` → `POST /api/v1/classrooms` + `POST /api/v1/investigation-sessions` | Teacher can create classroom, session, groups, and issue access codes |

**Dependencies:** Batch 2 (backend auth endpoint)  
**Verification:** End-to-end flow from student signup → classroom join → experiment start → trial recording → teacher review

### Batch 4: Complete Investigation Workflow Verification (P0)

| Task | File | Acceptance Criteria |
|------|------|---------------------|
| B4.1 | Full Reality Loop test | `frontend/src/app/workspace/[attemptId]/page.tsx` → all API endpoints | Student can: predict → simulate → enter physical trials → view comparison → save explanation → submit → teacher reviews → teacher decision → student resubmits |
| B4.2 | Verify theory/simulation/experiment separation | `GET /api/v1/experiments/{id}` | Theory, simulation, and experimental results stored separately and displayed distinctly |
| B4.3 | Verify revision history | `GET /api/v1/experiments/{id}` → `experiment_revisions` | Each evidence mutation creates a new revision; revisions are immutable |
| B4.4 | Verify teacher review decision transitions | `POST /api/v1/teacher-reviews/{id}/decision` | Accepted → `reviewed`; Returned → `in_progress` with new revision |

**Dependencies:** Batch 3  
**Verification:** Complete end-to-end Reality Loop with real data persisted to PostgreSQL

### Batch 5: Offline Sync & Polish (P1)

| Task | File | Acceptance Criteria |
|------|------|---------------------|
| B5.1 | Remove "Use simulated stopwatch" button | `frontend/src/app/lab/page.tsx:438-444` | Button removed or clearly gated as simulation-only |
| B5.2 | Remove Equipment Network demo login | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | Demo credentials and "DEMO DATA" stamp removed |
| B5.3 | Fix frontend lint errors | Multiple files | Reduce 45 errors / 22 warnings to 0 |
| B5.4 | Test offline sync scenarios | `frontend/src/features/offline/` | Record offline → reconnect → sync without duplicates |

**Dependencies:** Batch 4  
**Verification:** Offline scenario test: record data offline → refresh → reconnect → sync without duplicates

---

## 11. Acceptance Criteria for Every Batch

### Batch 1 Acceptance Criteria
- [ ] `/api/v1/pendulum/demo` returns 404 or is restricted
- [ ] `DEMO_TRIALS` constant removed from `pendulum.py`
- [ ] `/lab` loads with empty trials (no hardcoded values)
- [ ] `/lab` does not call `/api/v1/pendulum/demo` on mount
- [ ] `/login` does not display hardcoded teacher credentials
- [ ] `/student/login` does not display hardcoded session codes
- [ ] Landing page does not display Equipment Network demo credentials

### Batch 2 Acceptance Criteria
- [ ] `POST /api/v1/student/auth/sync` returns `200` with correct response shape
- [ ] PendulumLab observations POSTed to `/api/v1/experiments/{id}/trials`
- [ ] Lab page trial values sent to `/api/v1/pendulum/simulate`; results from API

### Batch 3 Acceptance Criteria
- [ ] New student can sign up via Supabase Auth
- [ ] New student can sign in and access `/student/dashboard`
- [ ] Student can join a classroom with a real 6-character code
- [ ] Teacher can create a classroom, session, and groups
- [ ] Teacher can generate access codes and share with students

### Batch 4 Acceptance Criteria
- [ ] Complete Reality Loop: predict → simulate → physical trials → comparison → explanation → submit → teacher review → decision → resubmit
- [ ] Theory, simulation, and experimental results stored separately in `experiments` table
- [ ] Each evidence mutation creates an immutable revision in `experiment_revisions`
- [ ] Teacher review decision transitions experiment status correctly
- [ ] All data persists across browser refresh

### Batch 5 Acceptance Criteria
- [ ] "Use simulated stopwatch" removed or gated
- [ ] Equipment Network demo login removed
- [ ] Frontend lint errors reduced to 0
- [ ] Offline sync: record offline → reconnect → sync without duplicates

---

## 12. Test Plan

### Existing Tests (Maintain)

| File | Type | Requires DB? | Status |
|------|------|-------------|--------|
| `backend/tests/scientific/test_pendulum.py` | Unit | No | ✅ Exists |
| `backend/tests/scientific/test_pendulum_comparison.py` | Unit | No | ✅ Exists |
| `backend/tests/scientific/test_pendulum_experimental.py` | Unit | No | ✅ Exists |
| `backend/tests/scientific/test_pendulum_simulation.py` | Unit | No | ✅ Exists |
| `backend/tests/api/test_pendulum_api.py` | API (TestClient) | No | ✅ Exists (tests `/demo` — will need update after demo removal) |
| `backend/tests/unit/test_*.py` | Unit (mocked) | No | ✅ Exists |

### Tests to Add (After Implementation)

| Category | Test | Database Required? | Batch |
|----------|------|-------------------|-------|
| Authentication | Student signup/login via Supabase | Yes | Batch 3 |
| Authentication | Teacher login via Supabase | Yes | Batch 3 |
| Classroom | Create classroom, join code, membership | Yes | Batch 3 |
| Experiment | Create experiment, add trial, save prediction | Yes | Batch 4 |
| Experiment | Submit experiment (gated on prediction + trial) | Yes | Batch 4 |
| Revision | Revision created on each mutation, append-only | Yes | Batch 4 |
| Teacher review | Queue, detail, decision, status transition | Yes | Batch 4 |
| Offline sync | Idempotent replay, duplicate trial 409 | Yes (frontend integration) | Batch 5 |
| Ownership | Student cannot access another group's experiment | Yes | Batch 4 |
| Authorization | Teacher cannot submit on behalf of group | Yes | Batch 4 |
| Demo removal | `/demo` returns 404; no hardcoded trials in UI | No | Batch 1 |

**Rule:** Separate mocked unit tests from real PostgreSQL integration tests. Do not claim real integration testing when only mocked tests were executed.

### Test Execution Commands

```bash
# Backend scientific tests (no DB required)
cd backend && python3 -m pytest tests/scientific/ -v

# Backend API tests (stateless, no DB required)
cd backend && python3 -m pytest tests/api/test_pendulum_api.py -v

# Backend unit tests (mocked, no DB required)
cd backend && python3 -m pytest tests/unit/ -v

# Backend integration tests (requires PostgreSQL)
cd backend && python3 -m pytest tests/api/ tests/unit/test_postgres_*.py -v

# Frontend type check
cd frontend && npx tsc --noEmit

# Frontend production build
cd frontend && npx next build

# Frontend lint
cd frontend && npx eslint .
```

---

## 13. Recommended First Implementation Batch

**Batch 1: Remove Demo Data from Production Paths**

This is the highest priority because:
1. It eliminates all fake data from production UI/API paths — the core requirement of Phase 3A
2. It has no dependencies on other batches
3. It is low-risk (removal only, no new functionality)
4. It immediately makes the application honest about what is real vs. demo

**Exact first task:** Remove `DEMO_TRIALS` constant and `GET /api/v1/pendulum/demo` route from `backend/app/api/v1/pendulum.py`, then remove the hardcoded trials and demo probe from `frontend/src/app/lab/page.tsx`.

After Batch 1 is complete, proceed to Batch 2 (connect frontend to real backend APIs), then Batch 3 (authentication and student onboarding), then Batch 4 (complete investigation workflow verification).

---

**End of Phase 3A Implementation Plan.** This document is a planning artifact. No implementation has been performed. All changes described above remain to be executed in subsequent implementation phases, after Phase 0 infrastructure provisioning and Phase 1A/1B/1C/2A database provisioning are complete.