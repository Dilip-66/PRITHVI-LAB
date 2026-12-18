# PRITHVI LAB

PRITHVI LAB is an offline-first, teacher-guided STEM investigation platform for Classes 8–10. The flagship experiment is the Simple Pendulum, built around the **Reality Loop**: Predict → Simulate → Experiment → Measure → Compare → Explain → Improve.

_Last updated: Fri Dec 18 2026_

## Repository Status

- **Backend**: FastAPI + PostgreSQL (Supabase) — 35 tables, all migrations applied
- **Frontend**: Next.js 16 + React 19 + TypeScript — production build passing
- **Authentication**: Supabase Auth (email/password) + scoped group tokens
- **Status**: MVP ready — demo data removed, ready for classroom deployment

## Core Features

- **Simple Pendulum investigation** — predict, simulate, measure, compare, explain, improve
- **Real physical measurements** — students enter actual trial data; simulations and theory are kept strictly separate
- **Teacher dashboard** — create classrooms, sessions, groups; issue join codes; review submissions
- **Student workspace** — join sessions, record trials, save predictions and explanations, submit for review
- **Offline-first** — IndexedDB pending-operations queue with sync-on-reconnect
- **Teacher reviews** — accept, return for correction, or reject submissions with feedback pinned to revision
- **Shared-device mode** — teacher activates groups on a shared classroom device

## Repository Structure

```
frontend/          Next.js 16 + React 19 + TypeScript (App Router)
backend/           FastAPI + psycopg (PostgreSQL)
supabase/          Supabase CLI config + 5 SQL migrations
scripts/           Demo pre-flight and asset download scripts
docs/              Audit and design documents
```

## Key Directories

- `frontend/src/app/workspace/[attemptId]/` — Student investigation workspace (Reality Loop)
- `frontend/src/app/teacher/` — Teacher dashboard, investigations, reviews
- `frontend/src/app/student/` — Student dashboard, experiments, join, auth
- `frontend/src/app/lab/page.tsx` — Public virtual pendulum lab (simulation only, no physical measurements)
- `frontend/src/components/pendulum/PendulumWorkbench.tsx` — Shared virtual workbench (SVG apparatus, physics)
- `backend/app/api/v1/` — All REST API routes
- `backend/app/scientific_engine/pendulum/` — Deterministic scientific engine (theory, simulation, experimental stats)
- `backend/app/models/experiment.py` — Immutable experiment models (theory, simulation, trials separate)
- `backend/app/services/pendulum_experiment.py` — Pendulum experiment workflow service
- `backend/app/services/teacher_review_application.py` — Teacher review queue and decisions
- `backend/app/features/offline/` — IndexedDB offline queue + sync (frontend)

## Demo Data Removed

The following demo data has been removed from production paths:

- `DEMO_TRIALS` canned data and `GET /api/v1/pendulum/demo` endpoint
- Hardcoded trial values in the public pendulum lab (`/lab`)
- Demo teacher login credentials
- Demo student session join codes
- Equipment Network demo login credentials

## Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

Requires `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`, `SUPABASE_KEY` in `backend/.env` (not committed).

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Requires `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY` in `frontend/.env.local` (not committed).

## Documentation

- `docs/PRITHVI_LAB_CODEBASE_AUDIT.md` — Complete codebase audit
- `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` — Infrastructure readiness
- `docs/PHASE_1A_SUPABASE_SETUP.md` — Supabase provisioning
- `docs/PHASE_1B_CONNECTION_PREPARATION.md` — Connection preparation
- `docs/PHASE_1C_LOCAL_ENVIRONMENT_VERIFICATION.md` — Environment verification
- `docs/PHASE_1D_DATABASE_ROLE_READINESS.md` — Database role readiness
- `docs/PHASE_1_DEMO_DATA_AUDIT.md` — Demo data audit
- `docs/PHASE_1_REAL_DATA_INTEGRATION.md` — Real data integration plan
- `docs/PHASE_2A_SUPABASE_MIGRATION_REPORT.md` — Migration report
- `docs/PHASE_2A_CONNECTION_RETRY_REPORT.md` — Connection retry report
- `docs/PHASE_2A_PASSWORD_DIAGNOSTIC.md` — Password diagnostic
- `docs/PHASE_3A_REAL_DATA_IMPLEMENTATION_PLAN.md` — Phase 3A implementation plan
- `docs/PHASE_3B_BATCH_1_DEMO_REMOVAL_REPORT.md` — Batch 1 demo removal report