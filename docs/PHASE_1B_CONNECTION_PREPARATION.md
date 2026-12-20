# PRITHVI LAB — Phase 1B Supabase Connection Preparation

**Read-only preparation document — no source code modified, no migrations applied, no remote database connected, no credentials exposed.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Thu Dec 17 2026
**Infrastructure provider:** Supabase (PostgreSQL + Auth)
**Status:** PREPARED — awaiting your manual configuration and migration approval.

---

## State Definitions

| State | Meaning | Current Status |
|-------|---------|----------------|
| **Prepared** | Plan, env var inventory, and connection analysis documented | ✅ This document |
| **Configured** | `.env` files created, Supabase project linked | ❌ Awaiting your manual input |
| **Connected** | Backend reaches PostgreSQL; `/health/ready` returns `"ready"` | ❌ Awaiting configuration |
| **Verified** | Migrations applied, schema confirmed, test queries succeed | ❌ Awaiting your approval |

---

## 1. Backend Environment Variables

All backend variables are read from `backend/app/core/config.py` via `pydantic-settings` (`BaseSettings`, `env_file=".env"`). Values are loaded from `backend/.env` (which does **not** currently exist — only `backend/.env.example` is tracked).

| Variable | Type | Purpose | Secret? | Required for Connection? | Source in Your Supabase Dashboard |
|----------|------|---------|---------|--------------------------|-----------------------------------|
| `DATABASE_URL` | `str` | PostgreSQL connection string for `psycopg_pool.ConnectionPool`. All DB-backed endpoints return 503 if empty. | **Yes** | **Yes** | Settings → Database → URI (Session Pooler) |
| `SUPABASE_URL` | `str` | Base URL for Supabase Auth API. Used in `_resolve_supabase_user_id()` to call `{SUPABASE_URL}/auth/v1/user`. | **Yes** | **Yes** (for Auth) | Settings → API → Project URL |
| `SUPABASE_KEY` | `str` | Sent as `apikey` header when verifying Supabase bearer tokens at `/auth/v1/user`. | **Yes** | **Yes** (for Auth) | Settings → API → `anon public` key OR `service_role` key |
| `JOIN_CODE_PEPPER` | `str` | HMAC-SHA256 secret for signing join codes and group access tokens. Session start and access-code generation return 503 if empty. | **Yes** | Yes (for classroom flows) | You generate (32+ char random string) |
| `CORS_ORIGINS` | `str` | Comma-separated browser origins allowed to call the API. Normalized by `parse_cors_origins()` (trailing slashes stripped). | No | No | Your frontend production domain |
| `ENVIRONMENT` | `str` | Controls whether dev-token bypass is honoured. Must be `"production"` to disable `DEV_AUTH_TOKEN` paths. | No | No | Set to `production` |
| `APP_NAME` | `str` | API title | No | No | Default: `"PRITHVI LAB API"` |
| `APP_VERSION` | `str` | API version | No | No | Default: `"0.1.0"` |
| `HOST` | `str` | Bind host | No | No | Default: `"127.0.0.1"` |
| `PORT` | `int` | Bind port | No | No | Default: `8000` |

### Dev-token variables (must be EMPTY in production)

| Variable | Purpose | Production Value |
|----------|---------|------------------|
| `DEV_AUTH_TOKEN` | Development-only bearer token bypass | Empty / unset |
| `DEV_AUTH_ACTOR_ID` | Actor ID resolved by dev token | Empty / unset |
| `DEV_AUTH_STUDENT_TOKEN` | Development-only student token bypass | Empty / unset |
| `DEV_AUTH_STUDENT_ACTOR_ID` | Student actor ID resolved by dev student token | Empty / unset |
| `DEV_AUTH_HUB_TOKEN` | Development-only hub-operator token bypass | Empty / unset |
| `DEV_AUTH_HUB_ACTOR_ID` | Hub actor ID resolved by dev hub token | Empty / unset |

**Critical:** In `backend/app/api/dependencies.py`, `_resolve_dev_actor()` returns `None` when `ENVIRONMENT.lower() == "production"`. Dev tokens are **only** honoured in non-production environments.

---

## 2. Frontend Environment Variables

Frontend variables are read via `process.env.*` in browser code. They are **public** (safe to expose in frontend bundles) because they are prefixed with `NEXT_PUBLIC_`.

| Variable | File | Purpose | Secret? | Required? |
|----------|------|---------|---------|-----------|
| `NEXT_PUBLIC_API_URL` | `frontend/src/lib/api.ts:11`, `frontend/src/app/lab/page.tsx:60` | FastAPI backend base URL. Defaults to `http://127.0.0.1:8000` / `http://localhost:8000`. | No | **Yes** |
| `NEXT_PUBLIC_SUPABASE_URL` | `frontend/src/lib/auth.ts:18` | Supabase client URL for Auth. Client is `null` (auth falls back to dev-token path) if unset. | No | **Yes** (for student signup/login) |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `frontend/src/lib/auth.ts:19` | Supabase anon key for client-side Auth. | No | **Yes** (for student signup/login) |

**Important:** `SUPABASE_KEY` (the backend's `apikey`) must **never** be set as a frontend `NEXT_PUBLIC_` variable. It is a backend-only secret.

---

## 3. Supabase Auth Token Verification Analysis

### Exact Backend Implementation

File: `backend/app/api/dependencies.py`, function `_resolve_supabase_user_id()` (lines 196-228)

```python
url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user"
headers = {
    "apikey": settings.SUPABASE_KEY,
    "Authorization": f"Bearer {credentials.credentials}",
}
async with httpx.AsyncClient(timeout=5.0) as client:
    response = await client.get(url, headers=headers)
```

### What the Backend Sends

| Header | Value | Source |
|--------|-------|--------|
| `apikey` | `settings.SUPABASE_KEY` | Backend env var `SUPABASE_KEY` |
| `Authorization` | `Bearer <user's JWT>` | From the client's `Authorization` header |

### Is the Publishable (Anon) Key Sufficient?

**Yes — for token verification, the Publishable key (anon public key) is sufficient.**

The `/auth/v1/user` endpoint validates the user's JWT (in the `Authorization` header) and returns the user's UUID. The `apikey` header authenticates the API request to Supabase's Auth API. The `anon` key is designed for exactly this kind of public API access.

**However**, consider these nuances:

| Scenario | Recommended Key | Reason |
|----------|----------------|--------|
| Token verification only (`/auth/v1/user`) | Publishable / anon key | Sufficient; validates the JWT and returns user UUID |
| Future direct Supabase DB access from backend | Service role key | Required to bypass RLS if backend ever queries Supabase tables directly |
| Backend uses raw `psycopg` (current design) | Not needed for DB | Backend connects via `DATABASE_URL` directly, not through Supabase client |

**Current codebase design:** The backend connects to PostgreSQL directly via `psycopg` (`DATABASE_URL`), not through the Supabase client. It only calls Supabase's Auth API (`/auth/v1/user`) for token verification. Therefore:

- **Minimum required key:** Publishable (anon public) key — sufficient for `/auth/v1/user`
- **Optional but broader:** Service role key — provides admin access if needed later, but not required by current code

**Mapping for your credentials:**

| Your Credential | Maps to Backend Var | Maps to Frontend Var |
|-----------------|--------------------|----------------------|
| Supabase Project URL | `SUPABASE_URL` | `NEXT_PUBLIC_SUPABASE_URL` |
| Supabase Publishable key | `SUPABASE_KEY` (sufficient) | `NEXT_PUBLIC_SUPABASE_ANON_KEY` |
| Supabase Session Pooler URI | `DATABASE_URL` | (not used by frontend) |
| Database password | Embedded in `DATABASE_URL` | (not used directly) |

---

## 4. Session Pooler URI Compatibility

### Backend psycopg Configuration

File: `backend/app/core/database.py`

```python
class Database:
    def __init__(self, database_url: str, min_size=1, max_size=5, timeout=10.0):
        self._pool = ConnectionPool(
            conninfo=database_url,
            min_size=min_size,
            max_size=max_size,
            timeout=timeout,
            open=False,
        )
```

Uses `psycopg_pool.ConnectionPool` with `conninfo` as a connection string.

### Supabase Session Pooler URI Format

Supabase Session Pooler URIs typically look like:

```
postgresql://postgres.<PROJECT_REF>:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres
```

### Compatibility Assessment

| psycopg Requirement | Session Pooler URI | Compatible? |
|--------------------|-------------------|-------------|
| Scheme `postgresql://` | ✅ Present | Yes |
| Host | ✅ `<REGION>.pooler.supabase.com` | Yes |
| Port | ✅ `5432` (default) | Yes |
| User | ✅ `postgres.<PROJECT_REF>` | Yes |
| Password | ✅ Embedded in URI | Yes |
| Database name | ✅ `/postgres` | Yes |
| SSL | ⚠️ May need `?sslmode=require` | Add if not present |

**Recommendation:** Append `?sslmode=require` to the Session Pooler URI if it is not already included, because Supabase requires TLS for all connections.

Example (placeholders only — do not use real values):

```
postgresql://postgres.abcdef123456:YOUR_DB_PASSWORD@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require
```

### Pool Sizing

Current backend config: `min_size=1`, `max_size=5`, `timeout=10.0`. This is conservative and safe for a small-to-medium school deployment. The Session Pooler manages connections on the Supabase side, so this local pool sits on top of it.

---

## 5. Migration Execution Plan

### Required Execution Order

The five migrations must be applied **in chronological filename order**. Each depends on the previous one.

| Order | File | Purpose | pgcrypto Required? | btree_gist Required? |
|-------|------|---------|-------------------|---------------------|
| 1 | `202611160001_initial_schema.sql` | Actors, sessions, groups, experiments, revisions, review grants/reviews, idempotency, RLS enable | **Yes** (`gen_random_uuid()` in 10 tables) | No |
| 2 | `202611170001_group_management.sql` | Backfill `session_id` on `group_memberships`, FK + unique constraints | No | No |
| 3 | `202611180001_classroom_investigation.sql` | Classrooms, investigation session metadata, runner actors, group credentials, workspace states, role assignments, audit events | **Yes** (`gen_random_uuid()`) | No |
| 4 | `202611180002_classroom_codes_and_memberships.sql` | Classroom join codes, classroom memberships | **Yes** (`gen_random_uuid()`) | No |
| 5 | `202611180003_equipment_network.sql` | Equipment network: hubs, schools, kits, bookings with GiST exclusion constraint | **Yes** (`gen_random_uuid()`) | **Yes** (`CREATE EXTENSION IF NOT EXISTS btree_gist`) |

### Database Privileges Required

The role used in `DATABASE_URL` must have:

| Privilege | Reason |
|-----------|--------|
| `CREATE EXTENSION` | `pgcrypto` (migration 1, 3, 4, 5 use `gen_random_uuid()`); `btree_gist` (migration 5) |
| `CREATE TABLE` | All migrations create tables |
| `ALTER TABLE` | Adding columns, constraints, RLS enable |
| `CREATE INDEX` | All migrations create indexes |
| `CREATE TRIGGER` / `CREATE FUNCTION` | Migration 1 creates trial validation, ownership immutability, append-only triggers |
| `GRANT` | If creating a dedicated app role |

**Supabase note:** On Supabase managed instances, `pgcrypto` is typically enabled by default. `btree_gist` can be created via migration 5's `CREATE EXTENSION IF NOT EXISTS btree_gist`.

### Existing RLS Configuration

| Table | RLS Enabled? | RLS Policies Created? |
|-------|-------------|----------------------|
| All 35+ tables | ✅ Yes (via `ALTER TABLE ... ENABLE ROW LEVEL SECURITY`) | ❌ **None** |

**Critical finding:** RLS is enabled on every table but **zero policies exist**. This means:
- If the backend connects as a table owner / superuser: RLS is bypassed (owners bypass RLS unless `FORCE ROW LEVEL SECURITY` is set).
- If the backend connects as a restricted non-owner role: **all queries are blocked** (0 policies = no rows visible), causing 500 errors.

**Recommended role strategy:** Create a dedicated application role (e.g., `prithvi_app`) with `BYPASSRLS`. Authorization is enforced entirely in FastAPI services (existing `get_current_teacher`, `get_current_student`, `_require_active_member`, etc.). This matches the migration comment: *"Access is intended through the trusted backend."*

### Migration 2 Guardrails

Migration 2 contains `RAISE EXCEPTION` checks that trigger only on **non-empty** databases with:
- Duplicate active memberships per session/actor
- Multiple active leaders per group
- Duplicate active group names per session

On a fresh/empty database, these pass trivially. **Do not apply to a database that already has data** without resolving duplicates first.

---

## 6. Code Changes Genuinely Required Later

The existing backend database connection code is correctly implemented. No source code changes are strictly required to connect to Supabase. However, the following will be needed before production operation:

| Area | File | Change Needed | Priority |
|------|------|---------------|----------|
| Environment configuration | `backend/.env` (new, gitignored) | Add `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER`, `CORS_ORIGINS`, `ENVIRONMENT=production` | Blocker |
| Frontend configuration | Hosting platform env vars | Add `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Blocker |
| Database role | Supabase SQL Editor | Create `prithvi_app` role with `BYPASSRLS`; grant table/sequence privileges | Blocker |
| Migration application | `psql` against Supabase | Apply all 5 migrations in order | Blocker |
| RLS strategy decision | Architecture decision | Confirm `BYPASSRLS` on app role vs writing RLS policies | Blocker |
| Demo data removal | Multiple files (see `docs/PHASE_1_DEMO_DATA_AUDIT.md`) | Remove `/demo` endpoint, hardcoded trials, demo credentials | High (before production) |
| RLS policies (if not using BYPASSRLS) | New migration | Write policies for all 35+ tables | High (if Option B chosen) |
| Frontend lint errors | 45 errors / 22 warnings | Fix `setState-in-effect` errors | Medium |

**No application source code needs to change for the database connection itself.** The `Database` class, `UnitOfWork`, and dependency injection already handle `DATABASE_URL` correctly.

---

## 7. Local Connection Verification Commands

Run these **after** you have set `DATABASE_URL` in your backend environment and started the backend:

### 7.1 Backend Health Checks

```bash
# Liveness (no DB required)
curl https://your-backend-domain.example/health

# Readiness (requires DATABASE_URL + connected pool)
curl https://your-backend-domain.example/health/ready
```

Expected `/health/ready` response: `{"ready": true}` or similar indication that the database pool is open.

### 7.2 Database Schema Verification (via psql)

```bash
# Confirm all tables exist
psql "$DATABASE_URL" -c "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;"

# Confirm RLS is enabled on all tables
psql "$DATABASE_URL" -c "SELECT relname, relrowsecurity FROM pg_class WHERE relnamespace = 'public'::regnamespace AND relkind = 'r';"

# Confirm zero RLS policies (expected — backend mediates access)
psql "$DATABASE_URL" -c "SELECT * FROM pg_policies WHERE schemaname = 'public';"

# Confirm extensions
psql "$DATABASE_URL" -c "SELECT * FROM pg_extension WHERE extname IN ('pgcrypto', 'btree_gist');"
```

### 7.3 Backend API Verification

```bash
# Stateless endpoint (no DB required)
curl https://your-backend-domain.example/api/v1/pendulum/demo

# DB-backed endpoint (requires DATABASE_URL + migrations)
curl -H "Authorization: Bearer YOUR_TOKEN" https://your-backend-domain.example/api/v1/auth/me
```

---

## 8. Exact Next Manual Steps

### Step 1: Gather Credentials (from your Supabase dashboard)

Obtain these from **Settings → API** and **Settings → Database**:

| Credential | Dashboard Location | Maps To |
|------------|-------------------|---------|
| Project URL | Settings → API | `SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_URL` |
| Anon public key | Settings → API | `SUPABASE_KEY` / `NEXT_PUBLIC_SUPABASE_ANON_KEY` |
| Service role key | Settings → API | `SUPABASE_KEY` (optional alternative) |
| Session Pooler URI | Settings → Database | `DATABASE_URL` |
| Database password | Settings → Database | Embedded in `DATABASE_URL` |

### Step 2: Generate `JOIN_CODE_PEPPER`

Create a 32+ character random string. Do not reuse this elsewhere.

### Step 3: Set Backend Environment Variables

Create `backend/.env` (gitignored — do not commit):

```
DATABASE_URL=postgresql://postgres.<PROJECT_REF>:<PASSWORD>@<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
SUPABASE_URL=https://<PROJECT_REF>.supabase.co
SUPABASE_KEY=<ANON_PUBLIC_KEY_OR_SERVICE_ROLE_KEY>
JOIN_CODE_PEPPER=<YOUR_32_CHAR_RANDOM_STRING>
CORS_ORIGINS=https://your-frontend-domain.example
ENVIRONMENT=production
```

Leave `DEV_AUTH_*` variables empty/unset.

### Step 4: Set Frontend Environment Variables

In your hosting platform (Vercel, etc.):

```
NEXT_PUBLIC_API_URL=https://your-backend-domain.example
NEXT_PUBLIC_SUPABASE_URL=https://<PROJECT_REF>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<ANON_PUBLIC_KEY>
```

### Step 5: Create Application Role in Supabase

Run in Supabase SQL Editor:

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'prithvi_app') THEN
        CREATE ROLE prithvi_app NOINHERIT;
    END IF;
END $$;

ALTER ROLE prithvi_app BYPASSRLS;
GRANT USAGE ON SCHEMA public TO prithvi_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO prithvi_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO prithvi_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON TABLES TO prithvi_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL PRIVILEGES ON SEQUENCES TO prithvi_app;
```

### Step 6: Apply Migrations (YOUR APPROVAL REQUIRED)

Run in order against your Supabase database:

```
psql "$DATABASE_URL" -f supabase/migrations/202611160001_initial_schema.sql
psql "$DATABASE_URL" -f supabase/migrations/202611170001_group_management.sql
psql "$DATABASE_URL" -f supabase/migrations/202611180001_classroom_investigation.sql
psql "$DATABASE_URL" -f supabase/migrations/202611180002_classroom_codes_and_memberships.sql
psql "$DATABASE_URL" -f supabase/migrations/202611180003_equipment_network.sql
```

### Step 7: Start Backend and Verify

```
cd backend
uvicorn app.main:app --port 8000
```

Then:
```bash
curl https://your-backend-domain.example/health/ready
```

Should return a ready status indicating the database pool is connected.

---

## 9. What I Will NOT Do (Until You Approve)

- ❌ Connect to your Supabase database
- ❌ Apply any migration
- ❌ Create or modify `.env` files
- ❌ Generate or expose actual credentials
- ❌ Modify any source code
- ❌ Create or drop database tables
- ❌ Reset an existing database

---

## Summary

| Item | Status |
|------|--------|
| Backend connection code | ✅ Correctly implemented, ready for `DATABASE_URL` |
| Supabase Auth verification | ✅ Uses `SUPABASE_KEY` as `apikey`; Publishable key sufficient |
| Session Pooler compatibility | ✅ Compatible with psycopg; add `?sslmode=require` |
| Migration order | ✅ Documented (1→5, chronological) |
| RLS strategy | ⚠️ Decision needed: `BYPASSRLS` app role (recommended) vs RLS policies |
| `.env` files | ❌ Not created (awaiting your manual input) |
| Migrations applied | ❌ Not applied (awaiting your approval) |
| Backend running | ❌ Not started |

**Your next step:** Provide the credentials via your hosting platform's secret store, create the `prithvi_app` role, and approve migration application. Once approved, I can help you verify the connection and schema.