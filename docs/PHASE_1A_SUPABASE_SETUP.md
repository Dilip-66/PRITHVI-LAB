# PRITHVI LAB — Phase 1A Supabase Setup & Database Activation

**Read-only preparation document — no migrations applied, no remote database connected, no .env files modified, no secrets exposed.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Thu Dec 17 2026
**Infrastructure provider:** Supabase (PostgreSQL + Auth)
**Status:** PREPARED — awaiting your explicit approval before any remote migration or connection.

---

## State Definitions Used in This Document

| State | Meaning | Current Status |
|-------|---------|----------------|
| **Prepared** | Plan, scripts, and configuration reviewed and ready | ✅ This document |
| **Configured** | Environment variables, roles, and Supabase project settings defined | ❌ Not done (requires manual input from you) |
| **Connected** | Backend can reach PostgreSQL and `/health/ready` returns `"ready"` | ❌ Not done (requires `.env` + database) |
| **Verified** | All 5 migrations applied, schemas confirmed, test data readable via backend | ❌ Not done (requires your approval to apply migrations) |

---

## 1. Target Database Confirmation

| Item | Value | Source |
|------|-------|--------|
| Provider | Supabase (managed PostgreSQL + Auth) | Selected by you for Phase 1A |
| PostgreSQL version | 17 | `supabase/config.toml` line 42 (`major_version = 17`) |
| Database name | To be determined by you | Not yet provisioned |
| Host | Supabase project host (e.g., `db.xxx.supabase.co`) | To be obtained from Supabase dashboard |
| Port | 5432 (Supabase default) | Standard PostgreSQL |
| Connection role | Dedicated application role (to be created) | See Section 4 |
| SSL mode | `require` | Supabase requires TLS |

**Current state:** No database is provisioned. No `DATABASE_URL` exists. No `backend/.env` file exists (only `backend/.env.example`).

---

## 2. Migration Execution Order

The five migrations must be applied **in chronological order** (by filename prefix). Each depends on the previous one.

| Order | File | Purpose | pgcrypto Required? | btree_gist Required? | Safe on Fresh DB? |
|-------|------|---------|-------------------|---------------------|-------------------|
| 1 | `202611160001_initial_schema.sql` | Actors, sessions, groups, experiments, revisions, review grants/reviews, idempotency, RLS enable (no policies) | **Yes** (`gen_random_uuid()` in 10 tables) | No | ✅ Yes, if pgcrypto available |
| 2 | `202611170001_group_management.sql` | Backfill `session_id` on `group_memberships`, FK + unique constraints | No | No | ✅ Yes (guardrails only trigger on dirty DB) |
| 3 | `202611180001_classroom_investigation.sql` | Classrooms, investigation session metadata, runner actors, group credentials, workspace states, role assignments, audit events | **Yes** (`gen_random_uuid()`) | No | ✅ Yes, if pgcrypto available |
| 4 | `202611180002_classroom_codes_and_memberships.sql` | Classroom join codes, classroom memberships | **Yes** (`gen_random_uuid()`) | No | ✅ Yes, if pgcrypto available |
| 5 | `202611180003_equipment_network.sql` | Equipment network: hubs, schools, kits, bookings with GiST exclusion constraint | **Yes** (`gen_random_uuid()`) | **Yes** (`CREATE EXTENSION IF NOT EXISTS btree_gist`) | ✅ Yes, if pgcrypto + btree_gist available |

**Total tables:** 35+ (actors, classrooms, classroom_sessions, session_memberships, classroom_groups, group_memberships, experiments, experiment_revisions, teacher_review_grants, teacher_reviews, idempotency_records, audit_events, group_access_credentials, session_workspace_states, group_role_assignments, classroom_memberships, hub_clusters, equipment_hubs, schools, school_memberships, school_locations, hub_memberships, equipment_kits, equipment_components, kit_availability_blocks, equipment_bookings, equipment_booking_events, kit_preparation_records, equipment_dispatches, equipment_returns, kit_inspections, kit_maintenance_records, equipment_exceptions, kit_inventory_events, equipment_notifications)

**Extensions required:**
- `pgcrypto` — used by `gen_random_uuid()` in migrations 1, 3, 4, 5. **Not explicitly created** in any migration. Supabase enables pgcrypto by default on managed instances; self-hosted Postgres may require manual `CREATE EXTENSION IF NOT EXISTS pgcrypto`.
- `btree_gist` — explicitly created in migration 5 (`CREATE EXTENSION IF NOT EXISTS btree_gist`). Required for the `equipment_bookings_confirmed_no_overlap` GiST exclusion constraint.

**Migration 2 guardrails:** Contains `RAISE EXCEPTION` checks if existing data has duplicate active memberships/leaders/group names. These only trigger on non-empty databases. On a fresh database, they pass trivially.

---

## 3. Existing Database State

| Check | Result | Evidence |
|-------|--------|----------|
| Database provisioned | ❌ No | No `DATABASE_URL`, no `.env`, no Supabase project linked |
| Migrations applied | ❌ No | No database instance exists to apply against |
| `pgcrypto` extension | ❌ Unknown | No database to inspect; must be confirmed on target |
| `btree_gist` extension | ❌ Unknown | No database to inspect; migration 5 creates it if missing |
| RLS enabled | ❌ N/A | No database exists; migrations enable RLS on all tables but create zero policies |
| Backend DB connection | ❌ 503 on all DB endpoints | `backend/app/main.py:21-22` — if `DATABASE_URL` is empty, `app.state.database = None`; `get_unit_of_work()` returns 503 |

**Conclusion:** The database does not yet exist. All migration application and connection testing must happen after you provision the Supabase project and provide credentials.

---

## 4. Database Role and RLS Security

### 4.1 Current Backend Connection Strategy

The backend connects via **raw `psycopg_pool.ConnectionPool`** (`backend/app/core/database.py`):

- Connection string comes entirely from `DATABASE_URL` (role, password, host, port, dbname all embedded).
- `Database.__init__` raises `ValueError` if `DATABASE_URL` is empty.
- Pool: `min_size=1`, `max_size=5`, `timeout=10.0`.
- `Database.connection()` context manager: commits on success, rolls back on exception.
- `app.state.database` is set only if `settings.DATABASE_URL.strip()` is non-empty (`backend/app/main.py:21`).

### 4.2 Role Decision Required (Before Provisioning)

The migrations enable **Row Level Security (RLS) on all 35+ tables but create zero RLS policies.** This means:

| Connection Role | RLS Behavior | Recommendation |
|-----------------|--------------|----------------|
| Database owner / superuser | Bypasses RLS entirely | Simple but over-privileged |
| Restricted app role (no `BYPASSRLS`, no policies) | **All queries blocked** — no rows visible (0 policies = no access) | Would cause 500 errors on every DB operation |
| Dedicated app role with `BYPASSRLS` | Bypasses RLS; authorization enforced entirely in FastAPI | **Recommended** — matches existing "trusted backend" architecture |
| Dedicated app role without `BYPASSRLS` + RLS policies written | RLS enforced at DB layer | More secure but requires writing 35+ policies (not in current migrations) |

**Recommended approach (Option A — matches existing design):**
1. Create a dedicated non-owner application role (e.g., `prithvi_app`) in Supabase.
2. Grant it `BYPASSRLS` so it can read/write all tables.
3. `DATABASE_URL` connects as `prithvi_app`.
4. All application-level authorization remains in FastAPI services (existing `get_current_teacher`, `get_current_student`, `_require_active_member`, `can_review_experiment`, etc.).
5. Never expose the `service_role` key to the browser.
6. The migration comments already state: *"Access is intended through the trusted backend. Do not expose the Supabase service-role key to the browser or mobile client."*

**Decision needed from you before provisioning:** Confirm you want Option A (trusted backend, `BYPASSRLS` on app role) or if you prefer to write RLS policies (Option B, more work, not currently supported by migrations).

### 4.3 Frontend Direct Table Access

- The frontend does **not** directly access Supabase application tables. All data access goes through the FastAPI backend (`NEXT_PUBLIC_API_URL`).
- The frontend conditionally initializes a Supabase client (`@supabase/supabase-js`) **only for Auth** (sign-in/sign-up), using `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`. When these are unset, `getSupabase()` returns `null`.

---

## 5. Dedicated Runtime Application Role — Preparation

Since no database exists yet, the role must be created **after** you provision the Supabase project. Here is the exact SQL to run in the Supabase SQL Editor (or via `psql`) **after** provisioning:

```sql
-- Run this in the Supabase SQL Editor after project creation
-- Creates a dedicated application role for the FastAPI backend

-- 1. Ensure pgcrypto is available (Supabase enables by default, but verify)
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 2. Create the application role (no login password via SQL — manage in Supabase)
--    The actual password is embedded in DATABASE_URL, which you set in .env
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'prithvi_app') THEN
        CREATE ROLE prithvi_app NOINHERIT;
    END IF;
END
$$;

-- 3. Grant Bypass RLS so the trusted backend can read/write all tables
--    Authorization is enforced in FastAPI, not at the DB row level
ALTER ROLE prithvi_app BYPASSRLS;

-- 4. Grant schema and table privileges
GRANT USAGE ON SCHEMA public TO prithvi_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO prithvi_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO prithvi_app;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO prithvi_app;

-- 5. Default privileges for future tables (migrations create new tables)
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO prithvi_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO prithvi_app;
```

**Connection string format for `DATABASE_URL`:**
```
postgresql://prithvi_app:<YOUR_PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres?sslmode=require
```

Replace `<YOUR_PASSWORD>` and `<PROJECT_REF>` with values from your Supabase project settings.

---

## 6. Secure Backend Environment Configuration

### 6.1 Required Environment Variables

| Variable | Source | Secret? | Example (redacted) | Currently Set? |
|----------|--------|---------|-------------------|----------------|
| `DATABASE_URL` | Supabase project → Settings → Database | **Yes** | `postgresql://prithvi_app:***@db.*.supabase.co:5432/postgres?sslmode=require` | ❌ No |
| `SUPABASE_URL` | Supabase project → Settings → API | **Yes** | `https://*.supabase.co` | ❌ No |
| `SUPABASE_KEY` | Supabase project → Settings → API → `service_role` key | **Yes** | `eyJ***` | ❌ No |
| `JOIN_CODE_PEPPER` | Generate a long random string | **Yes** | `***` | ❌ No |
| `CORS_ORIGINS` | Your frontend production domain | No | `https://prithvilab.example` | Defaults to localhost |
| `ENVIRONMENT` | Set to `"production"` | No | `production` | Defaults to `development` |
| `DEV_AUTH_TOKEN` | Must be empty in production | **Yes** | (unset) | ❌ Not set |
| `DEV_AUTH_ACTOR_ID` | Must be empty in production | No | (unset) | ❌ Not set |

**Important:** Do **not** create or modify `.env` files. You must set these variables through your hosting platform's secret store (Vercel Environment Variables, Railway Vars, etc.) or manually create `backend/.env` outside the repository (it is gitignored).

### 6.2 Frontend Environment Variables

| Variable | Source | Secret? | Example (redacted) | Currently Set? |
|----------|--------|---------|-------------------|----------------|
| `NEXT_PUBLIC_API_URL` | Your backend production URL | No | `https://api.prithvilab.example` | ❌ No (defaults to localhost) |
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project → Settings → API | No | `https://*.supabase.co` | ❌ No |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase project → Settings → API → `anon public` key | No | `eyJ***` | ❌ No |

---

## 7. Supabase Auth Integration Configuration

### 7.1 What Already Exists in Code

- **Frontend** (`frontend/src/lib/auth.ts`): Conditionally initializes Supabase client when `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` are set. Supports `signInWithPassword`, `signUpStudentWithPassword`, `signInStudentWithPassword`, `signOutStudent`, `sendPasswordReset`. Falls back to dev-token path when Supabase is not configured.
- **Backend** (`backend/app/api/dependencies.py`): `get_current_actor` verifies Supabase bearer tokens via `GET /auth/v1/user` using `SUPABASE_KEY`. Resolves actor via `actors.get_by_user_id(user_id)`.
- **Supabase config** (`supabase/config.toml`): Auth enabled, email confirmations off by default, JWT expiry 3600s, `site_url = "http://127.0.0.1:3000"`, `enable_signup = true`, `minimum_password_length = 6`.

### 7.2 Required Supabase Auth Settings (to configure in Supabase Dashboard)

| Setting | Value | Purpose |
|---------|-------|---------|
| Site URL | `https://prithvilab.example` (your frontend domain) | Used for redirect URLs and email templates |
| Redirect URLs | `https://prithvilab.example/login`, `https://prithvilab.example/auth/callback` | Allowed callback URLs for auth flows |
| JWT expiry | `3600` (1 hour) | Access token lifetime |
| Enable email confirmations | `false` (or `true` if you want verified emails) | Controls whether new users must confirm email |
| Enable signups | `true` | Allows student self-registration |
| Password min length | `6` | Minimum password strength |
| SMTP | Configure for production email delivery | Password resets, confirmations |

### 7.3 Auth Flow (After Configuration)

```
Student Registration:
  Frontend: signUpStudentWithPassword(email, password, displayName)
    → Supabase Auth signUp → creates auth user
    → setStudentToken(accessToken)
    → syncStudentProfile(displayName) → POST /api/v1/student/auth/sync
    → Backend verifies token, links actors.user_id to Supabase auth UUID
    → Redirect to /student/dashboard

Student/Teacher Login:
  Frontend: signInWithPassword(email, password)
    → Supabase Auth signInWithPassword
    → setToken/setStudentToken(accessToken)
    → Redirect to dashboard

API Requests:
  Frontend: Authorization: Bearer <Supabase JWT>
  Backend: get_current_actor() → verifies via Supabase /auth/v1/user → resolves actor → enforces RBAC
```

---

## 8. Existing Backend Database Connection Code — Verified

| File | Line(s) | Behavior | Status |
|------|---------|----------|--------|
| `backend/app/core/database.py` | 14-46 | `Database` class owns `ConnectionPool`; raises `ValueError` if `DATABASE_URL` empty | ✅ Implemented correctly |
| `backend/app/main.py` | 15-31 | `lifespan` opens pool if `DATABASE_URL.strip()` non-empty; sets `app.state.database` | ✅ Implemented correctly |
| `backend/app/api/dependencies.py` | 26-38 | `get_unit_of_work()` raises 503 if `app.state.database` is `None` | ✅ Correct fail-safe |
| `backend/app/core/config.py` | 38 | `DATABASE_URL: str = Field(default="", repr=False)` | ✅ Secret not logged |
| `backend/app/core/config.py` | 42 | `JOIN_CODE_PEPPER: str = Field(default="", repr=False)` | ✅ Secret not logged |

**Finding:** The backend will return **503 Service Unavailable** on all database-backed endpoints until `DATABASE_URL` is configured. This is a correct fail-safe — no silent data loss.

---

## 9. Safe Migration Execution Plan

### 9.1 Pre-Migration Checklist (Before You Approve)

- [ ] Supabase project created
- [ ] `pgcrypto` extension confirmed available (Supabase default)
- [ ] Dedicated `prithvi_app` role created with `BYPASSRLS`
- [ ] `DATABASE_URL` value obtained from Supabase
- [ ] `JOIN_CODE_PEPPER` generated (long random string)
- [ ] `SUPABASE_URL` and `SUPABASE_KEY` (service_role) obtained
- [ ] Decision made on RLS strategy (Option A recommended)

### 9.2 Migration Execution Steps (After Your Approval)

1. **Set environment variables** in your platform secret store (not committed to git).
2. **Start backend** locally or in staging with `DATABASE_URL` pointing to the new database.
3. **Apply migrations in order:**
   ```
   psql "$DATABASE_URL" -f supabase/migrations/202611160001_initial_schema.sql
   psql "$DATABASE_URL" -f supabase/migrations/202611170001_group_management.sql
   psql "$DATABASE_URL" -f supabase/migrations/202611180001_classroom_investigation.sql
   psql "$DATABASE_URL" -f supabase/migrations/202611180002_classroom_codes_and_memberships.sql
   psql "$DATABASE_URL" -f supabase/migrations/202611180003_equipment_network.sql
   ```
4. **Verify each migration succeeded** before proceeding to the next.
5. **Run `/health/ready`** — should return `"ready"`.
6. **Do NOT reset or drop an existing database.** If a database already has data, migration 2's guardrails may raise exceptions.

### 9.3 Post-Migration Verification Queries

```sql
-- Confirm all tables exist
SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;

-- Confirm RLS is enabled on all tables
SELECT relname, relrowsecurity FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r';

-- Confirm zero RLS policies (expected — backend mediates access)
SELECT * FROM pg_policies WHERE schemaname = 'public';

-- Confirm extensions
SELECT * FROM pg_extension WHERE extname IN ('pgcrypto', 'btree_gist');
```

---

## 10. Potential Risks

| # | Risk | Severity | Mitigation |
|---|------|----------|------------|
| 1 | `pgcrypto` not available on target | High | Confirm before applying migration 1; run `CREATE EXTENSION IF NOT EXISTS pgcrypto` if needed |
| 2 | RLS enabled but zero policies | High | Use `prithvi_app` role with `BYPASSRLS` (Option A); never expose `service_role` to browser |
| 3 | Migration 2 guardrails on dirty DB | Medium | Only apply to fresh/empty database; resolve duplicates first if re-applying |
| 4 | `btree_gist` extension creation requires superuser | Medium | Supabase managed instances allow this; self-hosted may need superuser |
| 5 | `DATABASE_URL` with special characters | Medium | URL-encode the password in the connection string |
| 6 | Dev tokens accidentally left in production | Medium | Ensure `DEV_AUTH_TOKEN`, `DEV_AUTH_STUDENT_TOKEN`, `DEV_AUTH_HUB_TOKEN` are empty/unset when `ENVIRONMENT=production` |
| 7 | `service_role` key exposed to frontend | Critical | Never set `SUPABASE_KEY` (service_role) in frontend env; only `NEXT_PUBLIC_SUPABASE_ANON_KEY` |

---

## 11. Exact Credentials You Must Configure Manually

These values **must come from you** — they cannot be generated or read from the repository:

| Credential | Where to Obtain | Format | Where to Set |
|------------|-----------------|--------|--------------|
| Supabase Project Reference ID | Supabase dashboard → Project Settings | `xxxxxxxxxxxx` | Part of `DATABASE_URL` host |
| Supabase Database Password | Supabase dashboard → Settings → Database | `***` | `DATABASE_URL` |
| `SUPABASE_URL` | Supabase dashboard → Settings → API | `https://<ref>.supabase.co` | Backend env + `NEXT_PUBLIC_SUPABASE_URL` |
| `SUPABASE_KEY` (service_role) | Supabase dashboard → Settings → API → service_role | `eyJ...` | Backend env only (NOT frontend) |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase dashboard → Settings → API → anon public | `eyJ...` | Frontend env only |
| `JOIN_CODE_PEPPER` | You generate (32+ char random string) | `***` | Backend env |
| `DATABASE_URL` | Construct from above | `postgresql://prithvi_app:<pass>@db.<ref>.supabase.co:5432/postgres?sslmode=require` | Backend env |
| `CORS_ORIGINS` | Your frontend domain | `https://prithvilab.example` | Backend env |
| `NEXT_PUBLIC_API_URL` | Your backend URL | `https://api.prithvilab.example` | Frontend env |

**None of these values exist in the repository.** You must provide them.

---

## 12. What I Will NOT Do (Until You Approve)

- ❌ Connect to any remote database
- ❌ Apply any migration
- ❌ Create or modify `.env` files
- ❌ Generate or expose actual secrets
- ❌ Modify any source code
- ❌ Create or drop database tables
- ❌ Reset an existing database

---

## 13. Next Step — Your Approval Needed

Please confirm:

1. **Target database:** Supabase project provisioned (or confirm you will provision it)
2. **Role strategy:** Option A (dedicated `prithvi_app` role with `BYPASSRLS`, FastAPI handles authorization) — or do you prefer Option B (RLS policies)?
3. **Credentials:** You will provide `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER`, and frontend env vars through your platform's secret store
4. **Migration approval:** Once credentials are set, you will approve migration application

**After your approval, I will:**
- Document the exact `psql` commands for migration application
- Provide the verification queries to confirm schema and RLS state
- Help you test the backend connection (`/health/ready`)

---

**Current state summary:** Prepared ✅ | Configured ❌ | Connected ❌ | Verified ❌
