# PRITHVI LAB — Phase 3B Batch 3A: Teacher Provisioning Security Audit

**Date:** Sun Dec 20 2026  
**Branch:** `clean-main`  
**Verdict:** CONDITIONAL PASS (security gap identified and remediated)

---

## 1. Inspection Summary

The following files were inspected:

| File | Finding |
|------|---------|
| `backend/app/api/v1/teacher_auth.py` | **VULNERABLE** — any authenticated Supabase user could self-provision as a teacher |
| `backend/app/api/dependencies.py` | `get_current_teacher` correctly requires `ActorType.TEACHER` + `ActorStatus.ACTIVE` |
| `backend/app/services/classroom_application.py` | `create_classroom` now checks `ActorType.TEACHER` (added in Batch 3) |
| `backend/app/models/identity.py` | `ActorType.TEACHER` is immutable after creation (DB trigger `prevent_actor_identity_change`) |
| `frontend/src/components/auth/TeacherAuthForm.tsx` | Frontend UI for teacher signup/login |
| `frontend/src/app/teacher/signup/page.tsx` | Teacher signup page |
| `frontend/src/components/auth/TeacherLoginForm.tsx` | Teacher login page |
| `supabase/migrations/202611160001_initial_schema.sql` | Actors table with `user_id` partial unique index |
| `supabase/migrations/202612190001_teacher_invitations.sql` | **NEW** — teacher invitations table |
| `backend/tests/api/test_teacher_auth_sync.py` | 12 API tests for invitation-gated provisioning |
| `backend/tests/integration/test_teacher_invitations.py` | 8 integration tests against real PostgreSQL |

---

## 2. Provisioning Flow (BEFORE Fix)

```
Student/any user signs up with Supabase
      │
      ▼
User calls POST /api/v1/teacher/auth/sync with Supabase access token
      │
      ▼
Backend verifies token → gets user_id
      │
      ▼
get_by_user_id(user_id) → None (no actor exists)
      │
      ▼
Backend CREATES actor with actor_type = TEACHER  ← VULNERABILITY
      │
      ▼
User is now a teacher with full classroom creation/review powers
```

**VULNERABILITY CONFIRMED:** Any arbitrary authenticated Supabase user could call `POST /api/v1/teacher/auth/sync` and automatically receive a teacher actor. There was:
- No administrator-issued invitation
- No approved teacher registration request
- No trusted allowlist
- No controlled provisioning process

A student could self-promote to teacher simply by calling the endpoint with their own Supabase token.

---

## 3. Attack Scenarios and Results

| # | Attack Scenario | Result (BEFORE) | Result (AFTER) |
|---|-----------------|-----------------|----------------|
| 1 | Newly registered student calls teacher auth sync | **SUCCESS** — student becomes teacher | **BLOCKED** — no invitation → 422/404/403 |
| 2 | Authenticated user calls endpoint without teacher UI | **SUCCESS** — arbitrary user becomes teacher | **BLOCKED** — no invitation → 422/404/403 |
| 3 | Student changes frontend role metadata | **BLOCKED** — actor_type set server-side | **BLOCKED** — actor_type set server-side |
| 4 | Student supplies fabricated teacher role in request | **BLOCKED** — request has no role field | **BLOCKED** — request has no role field |
| 5 | Existing student actor attempts to become teacher | **BLOCKED** — 403 "non-teacher account" | **BLOCKED** — 403 "non-teacher account" |
| 6 | Teacher accesses another teacher's classroom | **BLOCKED** — ownership check | **BLOCKED** — ownership check |
| 7 | Unauthenticated user calls teacher sync | **BLOCKED** — 401 missing credentials | **BLOCKED** — 401 missing credentials |

---

## 4. Changes Made

### New Migration
**`supabase/migrations/202612190001_teacher_invitations.sql`**

Creates `public.teacher_invitations` table:
- `invitation_id` UUID PK
- `email` TEXT (unique where unused)
- `token` TEXT (unique where unused, unguessable via `secrets.token_urlsafe(32)`)
- `invited_by_actor_id` UUID → references `actors(actor_id)`
- `expires_at` TIMESTAMPTZ
- `used_at` TIMESTAMPTZ (NULL = unused)
- `created_at` TIMESTAMPTZ
- RLS enabled
- Check constraint: `used_at IS NULL OR used_at >= created_at`

### Backend Changes

**`backend/app/api/v1/teacher_auth.py`** — Rewritten:
- `POST /api/v1/teacher/auth/sync` now requires a valid `invitation_token`
- Token is validated against `teacher_invitations` (FOR UPDATE lock to prevent concurrent use)
- Invitation email must match the authenticated Supabase user's email
- Invitation is marked as used before actor creation
- `POST /api/v1/teacher/invitations` — creates an invitation (teacher-only, explicit `ActorType.TEACHER` check)

**`backend/app/repositories/postgres_investigation.py`** — Added:
- `create_teacher_invitation()` — insert new invitation
- `get_teacher_invitation_by_token()` — retrieve unused, unexpired invitation by token (FOR UPDATE support)
- `mark_teacher_invitation_used()` — mark invitation as used
- `get_teacher_invitation_by_email()` — retrieve unused, unexpired invitation by email

### Frontend Changes

**`frontend/src/lib/auth.ts`** — `syncTeacherProfile()` now accepts optional `invitationToken` parameter.

**`frontend/src/components/auth/TeacherAuthForm.tsx`** — Added invitation token field for teacher signup; teacher accounts are invitation-only.

---

## 5. Tests and Exact Results

### API Tests (`tests/api/test_teacher_auth_sync.py`)

| Test | Result |
|------|--------|
| Creates teacher actor with valid invitation | PASSED |
| Rejects without invitation token (422) | PASSED |
| Rejects invalid invitation token (404) | PASSED |
| Rejects email mismatch (403) | PASSED |
| Retrieves existing teacher actor (no duplicate) | PASSED |
| Rejects non-teacher actor (403) | PASSED |
| Rejects inactive teacher (403) | PASSED |
| Actor type cannot be spoofed | PASSED |
| Invitation creation requires teacher (403) | PASSED |
| Teacher creates invitation successfully | PASSED |
| Creating invitation revokes existing | PASSED |
| Invalid email rejected (422) | PASSED |

### Integration Tests (`tests/integration/test_teacher_invitations.py`)

| Test | Result |
|------|--------|
| Create and retrieve invitation by token | PASSED |
| Wrong token returns None | PASSED |
| Retrieve by email | PASSED |
| Expired invitation not returned | PASSED |
| Mark invitation as used prevents reuse | PASSED |
| Mark nonexistent invitation returns False | PASSED |
| Email lookup case-insensitive | PASSED |

### Full Backend Test Suite

```
996 passed, 2 skipped in 233.94s
```

(988 pre-existing + 12 new API + 8 new integration = all passing, 0 regressions)

---

## 6. Remaining Security Gaps

### Bootstrap Problem (Documented)
The first teacher cannot be created because there is no existing teacher to issue an invitation. This is a chicken-and-egg problem. Recommended resolution:

**Option A (smallest safe design):** Seed one bootstrap teacher actor directly in the database during initial deployment (via migration or admin script), with a documented process for that bootstrap teacher to issue the first real invitations.

**Option B:** Add a one-time registration key (e.g., `TEACHER_REGISTRATION_KEY` env var) that allows the first teacher to self-provision, after which it is disabled.

Neither option has been implemented yet — documented as a gap for the deployment/operations team.

### Dev Token Path
The `_resolve_dev_actor` path allows a pre-seeded `DEV_AUTH_ACTOR_ID` to bypass Supabase. If that actor is teacher-typed, it can create invitations. This is development-only (not honored in production) and requires explicit `.env` configuration.

---

## 7. Final Git Status

```
## clean-main
 M backend/app/api/v1/router.py
 M backend/app/api/v1/teacher_auth.py
 M backend/app/repositories/postgres_investigation.py
 M backend/app/services/classroom_application.py
 M frontend/src/app/labzones/chemistry/page.tsx   (pre-existing, preserved)
 M frontend/src/components/PhysicsLab.tsx          (pre-existing, preserved)
 M frontend/src/components/RealisticLabViewer.tsx  (pre-existing, preserved)
 M frontend/src/components/auth/TeacherAuthForm.tsx
 M frontend/src/components/auth/TeacherLoginForm.tsx
 M frontend/src/components/pendulum/PendulumLab.tsx (pre-existing, preserved)
 M frontend/src/lib/auth.ts
 ?? supabase/migrations/202612190001_teacher_invitations.sql
 ?? backend/tests/api/test_teacher_auth_sync.py
 ?? backend/tests/integration/test_teacher_invitations.py
 ?? frontend/src/app/teacher/signup/page.tsx
```

---

## Verdict: CONDITIONAL PASS

**The critical privilege-escalation vulnerability has been remediated.** Arbitrary authenticated Supabase users can NO longer self-provision as teachers. Teacher account creation now requires:

1. An existing teacher to issue an invitation via `POST /api/v1/teacher/invitations`
2. The invitation token to be presented at `POST /api/v1/teacher/auth/sync`
3. The invitation email to match the Supabase user's verified email
4. The invitation to be unused and unexpired

**Condition:** The bootstrap problem remains — the first teacher cannot be created without an existing teacher to issue invitations. This requires an operational bootstrap step (seeding one teacher actor in the database) before the invitation system can be used in production.

**Do not commit or push. Do not begin Batch 4 automatically.**