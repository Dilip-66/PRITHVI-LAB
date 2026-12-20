# PRITHVI LAB — Phase 1 Real Data Integration Plan

**Read-only planning document — no source files modified, no implementation performed.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Thu Dec 17 2026
**Depends on:** `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` (infrastructure provisioning must be complete first)
**Depends on:** `docs/PHASE_1_DEMO_DATA_AUDIT.md` (demo data inventory)

---

## 1. Objective

Make the PRITHVI LAB application operate using real persistent data instead of demo, mock, hardcoded, or simulated application data. The existing FastAPI backend remains the trusted application mediator. Supabase PostgreSQL is the persistent source of truth. All existing migrations and schema are used as-is — no duplicate tables or competing models.

## 2. Prerequisites (Must Be Complete Before Phase 1 Integration)

| Prerequisite | Source Document | Status |
|-------------|----------------|--------|
| PostgreSQL provisioned | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §6 | Not done (read-only audit) |
| `backend/.env` created with `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §2 | Not done |
| Migrations 1–5 applied to database | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §5 | Not done |
| `pgcrypto` extension available (for `gen_random_uuid()`) | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §5 | Not done |
| Backend starts and `/health/ready` returns `"ready"` | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §8 | Not done |
| Frontend `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` configured | `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` §2 | Not done |

---

## 3. Demo Data Removal from Production Paths

Each finding from `docs/PHASE_1_DEMO_DATA_AUDIT.md` is mapped to a removal action.

| # | Demo Dependency | File | Removal Action | Replacement | Dependencies |
|---|----------------|------|---------------|-------------|--------------|
| D1 | `DEMO_TRIALS` constant | `backend/app/api/v1/pendulum.py:58` | Remove constant or gate behind `ENVIRONMENT != "production"` | N/A (endpoint removed) | None |
| D2 | `GET /api/v1/pendulum/demo` route | `backend/app/api/v1/pendulum.py:112-122` | Remove route or restrict to admin/dev only | N/A | None |
| D3 | Hardcoded initial trials `["20.10","20.20","19.90"]` | `frontend/src/app/lab/page.tsx:164` | Remove hardcoded array; initialize empty | User-entered trials via real API | `/api/v1/experiments/{id}/trials` |
| D4 | Demo probe on mount (`/api/v1/pendulum/demo`) | `frontend/src/app/lab/page.tsx:235-269` | Remove `useEffect` probe | Load real experiment data or empty state | `/api/v1/experiments/{id}` |
| D5 | "Use simulated stopwatch" synthetic data | `frontend/src/app/lab/page.tsx:438-444` | Remove button or gate as simulation-only | Real student-entered measurements only | `/api/v1/experiments/{id}/trials` |
| D6 | Teacher login demo credentials | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | Remove demo credentials section | Real Supabase sign-in only | `NEXT_PUBLIC_SUPABASE_URL/KEY` |
| D7 | Equipment Network demo login + "DEMO DATA" stamp | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | Remove demo credentials and stamp | Real staff sign-in link only | `/login` |
| D8 | Student login demo session codes `ECJ2FZ` / `3VF3TK` | `frontend/src/app/student/login/page.tsx:87-95` | Remove demo session join section | Real classroom join flow only | `/api/v1/student-access/join` |
| D9 | PendulumLab localStorage-only notebook | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | Connect observation recording to real API | POST trials to backend; localStorage as offline cache only | `/api/v1/experiments/{id}/trials`, IndexedDB sync |

**Not demo data — do NOT remove:**
- Scientific constants (`G = 9.81`, `PLANETS`, gravity presets)
- `is_demo` flag on equipment kits (legitimate metadata)
- Test fixtures (`MagicMock` in `backend/tests/`)
- Marketing claims (verify accuracy after removal, do not delete content)

---

## 4. Database Integration Plan

### 4.1 Tables Used (from existing 5 migrations — no new tables)

| Table | Purpose | Used by Student Workflow | Used by Teacher Workflow |
|-------|---------|-------------------------|-------------------------|
| `public.actors` | User identities (teacher/student/guest) | ✅ Authentication identity | ✅ Authentication identity |
| `public.classrooms` | Persistent classroom containers | ✅ View joined classrooms | ✅ Create/manage classrooms |
| `public.classroom_memberships` | Student classroom membership | ✅ View memberships | ✅ Manage membership |
| `public.classroom_sessions` | Investigation sessions | ✅ Join sessions | ✅ Create sessions |
| `public.classroom_groups` | Groups within sessions | ✅ View group membership | ✅ Create/manage groups |
| `public.group_memberships` | Student group membership | ✅ View group membership | ✅ Manage group membership |
| `public.group_access_credentials` | Per-group join codes | ✅ Authorize group workspace | ✅ Generate group codes |
| `public.session_workspace_states` | Shared-device workspace state | ✅ Activate/switch groups | ✅ Lock/unlock workspace |
| `public.group_role_assignments` | Group roles (experimenter, recorder, etc.) | ✅ View role | ✅ Assign/rotate roles |
| `public.experiments` | Pendulum experiment evidence | ✅ Create/view/edit experiment | ✅ View experiment |
| `public.experiment_revisions` | Immutable experiment revisions | ✅ View revision history | ✅ View revision history |
| `public.teacher_review_grants` | Explicit teacher review authorization | ❌ (teacher only) | ✅ Create/manage grants |
| `public.teacher_reviews` | Teacher review decisions | ❌ (teacher only) | ✅ Record decisions |
| `public.idempotency_records` | Durable request deduplication | ✅ Internal | ✅ Internal |
| `public.audit_events` | Audit trail | ✅ Internal | ✅ Internal |

**No new tables are created.** All persistence uses the existing schema.

### 4.2 Connection Role Strategy (Decision Required)

The backend connects via `psycopg` using `DATABASE_URL`. The role embedded in that URL determines RLS behavior:

- **Option A (Recommended):** Create a dedicated non-owner application role (e.g., `prithvi_app`) with `BYPASSRLS`. All authorization is enforced in FastAPI services (existing architecture). RLS is enabled on tables but bypassed by the app role. This matches the migration comment: *"Access is intended through the trusted backend."*
- **Option B:** Restricted application role without `BYPASSRLS`, with RLS policies written for all 35+ tables. Requires significant policy design work not present in current migrations.

**Decision needed before Phase 1:** Choose Option A (lowest risk, matches existing design) or Option B.

### 4.3 Authentication Flow (Real, Not Demo)

```
Student Registration:
  Frontend: signUpStudentWithPassword(email, password, displayName)
    → Supabase Auth signUp
    → setStudentToken(accessToken)
    → syncStudentProfile(displayName)
    → Redirect to /student/dashboard

Student Login:
  Frontend: signInStudentWithPassword(email, password)
    → Supabase Auth signInWithPassword
    → setStudentToken(accessToken)
    → Redirect to /student/dashboard

Teacher Login:
  Frontend: signInWithPassword(email, password) [TeacherLoginForm]
    → Supabase Auth signInWithPassword
    → setToken(accessToken)
    → Redirect to /teacher/dashboard

API Request (all backend endpoints):
  Frontend: request(method, path, body) with Authorization: Bearer <token>
  Backend: get_current_actor() verifies token via Supabase /auth/v1/user
           → resolves actor via actors.get_by_user_id(user_id)
           → enforces role-based authorization (get_current_teacher, etc.)

Group Workspace (shared device / no personal account):
  Frontend: studentJoin(session_code) → studentAuthorizeGroup(session_code, group_code)
    → setGroupToken(grp.* token)
    → Backend verifies HMAC-signed group token via verify_group_token()
    → Resolves to runner actor + group membership
```

**Key security property:** Frontend never supplies user IDs or roles. All identity is resolved server-side from verified tokens.

### 4.4 Endpoints to Be Used (Already Implemented in Backend)

All endpoints listed below already exist in `backend/app/api/v1/`. Phase 1 integration connects the frontend to call them with real authentication.

#### Student-Facing Endpoints

| Method | Route | Purpose | Auth Required |
|--------|-------|---------|---------------|
| POST | `/api/v1/student-access/join` | Join session by session code | None (public) |
| POST | `/api/v1/student-access/authorize-group` | Authorize group workspace with group code | None (public) |
| GET | `/api/v1/student-access/me` | Resolve student workspace context | `grp.*` group token |
| POST | `/api/v1/group-attempts` | Create-or-get group experiment attempt | Actor (runner/teacher) |
| GET | `/api/v1/group-attempts/{id}` | Get experiment attempt state | Actor |
| POST | `/api/v1/group-attempts/{id}/submit` | Submit experiment for review | Actor |
| POST | `/api/v1/group-attempts/{id}/simulation` | Record virtual simulation | Actor |
| POST | `/api/v1/experiments/groups/{gid}/pendulum` | Create pendulum experiment | Actor |
| GET | `/api/v1/experiments/{id}` | Get experiment state | Actor (member) |
| PUT | `/api/v1/experiments/{id}/prediction` | Save prediction | Actor (member) |
| POST | `/api/v1/experiments/{id}/trials` | Record physical trial | Actor (member) |
| GET | `/api/v1/experiments/{id}/results` | Compute scientific results | Actor (member) |
| PUT | `/api/v1/experiments/{id}/explanation` | Save explanation | Actor (member) |

#### Teacher-Facing Endpoints

| Method | Route | Purpose | Auth Required |
|--------|-------|---------|---------------|
| POST | `/api/v1/classrooms` | Create classroom | Teacher |
| GET | `/api/v1/classrooms` | List classrooms | Teacher |
| GET/PATCH | `/api/v1/classrooms/{id}` | Get/update classroom | Teacher (owner) |
| POST | `/api/v1/classrooms/sessions` | Create investigation session | Teacher |
| GET | `/api/v1/classrooms/sessions` | List sessions | Teacher |
| GET/PATCH | `/api/v1/classrooms/sessions/{id}` | Get/update session | Teacher (owner) |
| POST | `.../{id}/start\|pause\|resume\|close` | Session lifecycle | Teacher |
| POST/GET | `.../{id}/groups` | CRUD groups | Teacher |
| POST | `.../{id}/groups/bulk` | Bulk create groups | Teacher |
| POST/DELETE | `.../{id}/groups/{gid}/members` | Add/remove members | Teacher |
| POST | `.../{id}/members/distribute` | Distribute students | Teacher |
| POST/GET | `.../{id}/groups/{gid}/roles` | Assign/list/rotate roles | Teacher |
| POST/GET | `.../{id}/access-codes` | Regenerate/revoke credentials | Teacher |
| POST | `.../{id}/shared-device/activate\|switch\|lock\|unlock\|state` | Shared-device control | Teacher |
| GET | `.../{id}/progress\|results` | Session progress/results | Teacher |
| GET | `/api/v1/teacher-reviews/queue` | Review queue | Teacher |
| GET/POST | `/api/v1/teacher-reviews/{id}` | Review detail/decision | Teacher |
| GET | `/api/v1/teacher/overview` | Teacher dashboard | Teacher |

#### Scientific Engine Endpoints (Stateless — No Database Required)

| Method | Route | Purpose | Auth |
|--------|-------|---------|------|
| POST | `/api/v1/pendulum/simulate` | Theory + simulation + trial statistics | None |
| POST | `/api/v1/pendulum/theory` | Theoretical period only | None |
| GET | `/api/v1/pendulum/demo` | **REMOVE** (demo data) | None |

---

## 5. Student Workflow Integration

Each student workflow step maps to a real backend API call. All data persists across refreshes and devices.

### 5.1 Register and Authenticate

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Student signs up | `signUpStudentWithPassword(email, password, displayName)` | Supabase Auth `signUp` | `actors` table (via Supabase Auth webhook or sync) |
| 2. Token stored | `setStudentToken(accessToken)` | `sessionStorage` (client-side) | N/A (client token) |
| 3. Profile synced | `syncStudentProfile(displayName)` | `POST /api/v1/student/auth/sync` | `actors.user_id` link |
| 4. Redirect | `router.replace("/student/dashboard")` | N/A | N/A |

**Verification:** After signup/login, student can access `/student/dashboard` and see their classrooms and assignments from real backend data.

### 5.2 Join Classroom or Group

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Join session | `studentJoin(sessionCode)` | `POST /api/v1/student-access/join` | `classroom_sessions` (read) |
| 2. Authorize group | `studentAuthorizeGroup(sessionCode, groupCode)` | `POST /api/v1/student-access/authorize-group` | `group_access_credentials` (read/verify) |
| 3. Store group token | `setGroupToken(grp.* token)` | `sessionStorage` | N/A (client token) |
| 4. Get workspace context | `studentMe()` | `GET /api/v1/student-access/me` | `actors`, `groups`, `group_memberships` (read) |

**Verification:** Student can join with a real session code + group code and see their group context.

### 5.3 View Classroom Membership

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. List classrooms | `studentClassrooms()` | `GET /api/v1/student/classrooms` | `classrooms`, `classroom_memberships` (read) |
| 2. View dashboard | `studentDashboard()` | `GET /api/v1/student/dashboard` | Real aggregation from DB |

**Verification:** Dashboard shows actual classrooms the student is a member of, not hardcoded values.

### 5.4 Access Assigned Experiments

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. List experiments | `studentExperiments()` | `GET /api/v1/student/experiments` | `experiments`, `groups`, `sessions` (read) |
| 2. View experiment detail | `studentExperiment(id)` | `GET /api/v1/student/experiments/{id}` | Real experiment data |

**Verification:** Experiment list shows real assignments from the database, not demo data.

### 5.5 Start Real Experiment Attempt

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Create-or-get attempt | `createOrGetGroupAttempt({title, length_m, ...})` | `POST /api/v1/group-attempts` | `experiments` table (INSERT) |
| 2. Get attempt state | `getGroupAttempt(attemptId)` | `GET /api/v1/group-attempts/{id}` | `experiments` table (read) |

**Verification:** Attempt is persisted in `experiments` table with `group_id`, `configuration`, `status`, `revision_number`.

### 5.6 Record Actual Observations (Physical Trials)

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Enter trial | `addTrial(attemptId, {oscillations_count, measured_time_s})` | `POST /api/v1/experiments/{id}/trials` | `experiments.trials` JSONB (append) |
| 2. Offline fallback | `enqueueOp({entity_type: "trial", ...})` | IndexedDB `pending_ops` | IndexedDB (local) → sync on reconnect |

**Verification:** Trial is stored in `experiments.trials` with `trial_number`, `entered_time`, `oscillations_count`, `calculated_period_s`, `status`, `created_at`. Duplicate trial numbers rejected (409 Conflict).

### 5.7 Save Predictions

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Save prediction | `savePrediction(attemptId, {predicted_period_s, explanation, confidence})` | `PUT /api/v1/experiments/{id}/prediction` | `experiments.prediction` JSONB + `experiment_revisions` |

**Verification:** Prediction is stored as `PredictionEvidence` with `submitted_at`, `predicted_period_s`, `explanation`, `confidence`. Revision created.

### 5.8 View Calculated Scientific Results

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Get results | `getPendulumResults(attemptId)` | `GET /api/v1/experiments/{id}/results` | Computed from `experiments.trials` + `experiments.theory` |

**Verification:** Results show `theoretical_period_s`, `trial_periods_s`, `average_period_s`, `standard_deviation_s`, `percentage_error_percent` — all computed from real stored trials, never hardcoded.

### 5.9 Save Experiment Progress / Explanation

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Save explanation | `saveExplanation(attemptId, explanation)` | `PUT /api/v1/experiments/{id}/explanation` | `experiments.explanation` TEXT + `experiment_revisions` |

**Verification:** Explanation text is stored in `experiments.explanation`. Revision created.

### 5.10 Submit Completed Experiment

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Submit | `submitGroupAttempt(attemptId)` | `POST /api/v1/group-attempts/{id}/submit` | `experiments.status` → `submitted` + revision |

**Verification:** Submission requires prediction + ≥1 valid trial (enforced by backend). Status transitions DRAFT→IN_PROGRESS→SUBMITTED. Revision created.

### 5.11 View Submission History and Teacher Feedback

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. View progress | `studentProgress()` | `GET /api/v1/student/progress` | Real history from DB |
| 2. View assignments | `studentAssignments()` | `GET /api/v1/student/assignments` | Real assignments with review decisions |

**Verification:** Progress shows real submission status, revision numbers, and teacher review decisions from the database.

### 5.12 Revise and Resubmit

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. After return-for-correction | Experiment status → `in_progress` with new revision | `POST /api/v1/group-attempts/{id}/resume` | New `experiment_revisions` row |

**Verification:** Teacher's `RETURNED_FOR_CORRECTION` decision transitions experiment back to `IN_PROGRESS` with incremented revision number. Student can edit and resubmit.

---

## 6. Teacher Workflow Integration

### 6.1 Authenticate

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Teacher signs in | `signInWithPassword(email, password)` | Supabase Auth `signInWithPassword` | `actors` table |
| 2. Token stored | `setToken(accessToken)` | `sessionStorage` | N/A |

### 6.2 Create Classrooms and Groups

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Create classroom | `createClassroom({name, grade_level, academic_year})` | `POST /api/v1/classrooms` | `classrooms` table |
| 2. Create session | `createInvestigationSession({classroom_id, title, access_mode, ...})` | `POST /api/v1/investigation-sessions` | `classroom_sessions` table |
| 3. Create groups | `createInvestigationGroup(sessionId, name)` | `POST /api/v1/investigation-sessions/{id}/groups` | `classroom_groups` table |
| 4. Bulk create groups | `bulkCreateInvestigationGroups(sessionId, count, prefix)` | `POST .../groups/bulk` | `classroom_groups` (multiple inserts) |
| 5. Start session | `startInvestigationSession(sessionId)` | `POST .../{id}/start` | `classroom_sessions.started_at`, `access_codes` generated |

**Verification:** Classrooms, sessions, and groups are persisted in PostgreSQL. Join codes and group codes are generated from `JOIN_CODE_PEPPER`.

### 6.3 Manage Membership

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Add member | `addInvestigationMember(sessionId, groupId, displayName)` | `POST .../groups/{gid}/members` | `group_memberships` + `actors` (new runner actor) |
| 2. Distribute students | `distributeStudents(sessionId, names, groupSize)` | `POST .../members/distribute` | `group_memberships` (multiple) |
| 3. Assign roles | `assignGroupRoles(sessionId, groupId, assignments)` | `POST .../groups/{gid}/roles` | `group_role_assignments` |
| 4. Rotate roles | `rotateGroupRoles(sessionId, groupId, steps)` | `POST .../groups/{gid}/roles/rotate` | `group_role_assignments` (updated) |

### 6.4 View Student Attempts

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. List sessions | `listInvestigationSessions()` | `GET /api/v1/investigation-sessions` | `classroom_sessions` (read) |
| 2. View session progress | `getSessionProgress(sessionId)` | `GET .../{id}/progress` | Real aggregation from DB |
| 3. View session results | `getSessionResults(sessionId)` | `GET .../{id}/results` | Real aggregation from DB |

### 6.5 Review Submissions

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. View review queue | `getReviewQueue({classroomId, sessionId, reviewStatus})` | `GET /api/v1/teacher-reviews/queue` | `experiments` (status=submitted) + `teacher_reviews` |
| 2. View review detail | `getReviewDetail(attemptId)` | `GET /api/v1/teacher-reviews/{attemptId}` | Full experiment evidence + reviews + revisions |
| 3. Record decision | `recordReviewDecision(attemptId, {decision, feedback, expected_revision_number})` | `POST /api/v1/teacher-reviews/{attemptId}/decision` | `teacher_reviews` table (INSERT) + `experiments.status` transition |

**Verification:** Review decisions are stored in `teacher_reviews` with `decision`, `feedback`, `reviewed_revision_number`, `reviewer_actor_id`, `created_at`. Experiment status transitions per `_DECISION_TO_LIFECYCLE` map.

### 6.6 Track Submission and Review History

| Step | Frontend Action | Backend Endpoint | Persistence |
|------|----------------|------------------|-------------|
| 1. Teacher overview | `getTeacherOverview()` | `GET /api/v1/teacher/overview` | Real aggregation from DB |
| 2. Reviewed submissions | Filter queue by `reviewStatus: "reviewed"` | `GET /api/v1/teacher-reviews/queue?review_status=reviewed` | `teacher_reviews` (read) |

---

## 7. Scientific Engine Verification

The existing backend scientific engine is the canonical source. Phase 1 must verify it produces correct results from real persisted data.

| Function | File | Verification Method |
|----------|------|---------------------|
| `calculate_period(length_m, gravity_m_s2=9.81)` | `backend/app/scientific_engine/pendulum/calculations.py:24` | Unit tests exist (`tests/scientific/test_pendulum.py`). Verify L=1.0, g=9.81 → 2.006 s. |
| `calculate_frequency(period_s)` | `calculations.py:58` | Unit tests exist. Verify period 2.0 → frequency 0.5 Hz. |
| `simulate_period(length_m, gravity_m_s2, amplitude_deg, step_seconds)` | `backend/app/scientific_engine/pendulum/simulation.py:38` | Unit tests exist. RK4 integration of exact pendulum equation. |
| `calculate_trial_period(measured_time_s, oscillations)` | `backend/app/scientific_engine/pendulum/experimental.py:11` | time ÷ oscillations. Positive validation. |
| `calculate_experimental_results(trial_times, oscillations_per_trial)` | `experimental.py:35` | Mean, sample stdev, standard error, relative uncertainty. |
| `compare_pendulum_periods(theoretical, simulated, experimental)` | `backend/app/scientific_engine/pendulum/comparison.py:68` | Independent comparison of theory vs simulation vs experiment. |

**Critical requirement:** Theory (`T = 2π√(L/g)`) is computed from the experiment's `configuration.length_m` and `configuration.gravity_m_s2` at experiment creation time. It is stored as `TheoryProvenance` and **never overwritten** by simulation or experimental data. Simulation and experimental results are stored separately and compared independently against theory.

**Verification:** After a student records real trials, `GET /api/v1/experiments/{id}/results` returns:
- `theoretical_period_s` from stored `TheoryProvenance`
- `trial_periods_s` from stored `TrialEvidence.calculated_period_s`
- `average_period_s` = mean of trial periods
- `percentage_error_percent` = |average - theory| / theory × 100
- Simulation (if recorded) shown separately via `attempt.simulation.simulated_period_s`

---

## 8. Experiment Attempt and Revision Integration

### 8.1 Architecture Preserved

The existing experiment architecture is fully implemented in the backend and must be connected end-to-end:

| Component | File | Status |
|-----------|------|--------|
| Experiment aggregate (immutable) | `backend/app/models/experiment.py` | Implemented |
| Theory/Simulation/Prediction/Trial evidence | `backend/app/models/experiment.py` | Implemented |
| Experiment status lifecycle (DRAFT→IN_PROGRESS→SUBMITTED→REVIEWED) | `backend/app/services/experiment_lifecycle.py` | Implemented |
| Append-only revisions | `backend/app/services/revision.py` + DB trigger | Implemented |
| Trial duplicate prevention | Service layer + DB trigger `validate_experiment_trials` | Implemented |
| Submission gating (prediction + ≥1 valid trial) | `backend/app/services/pendulum_experiment.py:428` | Implemented |
| Group attempt create-or-get | `backend/app/services/group_attempt_application.py` | Implemented |
| Shared-device workspace | `backend/app/services/shared_device_application.py` | Implemented |

### 8.2 Atomicity

All experiment mutations use `UnitOfWork` (one transaction per request). The `Database.connection()` context manager commits on success, rolls back on exception. Revision creation and experiment update happen in the same transaction.

### 8.3 Revision Conflict Detection

- `teacher_review_application.record_decision()` checks `expected_revision_number` against current `experiment.revision_number` — rejects if stale (409 Conflict).
- Frontend `recordReviewDecision` sends `expected_revision_number` from the review detail view.
- Trial duplicate detection: service checks `trial.trial_number` uniqueness before insert; DB trigger enforces it.

---

## 9. Offline-First Functionality

### 9.1 Existing Infrastructure (Preserved)

| Component | File | Purpose |
|-----------|------|---------|
| IndexedDB `pending_ops` store | `frontend/src/features/offline/offline.ts:56` | Queue of pending operations (prediction, trial, explanation) |
| IndexedDB `mirror` store | `frontend/src/features/offline/offline.ts:63` | Workspace snapshot cache per attempt |
| `enqueueOp()` | `offline.ts:107` | Add operation to pending queue |
| `listPendingOps()` | `offline.ts:125` | List pending operations for an attempt |
| `markOpStatus()` | `offline.ts:141` | Update sync status (pending/syncing/synced/failed) |
| `flushPendingOps()` | `frontend/src/features/offline/sync.ts:76` | Replay pending operations to server |
| `mergeWithPending()` | `workspace/[attemptId]/page.tsx:81` | Merge local pending ops with server state |
| `online`/`offline` event listeners | `workspace/[attemptId]/page.tsx:295` | Detect connectivity changes |
| Auto-flush on mount | `workspace/[attemptId]/page.tsx:276` | Sync pending ops when workspace opens |

### 9.2 Offline Requirements Met by Existing Code

| Requirement | Status | Detail |
|-------------|--------|--------|
| Owner-scoped local records | ✅ | Pending ops keyed by `attempt_id`; mirror cache per attempt |
| Offline experiment creation and progress | ✅ | `createOrGetGroupAttempt` fails gracefully offline; ops enqueued |
| Persistent offline operation queues | ✅ | IndexedDB survives browser refresh |
| Deterministic synchronization identifiers | ✅ | `newStableId()` uses `crypto.randomUUID()` |
| Idempotent replay | ✅ | Prediction/explanation = idempotent PUTs; trials treat 409 as synced |
| Retry handling | ✅ | `flushPendingOps` aborts on first failure (order preserved); manual "Retry sync" button |
| Server-side ownership verification | ✅ | All API endpoints verify actor membership via `get_current_actor` |
| Conflict detection | ✅ | Trial number 409 → treated as already synced; revision number conflict on review |
| Safe synchronization after reconnect | ✅ | `online` event listener triggers flush; `pendingCount` tracks remaining |

### 9.3 Offline Gaps to Address

| Gap | Detail |
|-----|--------|
| No service worker | App shell cannot load offline. IndexedDB persists data only after app has loaded once. |
| No PWA manifest | Cannot install as PWA. |
| No background sync | Sync only on mount/reconnect/manual retry, not when browser regains connectivity in background. |
| Idempotency key not persisted with pending op | Frontend generates random key per request; not stored with pending op for replay. |

**These gaps are documented in `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` as Phase 4 work.**

### 9.4 Offline Test Scenarios (To Be Verified After Implementation)

1. Student opens workspace online → loads attempt from backend → caches to IndexedDB mirror
2. Student goes offline → records prediction, trial, explanation → ops enqueued to IndexedDB
3. Student refreshes page while offline → reads from IndexedDB mirror → workspace displays cached data
4. Student reconnects → `flushPendingOps` replays queued operations → server acknowledges → ops marked synced
5. Duplicate trial on replay → server returns 409 → client treats as synced → no duplicate record
6. Network failure during sync → op marked "failed" → remains in queue → manual retry available

---

## 10. Remove Demo Dependencies from Production

### 10.1 Production Paths That Must Never Show Fake Records

| Path | Current Demo Source | Replacement |
|------|-------------------|-------------|
| Student dashboard | Real backend API (`studentDashboard()`) | Already real — verify backend is configured |
| Teacher dashboard | Real backend API (`getTeacherOverview()`) | Already real — verify backend is configured |
| Classroom listings | Real backend API (`listInvestigationSessions()`) | Already real — verify backend is configured |
| Student lists | Real backend API (`listClassroomMembers()`) | Already real — verify backend is configured |
| Experiment attempts | Real backend API (`getGroupAttempt()`) | Already real — verify backend is configured |
| Scientific results | Real backend API (`getPendulumResults()`) | Already real — verify backend is configured |
| Submission history | Real backend API (`studentProgress()`, `studentAssignments()`) | Already real — verify backend is configured |
| Teacher reviews | Real backend API (`getReviewQueue()`, `getReviewDetail()`) | Already real — verify backend is configured |
| Progress indicators | Real backend aggregation | Already real — verify backend is configured |

### 10.2 Showcase/Public Routes

| Route | Purpose | Demo Data? | Action |
|-------|---------|------------|--------|
| `/lab` | Public virtual pendulum lab | Yes (hardcoded trials, demo probe) | Remove hardcoded trials and demo probe; connect to real `/simulate` API; keep as public showcase with clear "virtual/simulation" labeling |
| `/labzones/physics/pendulum` | Public pendulum workbench | Yes (localStorage notebook, model-generated timing) | Keep as public showcase but clearly label as virtual/simulation, not real measurement |
| `GET /api/v1/pendulum/demo` | Demo endpoint for presentations | Yes (`DEMO_TRIALS`) | Remove or restrict to admin/dev |

**Do not remove** the showcase routes — they serve a legitimate public demonstration purpose. But they must be clearly separated from the real student workflow (`/workspace/[attemptId]`).

### 10.3 Error Handling When API Unavailable

| Scenario | Required Behavior |
|----------|-------------------|
| Backend unreachable | Show `ErrorState` with honest message; no fake data |
| Authentication failure | Show login/join prompt; no demo credentials |
| Permission denied | Show appropriate error; no data leakage |
| Offline | Show offline banner; allow local entry; queue for sync |

---

## 11. Authentication and Authorization Verification

### 11.1 Token Resolution (Server-Side Only)

| Token Type | Format | Verified By | Resolves To |
|------------|--------|-------------|-------------|
| Supabase access token | `Bearer <jwt>` | `GET /auth/v1/user` via `SUPABASE_KEY` | `actors` row via `user_id` |
| Dev token | `Bearer <token>` | HMAC compare vs `DEV_AUTH_TOKEN` | `DEV_AUTH_ACTOR_ID` (non-production only) |
| Group token | `grp.<base64>.<signature>` | HMAC-SHA256 vs `JOIN_CODE_PEPPER` | `runner_actor_id` + `group_id` + `session_id` + `access_epoch` |

### 11.2 Authorization Enforcement (Server-Side Only)

| Operation | Required Role | Enforcement Location |
|-----------|--------------|---------------------|
| Create classroom | Teacher | `get_current_teacher` |
| Create session | Teacher (owner) | `get_current_teacher` + `require_owned_session` |
| Create group | Teacher | `get_current_teacher` |
| Add group member | Teacher | `get_current_teacher` |
| Join session | Any (public code) | `validate_join_code` |
| Authorize group | Any (public codes) | `verify_group_token` |
| Create experiment | Actor (group member) | `PendulumExperimentService._require_active_member` |
| Record trial | Actor (group member) | `_require_active_member` |
| Save prediction | Actor (group member) | `_require_active_member` |
| Submit experiment | Actor (group member, not teacher) | `GroupAttemptApplicationService.submit()` |
| View experiment | Actor (group member) or teacher owner | `_resolve_attempt_for_actor` |
| Review experiment | Teacher with active grant | `TeacherReviewApplicationService._load_owned_experiment` + `can_review_experiment` |
| Record review decision | Teacher with active grant | `can_review_experiment` + DB trigger `validate_teacher_review` |

**Key property:** Frontend cannot set its own role. Role information comes from verified tokens resolved server-side.

---

## 12. Testing Plan

### 12.1 Existing Tests (Maintain)

| File | Type | Requires DB? |
|------|------|-------------|
| `backend/tests/scientific/test_pendulum.py` | Unit (calculations) | No |
| `backend/tests/scientific/test_pendulum_comparison.py` | Unit (comparison) | No |
| `backend/tests/scientific/test_pendulum_experimental.py` | Unit (experimental stats) | No |
| `backend/tests/scientific/test_pendulum_simulation.py` | Unit (simulation) | No |
| `backend/tests/api/test_pendulum_api.py` | API (TestClient, stateless) | No |
| `backend/tests/unit/test_*.py` | Unit (mocked) | No (MagicMock) |

### 12.2 Tests to Add (After Database Provisioned)

| Category | Test | Database Required? |
|----------|------|-------------------|
| Scientific calculations | Period, frequency, simulation, comparison, experimental stats | No (already exist) |
| Repository operations | Actor CRUD, session CRUD, group CRUD, experiment CRUD | Yes |
| Authentication | Student signup/login, teacher login, token verification | Yes |
| Classroom | Create classroom, join code, membership | Yes |
| Experiment | Create experiment, add trial, save prediction, save explanation, submit | Yes |
| Revision | Revision created on each mutation, append-only, conflict detection | Yes |
| Teacher review | Queue, detail, decision, status transition | Yes |
| Offline sync | Idempotent replay, duplicate trial 409, order preservation | Yes (integration with frontend) |
| Ownership enforcement | Student cannot access another group's experiment | Yes |
| Authorization | Teacher cannot submit on behalf of group | Yes |

**Rule:** Separate mocked unit tests from real PostgreSQL integration tests. Do not claim real integration testing when only mocked tests were executed.

### 12.3 Tests Executed in This Audit

| Test | Command | Result |
|------|---------|--------|
| Frontend type check | `npx tsc --noEmit` | PASS (exit 0) |
| Frontend production build | `npx next build` | PASS (59 pages) |
| Frontend lint | `npx eslint .` | 45 errors, 22 warnings |
| Backend tests | `pytest` | NOT RUN (no Python venv/dependencies installed) |

---

## 13. Remaining Limitations After Phase 1

| Limitation | Detail | Phase Addressed |
|------------|--------|-----------------|
| No service worker / PWA | App cannot load offline initially | Phase 4 |
| No network-level rate limiting | In-memory limiter only | Phase 0/6 |
| RLS enabled with zero policies | Direct Supabase access denied by default | Phase 0 |
| Frontend lint errors (45) | `setState-in-effect` in hub/school pages | Phase 0/6 |
| No backend production packaging | No Dockerfile/Procfile | Phase 7 |
| No logging/monitoring/backups | Not implemented | Phase 7 |
| No Supabase Auth production project | `SUPABASE_URL/KEY` unset | Phase 1 |

---

## 14. Acceptance Criteria

| Criterion | Verification Method |
|-----------|-------------------|
| Student can register and authenticate via Supabase | Sign up → sign in → access `/student/dashboard` |
| Student can join a classroom/session with real codes | `studentJoin()` + `studentAuthorizeGroup()` return real session/group context |
| Student can create an experiment attempt | `createOrGetGroupAttempt()` persists to `experiments` table |
| Student can record physical trials | `addTrial()` persists to `experiments.trials`; duplicate trial returns 409 |
| Student can save prediction, explanation | `savePrediction()` / `saveExplanation()` persist with revisions |
| Student can view real scientific results | `getPendulumResults()` returns computed values from stored trials |
| Student can submit for review | `submitGroupAttempt()` requires prediction + ≥1 valid trial |
| Teacher can create classroom, session, groups | All teacher endpoints return 201/200 with real data |
| Teacher can generate join codes | `startInvestigationSession()` returns `join_code` + `group_codes` |
| Teacher can review and decide | `recordReviewDecision()` stores in `teacher_reviews`; transitions experiment status |
| Theory/simulation/experiment kept separate | `GET /api/v1/experiments/{id}` returns distinct `theory`, `simulation`, `trials` |
| Data persists across refresh | Refresh workspace → data loads from backend API |
| No demo data in production paths | `/demo` endpoint removed/restricted; no hardcoded trials/credentials in UI |
| Offline queue works | Record offline → reconnect → sync without duplicates |
| Backend health checks pass | `/health` and `/health/ready` return healthy |

---

**End of Phase 1 Real Data Integration Plan.** This document is a planning/roadmap artifact. No implementation has been performed. All changes described above remain to be executed in a subsequent implementation phase, after Phase 0 infrastructure provisioning is complete.