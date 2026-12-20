# PRITHVI LAB — Phase 0 Infrastructure Readiness Report

**Read-only verification — no files modified, no packages installed, no database created, no secrets generated.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Thu Dec 17 2026

---

## 1. Repository Verification

| Check | Result | Detail |
|-------|--------|--------|
| Git root | ✅ | `/Users/dilipc/Desktop/projects/STEMEDUCATION` |
| Current branch | ✅ | `main` (up to date with `origin/main`) |
| Working tree | ⚠️ | One modified file: `frontend/src/components/RealisticLabViewer.tsx` (2 insertions, 2 deletions — pre-existing, not touched by this audit) |
| Untracked | ⚠️ | `PRITHVI_LAB_CODEBASE_AUDIT.md` (created by prior audit) |
| Frontend directory | ✅ | `frontend/` — Next.js 16.4.6 + React 19.3.0 + TypeScript |
| Backend directory | ✅ | `backend/` — FastAPI (Python), no venv, no packages installed |
| Supabase directory | ✅ | `supabase/` — `config.toml` + 5 migrations |
| PRD document | ✅ | `prd.md` present |
| Prior audit | ✅ | `PRITHVI_LAB_CODEBASE_AUDIT.md` present (untracked) |

**Conclusion:** This is the expected PRITHVI LAB repository. All required directories and key documents are present.

---

## 2. Environment Variable Inventory

### Backend (configured via `backend/.env.example` + `backend/app/core/config.py`)

| Variable | Used by | Required for | Secret? | Currently configured? |
|----------|---------|--------------|---------|-----------------------|
| `DATABASE_URL` | `backend/app/core/database.py`, `backend/app/main.py` | PostgreSQL connection pool; all DB-backed endpoints return 503 if empty | **Yes** | ❌ No |
| `SUPABASE_URL` | `backend/app/api/dependencies.py` (`_resolve_supabase_user_id`) | Verify Supabase bearer tokens via `/auth/v1/user` | **Yes** | ❌ No |
| `SUPABASE_KEY` | `backend/app/api/dependencies.py` (`_resolve_supabase_user_id`) | Supabase service/anon key for token verification | **Yes** | ❌ No |
| `JOIN_CODE_PEPPER` | `backend/app/security/join_codes.py`, `backend/app/security/group_tokens.py`, `backend/app/api/v1/investigation_sessions.py`, `backend/app/api/v1/student_access.py` | HMAC signing of join codes and group access tokens; session start and access-code generation return 503 if empty | **Yes** | ❌ No |
| `DEV_AUTH_TOKEN` + `DEV_AUTH_ACTOR_ID` | `backend/app/api/dependencies.py` (`_resolve_dev_actor`) | Development-only bearer token bypass; disabled in production | **Yes** | ❌ No |
| `DEV_AUTH_STUDENT_TOKEN` + `DEV_AUTH_STUDENT_ACTOR_ID` | `backend/app/api/dependencies.py` (`_resolve_dev_student`) | Development-only student token bypass; disabled in production | **Yes** | ❌ No |
| `DEV_AUTH_HUB_TOKEN` + `DEV_AUTH_HUB_ACTOR_ID` | `backend/app/api/dependencies.py` (`_resolve_dev_hub`) | Development-only hub-operator token bypass; disabled in production | **Yes** | ❌ No |
| `CORS_ORIGINS` | `backend/app/core/config.py` (`cors_origins`) | Browser origins allowed to call the API | No | Defaults to `localhost:3000, localhost:3111, 127.0.0.1:3000, 127.0.0.1:3111` |
| `APP_NAME` | `backend/app/main.py` | API title | No | Default: `"PRITHVI LAB API"` |
| `APP_VERSION` | `backend/app/main.py` | API version | No | Default: `"0.1.0"` |
| `ENVIRONMENT` | `backend/app/core/config.py`, `backend/app/main.py` | Controls whether dev tokens are honoured; production flag | No | Default: `"development"` |
| `HOST` | `backend/app/core/config.py` | Bind host | No | Default: `"127.0.0.1"` |
| `PORT` | `backend/app/core/config.py` | Bind port | No | Default: `8000` |

### Frontend (configured via `process.env.*` in source)

| Variable | Used by | Required for | Secret? | Currently configured? |
|----------|---------|--------------|---------|-----------------------|
| `NEXT_PUBLIC_API_URL` | `frontend/src/lib/api.ts:11`, `frontend/src/app/lab/page.tsx:60` | FastAPI backend base URL | No | ❌ No (defaults to `http://127.0.0.1:8000` / `http://localhost:8000`) |
| `NEXT_PUBLIC_SUPABASE_URL` | `frontend/src/lib/auth.ts:18` | Supabase client URL (conditional — client is `null` if unset) | No | ❌ No |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | `frontend/src/lib/auth.ts:19` | Supabase anon key (conditional — client is `null` if unset) | No | ❌ No |

**Missing variables summary:**
- **Backend:** `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER` are all **required and currently unset**. Without these, the backend cannot operate (all DB-backed endpoints return 503; session/access-code paths return 503; Supabase token verification returns 503).
- **Frontend:** `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` are all unset. Frontend falls back to localhost defaults; Supabase client is `null` (auth falls back to dev-token path).

---

## 3. Database Connection Analysis

### Implementation

The backend uses **`psycopg_pool.ConnectionPool`** (`backend/app/core/database.py`):

- Connection string comes entirely from `DATABASE_URL` (the role, password, host, port, and database name are all embedded in this single string).
- `Database.__init__` raises `ValueError` if `DATABASE_URL` is empty or not a string.
- Pool: `min_size=1`, `max_size=5`, `timeout=10.0`, `open=False` (opened explicitly via `database.open(wait=True)`).
- `Database.connection()` context manager: borrows a connection; **successful exits commit**, exceptions roll back.
- `Database.check_health()` runs `SELECT 1`.

### Application lifecycle (`backend/app/main.py`)

```python
if settings.DATABASE_URL.strip():
    database = Database(settings.DATABASE_URL)
    database.open()
app.state.database = database
```

- If `DATABASE_URL` is empty/whitespace, `app.state.database` is `None`.
- `get_unit_of_work()` (`backend/app/api/dependencies.py`) raises **503 Service Unavailable** if `app.state.database` is `None`.
- Therefore **every database-backed endpoint returns 503** until `DATABASE_URL` is configured.

### Connection role strategy

**The code does not specify a database role anywhere.** The role is determined entirely by the `DATABASE_URL` connection string (e.g., `postgresql://user:pass@host:5432/db`). There is:
- No dedicated application role created in migrations.
- No RLS-bypass role referenced in code.
- No Supabase client used by the backend (it uses raw `psycopg`, not `@supabase/supabase-js` or the Python Supabase client).

### Security implications

- **The backend connects as whatever role `DATABASE_URL` specifies.** If that role is a database owner/superuser, it bypasses RLS entirely. If it is a restricted application role, RLS policies (when written) would apply.
- **Currently unsafe to assess definitively** because no `DATABASE_URL` exists and no role is defined in migrations or code.
- The backend is designed as a **trusted mediator**: all application access goes through FastAPI, which performs its own authorization (actor resolution, group membership checks, teacher-review grants). The database is intended to be accessed only by the backend, never directly by the browser.
- RLS is **enabled on every table** but **no policies exist**. This means direct access via Supabase `anon`/`authenticated` keys is denied by default (safe-fail), but if a `service_role` key were used, RLS would be bypassed completely.

---

## 4. RLS Security Analysis

### Tables with RLS enabled (from all 5 migrations)

**Migration 1** (`202611160001_initial_schema.sql`):
1. `public.actors`
2. `public.classroom_sessions`
3. `public.session_memberships`
4. `public.classroom_groups`
5. `public.group_memberships`
6. `public.experiments`
7. `public.experiment_revisions`
8. `public.teacher_review_grants`
9. `public.teacher_reviews`
10. `public.idempotency_records`

**Migration 3** (`202611180001_classroom_investigation.sql`):
11. `public.classrooms`
12. `public.group_access_credentials`
13. `public.session_workspace_states`
14. `public.group_role_assignments`
15. `public.audit_events`

**Migration 4** (`202611180002_classroom_codes_and_memberships.sql`):
16. `public.classroom_memberships`

**Migration 5** (`202611180003_equipment_network.sql`):
17. `public.hub_clusters`
18. `public.equipment_hubs`
19. `public.schools`
20. `public.school_memberships`
21. `public.school_locations`
22. `public.hub_memberships`
23. `public.equipment_kits`
24. `public.equipment_components`
25. `public.kit_availability_blocks`
26. `public.equipment_bookings`
27. `public.equipment_booking_events`
28. `public.kit_preparation_records`
29. `public.equipment_dispatches`
30. `public.equipment_returns`
31. `public.kit_inspections`
32. `public.kit_maintenance_records`
33. `public.equipment_exceptions`
34. `public.kit_inventory_events`
35. `public.equipment_notifications`

### RLS policies created

| Migration | Policies created |
|-----------|-----------------|
| 1 | **None** |
| 2 | **None** |
| 3 | **None** |
| 4 | **None** |
| 5 | **None** |

**Total RLS policies: 0.** Every table has `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` with zero policies.

### Backend access and RLS

- The backend connects via raw `psycopg` using `DATABASE_URL`. It does **not** use the Supabase client.
- If `DATABASE_URL` connects as a table owner/superuser, **RLS is bypassed** (owners bypass RLS unless `FORCE ROW LEVEL SECURITY` is set, which it is not).
- If `DATABASE_URL` connects as a non-owner role, **RLS would block all access** (no policies = no rows visible). This would cause 500 errors on every DB operation.

### Frontend direct table access

- The frontend does **not** directly access any Supabase application tables. All data access goes through the FastAPI backend (`NEXT_PUBLIC_API_URL`).
- The frontend only conditionally initializes a Supabase client (`@supabase/supabase-js`) for Auth (sign-in/sign-up), using `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`. When these are unset, `getSupabase()` returns `null`.

### Recommended secure strategy (compatible with existing architecture)

**Option A — Backend as trusted mediator (recommended, matches current design):**
1. Create a dedicated, non-owner application role (e.g., `prithvi_app`) with limited privileges.
2. `DATABASE_URL` connects as `prithvi_app`.
3. **Either** grant `prithvi_app` `BYPASSRLS` and rely entirely on FastAPI authorization (simplest, matches "trusted backend" comment in migrations), **or** write RLS policies that `prithvi_app` must satisfy.
4. Never expose `service_role` to the browser.
5. The migration comments already state: *"Access is intended through the trusted backend. Do not expose the Supabase service-role key to the browser or mobile client."*

**Option B — Direct Supabase access (not currently used, would require major frontend changes):**
1. Write comprehensive RLS policies for all 35 tables.
2. Frontend calls Supabase directly with `anon` key.
3. Not recommended for Phase 1 — would require rewriting the data layer.

**Decision needed before provisioning:** Choose Option A (trusted backend, simplest path) and decide whether `prithvi_app` gets `BYPASSRLS` or explicit RLS policies. Given the existing authorization architecture (all authz in FastAPI services), Option A with `BYPASSRLS` on the app role is the lowest-risk path.

---

## 5. Migration Readiness

### Migration 1 — `202611160001_initial_schema.sql`

| Aspect | Detail |
|--------|--------|
| Purpose | Initial relational schema: actors, classroom sessions, session/group memberships, groups, experiments, experiment revisions, teacher review grants/reviews, idempotency records |
| Tables/constraints | 10 tables; composite FK `experiments(group_id, session_id) → classroom_groups(group_id, session_id)`; unique constraints; triggers for trial uniqueness, ownership immutability, append-only records, actor identity immutability, review-grant scope immutability |
| Dependencies | `gen_random_uuid()` (requires `pgcrypto`) |
| pgcrypto assumption | **Yes** — uses `gen_random_uuid()` but does **not** `CREATE EXTENSION IF NOT EXISTS pgcrypto` |
| Safe on fresh DB | ✅ Yes, **if** `pgcrypto` is already enabled (Supabase enables by default) |
| Potential failure | `gen_random_uuid()` fails if `pgcrypto` not installed (self-hosted Postgres without pgcrypto) |

### Migration 2 — `202611170001_group_management.sql`

| Aspect | Detail |
|--------|--------|
| Purpose | Backfill `session_id` on `group_memberships`; add FK to `classroom_groups(group_id, session_id)`; unique indexes for one active membership per session/actor, one active leader per group, unique active group names |
| Dependencies | Migration 1 must be applied first |
| pgcrypto assumption | No |
| Safe on fresh DB | ✅ Yes |
| Potential failure | Guardrails `RAISE EXCEPTION` if existing data has duplicate active memberships/leaders/group names — relevant only on non-empty databases |

### Migration 3 — `202611180001_classroom_investigation.sql`

| Aspect | Detail |
|--------|--------|
| Purpose | Persistent classrooms; extend `classroom_sessions` with investigation metadata (title, experiment_key, access_mode, started_at, access_epoch); add `runner_actor_id` to groups; group access credentials; shared-device workspace states; group role assignments; audit events; teacher review decision columns |
| Dependencies | Migrations 1–2 |
| pgcrypto assumption | **Yes** — uses `gen_random_uuid()` |
| Safe on fresh DB | ✅ Yes, if pgcrypto available |
| Potential failure | None on fresh DB |

### Migration 4 — `202611180002_classroom_codes_and_memberships.sql`

| Aspect | Detail |
|--------|--------|
| Purpose | Classroom `join_code_hash` + rotation timestamp; `classroom_memberships` table (one active per classroom/actor) |
| Dependencies | Migration 3 |
| pgcrypto assumption | **Yes** — uses `gen_random_uuid()` |
| Safe on fresh DB | ✅ Yes |
| Potential failure | None on fresh DB |

### Migration 5 — `202611180003_equipment_network.sql`

| Aspect | Detail |
|--------|--------|
| Purpose | Full equipment network: hub clusters, equipment hubs, schools, memberships, locations, kits, components, availability blocks, bookings (with GiST exclusion constraint for no-overlap), booking events, preparation/dispatch/return, inspections, maintenance, exceptions, inventory events, notifications |
| Dependencies | Migrations 1–4 |
| pgcrypto assumption | **Yes** — uses `gen_random_uuid()` |
| Additional extension | `CREATE EXTENSION IF NOT EXISTS btree_gist` (required for the booking exclusion constraint) |
| Safe on fresh DB | ✅ Yes, if pgcrypto + btree_gist available |
| Potential failure | `btree_gist` extension may require superuser to create on some Postgres installations |

### Overall migration readiness

| Question | Answer |
|----------|--------|
| Migrations appear ready for fresh deploy? | ✅ Yes, assuming `pgcrypto` is available |
| `pgcrypto` explicitly created? | ❌ No — `gen_random_uuid()` is used in migrations 1, 3, 4, 5 without `CREATE EXTENSION pgcrypto` |
| `btree_gist` explicitly created? | ✅ Yes — migration 5 does `CREATE EXTENSION IF NOT EXISTS btree_gist` |
| Migrations executed in this environment? | ❌ No (no database, no `.env`) |
| RLS policies included? | ❌ No — RLS enabled with zero policies |

**Critical pre-provisioning decision:** Confirm that the target PostgreSQL instance has `pgcrypto` enabled (Supabase does by default). If self-hosting, run `CREATE EXTENSION IF NOT EXISTS pgcrypto` before migration 1.

---

## 6. Deployment Architecture Recommendation

### Recommended architecture (simple, maintainable, scalable)

```
┌─────────────────────────────────────────────────────────────┐
│                      End Users (HTTPS)                      │
│         Students / Teachers via browser                     │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼─────────────────────────────┐
│              Next.js Frontend (Vercel / similar)          │
│  • NEXT_PUBLIC_API_URL → https://api.prithvilab.example   │
│  • NEXT_PUBLIC_SUPABASE_URL / ANON_KEY → Supabase Auth    │
│  • Static export or serverless functions                  │
└─────────────────────────────────────────────────────────────┘
                              │ HTTPS / CORS
┌─────────────────────────────▼─────────────────────────────┐
│              FastAPI Backend (Railway / Render / fly.io   │
│              / Docker container)                          │
│  • DATABASE_URL → Supabase PostgreSQL                     │
│  • JOIN_CODE_PEPPER, SUPABASE_URL, SUPABASE_KEY           │
│  • CORS_ORIGINS = https://frontend.prithvilab.example     │
│  • ENVIRONMENT=production (disables dev tokens)           │
└─────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────▼─────────────────────────────┐
│              Supabase (PostgreSQL + Auth)                 │
│  • PostgreSQL 17 with pgcrypto + btree_gist               │
│  • Auth: email/password, redirect URLs configured         │
│  • Managed backups (Point-in-Time Recovery)               │
└─────────────────────────────────────────────────────────────┘
```

### Component recommendations

| Component | Recommendation | Rationale |
|-----------|---------------|-----------|
| Frontend hosting | Vercel (Next.js native) or Netlify | Zero-config Next.js deployment, automatic HTTPS, preview deployments |
| Backend hosting | Railway, Render, or fly.io (Docker container) | Simple `docker run` or git-backed deploy; supports env vars and health checks |
| Database | Supabase PostgreSQL (managed) | Already matches migration design; pgcrypto enabled by default; managed backups |
| Auth | Supabase Auth | Already integrated in frontend (`auth.ts`) and backend (`dependencies.py`); email/password + OAuth |
| CORS | Restrict to production frontend domain | Replace localhost defaults; `CORS_ORIGINS=https://frontend.prithvilab.example` |
| HTTPS | Terminated at frontend host + backend host | Required for cookies/auth tokens; Supabase provides HTTPS by default |
| Logging | Structured JSON logs to stdout (captured by host) | Backend `print`/logging; frontend error boundary + error reporting (e.g., Sentry) |
| Monitoring | Health endpoints `/health`, `/health/ready` + uptime checks | Already implemented in `backend/app/main.py` |
| Backups | Supabase managed backups + periodic `pg_dump` | Point-in-time recovery on Supabase Pro+; manual dumps for self-hosted |
| Secrets | Platform secret store (Vercel Env, Railway Vars) | Never commit `.env`; `backend/.env.example` is the template |

### Production environment variables required

| Variable | Source | Notes |
|----------|--------|-------|
| `DATABASE_URL` | Platform secret | Supabase connection string (includes role/password) |
| `SUPABASE_URL` | Platform secret | Supabase project URL |
| `SUPABASE_KEY` | Platform secret | Supabase service_role key (backend only — never to browser) |
| `JOIN_CODE_PEPPER` | Platform secret | Generate a long random string |
| `NEXT_PUBLIC_API_URL` | Frontend env | `https://api.prithvilab.example` |
| `NEXT_PUBLIC_SUPABASE_URL` | Frontend env | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Frontend env | Supabase anon key (safe for browser) |
| `CORS_ORIGINS` | Backend env | Production frontend domain only |
| `ENVIRONMENT` | Backend env | `"production"` |
| `DEV_AUTH_*` | Not set | Must be empty/unset in production |

---

## 7. Critical Risks

| # | Risk | Severity | Mitigation |
|---|------|----------|------------|
| 1 | No `.env` — backend returns 503 on all DB/auth paths | Critical | Create `.env` with required variables (never commit) |
| 2 | No `DATABASE_URL` — cannot connect to PostgreSQL | Critical | Provision PostgreSQL, configure connection string |
| 3 | RLS enabled with zero policies — direct Supabase access denied; backend role unclear | High | Decide: app role with `BYPASSRLS` (trusted backend) or write RLS policies |
| 4 | `pgcrypto` not explicitly created in migrations — `gen_random_uuid()` may fail | High | Verify `pgcrypto` on target DB; create extension before migration 1 if self-hosted |
| 5 | No service worker / PWA — offline-first requirement unmet | High | Add Workbox/Next.js PWA in Phase 4 |
| 6 | In-memory rate limiter only — not distributed, resets on restart | Medium | Add network-level rate limiting (WAF/cloud) |
| 7 | CORS defaults to localhost only | Medium | Set `CORS_ORIGINS` to production domain |
| 8 | Frontend lint errors (45 errors / 22 warnings) | Medium | Fix `setState-in-effect` errors before production |
| 9 | Dev tokens disabled in production by code — but must ensure env vars are unset | Low | Verify `DEV_AUTH_*` are empty in production |
| 10 | No database role defined — security depends entirely on `DATABASE_URL` role choice | High | Create dedicated app role; document the choice |

---

## 8. Phase 1 Execution Checklist

### Pre-provisioning decisions (make before creating any database)

- [ ] **Decide database role strategy:** App role with `BYPASSRLS` (recommended) or restricted role + RLS policies.
- [ ] **Decide database provider:** Supabase managed PostgreSQL (recommended — matches migration design, pgcrypto on by default) vs self-hosted.
- [ ] **Decide frontend hosting:** Vercel vs alternative.
- [ ] **Decide backend hosting:** Railway/Render/fly.io vs alternative.
- [ ] **Confirm `pgcrypto` availability** on the chosen PostgreSQL instance.

### Provisioning

- [ ] Provision PostgreSQL database.
- [ ] Provision Supabase project (for Auth; optionally the same project hosts PostgreSQL).
- [ ] Create `.env` at `backend/.env` with `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY`, `JOIN_CODE_PEPPER`, `CORS_ORIGINS`, `ENVIRONMENT=production` (do **not** commit).
- [ ] Create frontend environment variables: `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
- [ ] Run migrations 1–5 against the database (in order).
- [ ] Verify `pgcrypto` and `btree_gist` extensions are available.

### Verification

- [ ] Backend starts: `uvicorn app.main:app` (or production equivalent).
- [ ] `GET /health` returns healthy.
- [ ] `GET /health/ready` returns `"ready"` (database connected).
- [ ] `GET /api/v1/pendulum/demo` returns 200 (stateless, no DB required).
- [ ] Teacher can create a classroom session (requires `DATABASE_URL` + `JOIN_CODE_PEPPER`).
- [ ] Student can join with a session code (requires `JOIN_CODE_PEPPER`).
- [ ] Group access codes can be generated and verified.
- [ ] Pendulum experiment CRUD persists to database.

---

## 9. Acceptance Criteria

| Criterion | How to verify |
|-----------|---------------|
| Repository is the expected PRITHVI LAB codebase | Git root at `/Users/dilipc/Desktop/projects/STEMEDUCATION`, branch `main` |
| Backend starts without `DATABASE_URL` errors | `app.state.database` is not `None`; `/health/ready` returns `"ready"` |
| All DB-backed endpoints return 2xx/4xx (not 503) | `DATABASE_URL` configured; pool opens successfully |
| Session start and access codes work | `JOIN_CODE_PEPPER` configured; no 503 on `.../start` or `.../access-codes` |
| Supabase token verification works | `SUPABASE_URL`/`SUPABASE_KEY` configured; `/auth/me` returns actor profile |
| CORS allows production frontend origin | `CORS_ORIGINS` set to production domain |
| Dev token bypass disabled in production | `ENVIRONMENT=production`; `DEV_AUTH_TOKEN` empty |
| No secrets committed to git | `.env` not tracked; `.env.example` only |
| Migrations apply cleanly to fresh database | All 5 migrations run in order without errors |
| Frontend builds for production | `next build` succeeds (already verified) |

---

**End of Phase 0 readiness report.** The repository is the correct PRITHVI LAB codebase. The database connection strategy is sound in design but **not safe to operate** until `DATABASE_URL` and `JOIN_CODE_PEPPER` are configured and the database role/RLS question is resolved. Migrations appear ready for a fresh database assuming `pgcrypto` is available. The exact next implementation step is: **make the pre-provisioning decisions (database role strategy, provider, hosting), then provision PostgreSQL and create the `.env` file** — this is the gateway to Phase 1.