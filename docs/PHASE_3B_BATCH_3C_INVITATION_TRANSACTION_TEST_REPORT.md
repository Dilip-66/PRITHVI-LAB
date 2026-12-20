# PRITHVI LAB — Phase 3B Batch 3C: Teacher Invitation Concurrency & Transaction Integrity Report

**Date:** Sun Dec 20 2026  
**Branch:** `clean-main`  
**Verdict:** PASS

---

## 1. Executive Summary

Batch 3C closes two test coverage gaps identified in the Batch 3B security audit:

1. **Concurrent invitation redemption** — Two simultaneous requests redeeming the same invitation token. FOR UPDATE row locking guarantees exactly one succeeds; the other is rejected.
2. **Transaction rollback on actor creation failure** — If teacher actor creation fails after invitation validation/consumption begins, the entire UnitOfWork transaction rolls back, leaving the invitation unused and redeemable.

Both behaviors were verified with real PostgreSQL integration tests against the live database. All 998 backend tests pass (0 regressions).

**One implementation defect was found and fixed:** `teacher_auth.py` line 237 called `UUID(user_id)` when `user_id` was already a `UUID` object (returned by `_resolve_supabase_user_profile`). This would fail in production. Fixed by removing the redundant `UUID()` wrapper and adding a normalization step for string inputs.

---

## 2. Existing Transaction Implementation Reviewed

### Files inspected

| File | Key finding |
|------|-------------|
| `backend/app/api/v1/teacher_auth.py` | `sync_teacher_account` (line 131) and `create_teacher_invitation` (line 254) |
| `backend/app/repositories/postgres_investigation.py` | `get_teacher_invitation_by_token` with `FOR UPDATE` (line 1107), `mark_teacher_invitation_used` (line 1152) |
| `backend/app/core/unit_of_work.py` | `UnitOfWork.__exit__` commits on success, rolls back on exception (line 142) |
| `backend/app/api/dependencies.py` | `get_unit_of_work` provides one transactional UoW per request (line 26) |

### Transaction flow in `sync_teacher_account`

```
1. Validate bearer token → resolve Supabase user_id + email
2. get_teacher_invitation_by_token(token, for_update=True)  -- ROW LOCK
3. Check email matches invitation email
4. mark_teacher_invitation_used(invitation_id, now)         -- SET used_at
5. Actor(...)                                               -- CREATE teacher actor
6. actors.save(actor)                                       -- PERSIST
7. UnitOfWork __exit__ → COMMIT (or ROLLBACK on exception)
```

Steps 2–6 all execute within the same `UnitOfWork` transaction (same database connection). If any step fails, `__exit__` rolls back everything, including the `mark_teacher_invitation_used` UPDATE.

### Concurrency protection

`get_teacher_invitation_by_token(token, for_update=True)` executes `SELECT ... FROM teacher_invitations WHERE token = %s AND used_at IS NULL AND expires_at > now() FOR UPDATE`. PostgreSQL row-level locking ensures:

- Thread A acquires the lock, marks as used, creates actor, commits
- Thread B blocks on the lock, then when it acquires it, finds `used_at IS NOT NULL` → returns None → 404

---

## 3. Concurrency Test Design (Test A)

**File:** `backend/tests/integration/test_teacher_invitation_concurrency.py`  
**Test:** `test_concurrent_invitation_redemption`

**Design:**

1. Insert a valid teacher invitation directly into PostgreSQL (unique token, email, 7-day expiry).
2. Create two independent `Database` instances (separate connection pools).
3. Launch two threads, each with its own `Database` connection and `UnitOfWork`.
4. Use `threading.Barrier(2)` to synchronize thread start so both requests overlap in time.
5. Mock `_resolve_supabase_user_profile` to return the same `(user_id, email)` for both threads.
6. Both threads call `sync_teacher_account` with the same invitation token.
7. Collect results: exactly one success (201), one rejection (404).
8. Verify database state: invitation `used_at IS NOT NULL`, exactly one teacher actor exists.

**No arbitrary sleep durations** — `threading.Barrier` ensures both threads enter the critical section simultaneously.

---

## 4. Concurrency Test Actual Result

**PASSED**

| Assertion | Result |
|-----------|--------|
| Exactly one redemption succeeded | ✅ Worker 1: 201 Created |
| Exactly one redemption rejected | ✅ Worker 2: 404 Not Found ("Invalid or expired teacher invitation token") |
| No unexpected errors | ✅ Zero errors recorded |
| Invitation `used_at` is not NULL | ✅ Verified via direct SQL query |
| Exactly one teacher actor exists for the user_id | ✅ Verified via `get_by_user_id` |
| Both threads completed within timeout | ✅ 30s timeout, both finished |

---

## 5. Rollback Test Design (Test B)

**File:** `backend/tests/integration/test_teacher_invitation_concurrency.py`  
**Test:** `test_actor_creation_failure_rolls_back_invitation`

**Design:**

1. Pre-create a student actor with a specific `user_id` directly in PostgreSQL.
2. Create a valid, unused teacher invitation for a matching email.
3. Call `sync_teacher_account` with the same `user_id` — the `actors.save()` INSERT will fail due to the partial unique index `actors_user_id_unique WHERE user_id IS NOT NULL`.
4. Catch the exception, verify the UnitOfWork rolled back.
5. Verify: invitation `used_at IS NULL` (not consumed), conflicting actor still exists as student.
6. Create a new invitation for a different email/user_id and redeem it successfully — proves the system is functional after the rollback.

---

## 6. Rollback Test Actual Result

**PASSED**

| Assertion | Result |
|-----------|--------|
| Actor creation fails (unique constraint) | ✅ Exception caught |
| No teacher actor created | ✅ Conflicting actor remains `ActorType.STUDENT` |
| Invitation `used_at IS NULL` after failure | ✅ Verified via direct SQL query |
| New invitation can be redeemed successfully | ✅ New teacher actor created, invitation consumed |

---

## 7. Database State Before and After Each Scenario

### Test A — Concurrent Redemption

| State | Before | After |
|-------|--------|-------|
| Invitation rows for token | 1 (unused) | 1 (used_at set) |
| Teacher actors for user_id | 0 | 1 |
| Active UnitOfWork transactions | 0 | 0 (both committed/rolled back) |

### Test B — Rollback

| State | Before | After failed sync | After new redemption |
|-------|--------|-------------------|---------------------|
| Invitation rows (original token) | 1 (unused) | 1 (unused) | 1 (unused) |
| Invitation rows (new token) | N/A | N/A | 1 (used) |
| Teacher actors for conflicting user_id | 1 (student) | 1 (student) | 1 (student) |
| Teacher actors for new user_id | 0 | 0 | 1 (teacher) |

---

## 8. Implementation Changes

### Fix: `UUID()` wrapper on already-typed UUID

**File:** `backend/app/api/v1/teacher_auth.py`  
**Lines:** 186–188 (normalization), 237 (removed `UUID()` wrapper)

**Defect:** `sync_teacher_account` called `UUID(user_id)` at line 237, but `_resolve_supabase_user_profile` returns `UUID(response.json()["id"])` — a `UUID` object, not a string. `UUID(uuid_object)` raises `AttributeError: 'UUID' object has no attribute 'replace'`. This bug was latent because existing API tests mock `get_by_user_id` to return `None`, so the code path never reached `UUID(user_id)` in tests.

**Fix:** Removed the redundant `UUID()` wrapper and added a normalization step:
```python
# Normalize user_id to a UUID (Supabase returns a UUID; tests may pass a string).
if isinstance(user_id, str):
    user_id = UUID(user_id)
...
user_id=user_id,  # user_id is already a UUID
```

This handles both string inputs (from test mocks) and UUID inputs (from real Supabase).

**No other code changes were made.** No migrations, no environment files, no credentials exposed.

---

## 9. Regression Test Results

### New tests (Batch 3C)

| Test File | Test | Result |
|-----------|------|--------|
| `tests/integration/test_teacher_invitation_concurrency.py` | `test_concurrent_invitation_redemption` | PASSED |
| `tests/integration/test_teacher_invitation_concurrency.py` | `test_actor_creation_failure_rolls_back_invitation` | PASSED |

### Existing tests (all pass)

| Test File | Count | Result |
|-----------|-------|--------|
| `tests/api/test_teacher_auth_sync.py` | 12 | PASSED |
| `tests/integration/test_teacher_invitations.py` | 8 | PASSED |
| Full backend suite | 998 | PASSED, 2 skipped |

**Full suite command:**
```
cd /Users/dilipc/Desktop/projects/STEMEDUCATION/backend
python3 -m pytest tests/ -q
```

**Result:** 998 passed, 2 skipped, 0 failed (~4:43 runtime)

### Frontend

| Check | Result |
|-------|--------|
| TypeScript (`tsc --noEmit`) | PASS |
| Production build (`next build`) | PASS |

---

## 10. Remaining Limitations

1. **Bootstrap gap:** The first teacher cannot be created through the invitation system (no existing teacher to issue invitations). This requires a manual database bootstrap operation by an authorized operator. Documented in Batch 3B report; not implemented here as instructed.

2. **No concurrency test for the HTTP endpoint directly:** Tests exercise `sync_teacher_account` through a mocked UnitOfWork rather than through the full FastAPI/Starlette HTTP stack. The database-level locking behavior is what matters, and it is verified.

3. **Dev token path:** `_resolve_dev_actor` allows a pre-seeded `DEV_AUTH_ACTOR_ID` to bypass Supabase in non-production. If that actor is teacher-typed, it can create invitations. This is development-only and requires explicit `.env` configuration.

---

## 11. Test Commands and Actual Results

```
cd /Users/dilipc/Desktop/projects/STEMEDUCATION/backend

# New concurrency + rollback tests
python3 -m pytest tests/integration/test_teacher_invitation_concurrency.py -v
# Result: 2 passed

# Teacher invitation test suite
python3 -m pytest tests/api/test_teacher_auth_sync.py tests/integration/test_teacher_invitations.py tests/integration/test_teacher_invitation_concurrency.py -v
# Result: 22 passed

# Full backend suite (regression)
python3 -m pytest tests/ -q
# Result: 998 passed, 2 skipped

# Frontend
cd /Users/dilipc/Desktop/projects/STEMEDUCATION/frontend
npx tsc --noEmit
# Result: clean
npx next build
# Result: clean
```

---

## 12. Final Verdict: PASS

| Question | Answer |
|----------|--------|
| Can two simultaneous requests redeem the same invitation? | **No** — FOR UPDATE row locking ensures exactly one succeeds; the other gets 404. Verified with real PostgreSQL + threading barrier. |
| Does a failed actor creation roll back invitation consumption? | **Yes** — UnitOfWork transaction rolls back both `mark_teacher_invitation_used` and `actors.save`. Invitation remains `used_at IS NULL`. Verified with real PostgreSQL. |
| Were both behaviors proven with real PostgreSQL integration tests? | **Yes** — Both tests use separate `Database` instances with live connections to the production PostgreSQL. |
| Did any implementation code need correction? | **Yes** — `teacher_auth.py` line 237: removed redundant `UUID(user_id)` wrapper that would fail when `user_id` is already a UUID object. Added string-to-UUID normalization for test compatibility. |
| What were the actual regression test results? | **998 passed, 2 skipped, 0 failed** — Full backend suite with no regressions. |

**Do not commit or push. Do not begin Batch 4.**