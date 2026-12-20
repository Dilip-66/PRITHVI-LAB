# PRITHVI LAB — Phase 1 Demo Data Audit

**Read-only inspection — no source files modified.**
**Repository:** `/Users/dilipc/Desktop/projects/STEMEDUCATION` (branch `main`)
**Date:** Thu Dec 17 2026

## Classification Categories Used

| Class | Meaning |
|-------|---------|
| **Demo data used in production UI** | Hardcoded/mock data displayed to end users as if it were real |
| **Test fixtures** | Mock objects and stub data used exclusively in test files |
| **Development seed data** | Data intended only for developer/local environment bootstrapping |
| **Static educational reference content** | Scientific constants, formulas, reference tables (legitimate, keep) |
| **Legitimate scientific constants** | Physical constants (g = 9.81, planet gravities) — not demo data |
| **Genuine application functionality** | Real code paths that connect to backend/database (not demo) |

---

## 1. Demo Data Used in Production UI

### 1.1 Backend — Pendulum `/demo` endpoint with hardcoded trial data

| Field | Detail |
|-------|--------|
| **File path** | `backend/app/api/v1/pendulum.py` |
| **Function/component** | `DEMO_TRIALS` constant (line 58), `pendulum_demo()` route (lines 112-122), `_build_payload()` helper (lines 61-109) |
| **Type of demo dependency** | Demo data used in production API |
| **Current behavior** | `DEMO_TRIALS = [20.10, 20.20, 19.90]` is a hardcoded list of trial times. `GET /api/v1/pendulum/demo` returns a canned demo experiment using these values, with model-generated simulation and computed comparison. Documented as "canned demo experiment used for presentations." |
| **Required replacement** | Remove the `/demo` endpoint from production API or gate it behind a feature flag / admin-only access. Replace with a real experiment retrieval endpoint. The `_build_payload()` helper itself is legitimate (it computes theory/simulation/experiment from real inputs) — only the hardcoded `DEMO_TRIALS` and the `/demo` route are demo data. |
| **Dependencies** | `calculate_period`, `calculate_frequency`, `simulate_period`, `calculate_experimental_results`, `compare_pendulum_periods` (all legitimate scientific engine functions) |
| **Verification method** | Call `GET /api/v1/pendulum/demo` — returns fixed `DEMO_TRIALS` data regardless of any database state. Confirm no database read occurs. |

### 1.2 Frontend — Public pendulum lab hardcoded initial trials

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/app/lab/page.tsx` |
| **Function/component** | `LabPage` component (lines 160-167, 190-249) |
| **Type of demo dependency** | Demo data used in production UI |
| **Current behavior** | Initial state sets `trials = ["20.10", "20.20", "19.90"]` (line 164) and `result` pre-computed via `computeLocally(1, 9.81, 15, [20.1, 20.2, 19.9], 10)` (line 165). On mount, a `useEffect` probes `GET /api/v1/pendulum/demo` and, on success, replaces local state with the canned demo payload (lines 235-269). If the API is unreachable, falls back to purely local `computeLocally()` with hardcoded values. A "Use simulated stopwatch" button (lines 438-444) generates synthetic stopwatch readings: `[1.0012, 0.9997, 1.0004].map((factor) => (base * factor).toFixed(2))`. |
| **Required replacement** | Remove hardcoded initial trials. Remove the `/demo` probe on mount. Remove the "Use simulated stopwatch" synthetic data generator, or clearly gate it as simulation-only. Connect the lab page to the real `/api/v1/pendulum/simulate` endpoint (already implemented) with user-supplied trial values only. |
| **Dependencies** | `NEXT_PUBLIC_API_URL`, `/api/v1/pendulum/simulate`, `/api/v1/pendulum/demo` |
| **Verification method** | Load `/lab` — observe hardcoded `20.10/20.20/19.90` in trial inputs and the demo probe call in DevTools Network tab. |

### 1.3 Frontend — Teacher login demo credentials

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/components/auth/TeacherLoginForm.tsx` |
| **Function/component** | `TeacherLoginForm` (lines 213-222) |
| **Type of demo dependency** | Demo credentials displayed in production UI |
| **Current behavior** | A "Demo school · staff sign-in" section displays hardcoded credentials: `gnaneshmv99+school.demo@gmail.com` / `PrithviDemo!2026`. Comment states "Demo school staff account — demo only, no real school data." |
| **Required replacement** | Remove from production login form. If needed for demos, gate behind a development-only flag or move to a separate demo entry page not shipped to production. |
| **Dependencies** | None (purely presentational) |
| **Verification method** | Load `/login` — observe demo credentials displayed below the sign-in form. |

### 1.4 Frontend — Equipment Network demo login credentials

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/components/landing/EquipmentNetwork.tsx` |
| **Function/component** | `EquipmentNetwork` component (lines 31-34, 41) |
| **Type of demo dependency** | Demo credentials and "DEMO DATA" stamp in production landing page |
| **Current behavior** | Displays "DEMO STAFF LOGIN" with hardcoded credentials `gnaneshmv99+school.demo@gmail.com · PrithviDemo!2026`. Passport card displays "DEMO DATA" stamp. |
| **Required replacement** | Remove from production landing page. If needed for demos, gate behind a development-only flag. |
| **Dependencies** | None (purely presentational) |
| **Verification method** | Load `/labzones` or the equipment network section — observe demo credentials and "DEMO DATA" stamp. |

### 1.5 Frontend — Student login demo session join codes

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/app/student/login/page.tsx` |
| **Function/component** | `StudentLoginPage` (lines 87-95) |
| **Type of demo dependency** | Demo session credentials displayed in production UI |
| **Current behavior** | A "Demo · student join" section displays hardcoded session code `ECJ2FZ` and Group 1 credential `3VF3TK`, with instruction "No account needed — join the Simple Pendulum — Unit 4 demo session." |
| **Required replacement** | Remove from production student login page. If needed for demos, gate behind a development-only flag. |
| **Dependencies** | None (purely presentational) |
| **Verification method** | Load `/student/login` — observe demo session code and group credential displayed. |

---

## 2. Local-Only Storage (Not Demo Data, but Not Real Persistence)

These are not hardcoded demo values, but they represent data that exists only in browser storage and never reaches the backend. They must be integrated with real API persistence.

### 2.1 Public pendulum lab localStorage notebook

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/components/pendulum/PendulumLab.tsx` |
| **Function/component** | `PendulumLab` (lines 28, 116-128) |
| **Type of demo dependency** | Local-only storage masquerading as persistence |
| **Current behavior** | `STORAGE_KEY = "prithvix-pendulum-notebook-v1"` — observations are saved to `window.localStorage` only. CSV export and g-estimate check are computed client-side. Comment explicitly states: "No fabricated network activity is implied anywhere in the UI." Data disappears if localStorage is cleared or if the user switches devices. |
| **Required replacement** | Connect observation recording to the real `/api/v1/experiments/{experimentId}/trials` endpoint. Keep localStorage as an offline cache (IndexedDB pattern already exists in `/workspace/[attemptId]`), but sync to backend on reconnect. |
| **Dependencies** | `/api/v1/experiments/{id}/trials`, offline sync infrastructure (`@/features/offline/`) |
| **Verification method** | Record an observation in `/lab`, refresh the page, confirm data persists via localStorage but is NOT sent to any API endpoint (DevTools Network tab shows no POST to `/trials`). |

### 2.2 Workspace step tracking in localStorage

| Field | Detail |
|-------|--------|
| **File path** | `frontend/src/app/workspace/[attemptId]/page.tsx` |
| **Function/component** | `Workspace` (lines 309, 316) |
| **Type of demo dependency** | Local-only state (UX enhancement, not demo data) |
| **Current behavior** | `prithvix-workspace-step-${attemptId}` saved to `window.localStorage` to remember which investigation step the user is on. Survives refresh but only on the same device/browser. |
| **Required replacement** | Keep as local UX enhancement (acceptable), but ensure all underlying experiment data (predictions, trials, explanation) is persisted to the backend via the existing API. |
| **Dependencies** | `/api/v1/experiments/{id}/prediction`, `/trials`, `/explanation` |
| **Verification method** | Change steps in `/workspace/[attemptId]`, refresh, confirm step is remembered locally but experiment data comes from backend API. |

---

## 3. Test Fixtures (Mock Objects — Legitimate, Keep Separate)

These are mock objects used exclusively in test files. They are legitimate test infrastructure and must NOT be removed, but must be kept isolated from production runtime.

| File | Mock Type | Details |
|------|-----------|---------|
| `backend/tests/api/test_classroom_sessions.py` | `MagicMock` for `UnitOfWork` | Mocks `idempotency`, `sessions` repositories; uses `"Bearer fake-token"` authorization header |
| `backend/tests/api/test_classroom_groups.py` | `MagicMock` for `UnitOfWork` | Mocks `idempotency`, `sessions`, `groups` repositories; uses `"Bearer fake-token"` |
| `backend/tests/unit/test_postgres_experiment_revision.py` | `MagicMock` | Mocks database connection |
| `backend/tests/unit/test_health.py` | `Mock` | Mocks health check dependencies |
| `backend/tests/unit/test_classroom_session_application.py` | `MagicMock` for `UnitOfWork` | Mocks `idempotency`, `sessions` repositories; tests session creation, join code verification, idempotency conflicts |
| `backend/tests/api/test_pendulum_api.py` | `TestClient` (real FastAPI client) | Tests `/demo`, `/simulate`, `/theory` — stateless endpoints, no database required. Uses `DEMO_TRIALS` indirectly via `/demo`. |

**Classification:** Test fixtures — legitimate. Keep isolated from production. No production code path uses these mocks.

---

## 4. Static Educational Reference Content (Legitimate — Keep)

These are scientific reference values, not demo data. They are part of the legitimate educational content.

| File | Content | Classification |
|------|---------|----------------|
| `frontend/src/components/pendulum/PendulumWorkbench.tsx:24-28` | `PLANETS = [{earth: 9.81, moon: 1.625, mars: 3.721}]` | Legitimate scientific reference — planet gravity values for multi-sample comparison |
| `frontend/src/components/pendulum/PendulumWorkbench.tsx:22` | `const G = 9.81` | Legitimate scientific constant — standard gravity |
| `backend/app/scientific_engine/pendulum/calculations.py:5` | `DEFAULT_GRAVITY = 9.81` | Legitimate scientific constant |
| `backend/app/scientific_engine/pendulum/simulation.py:8` | `DEFAULT_STEP_SECONDS = 0.001` | Legitimate simulation parameter |
| `frontend/src/app/lab/page.tsx:53-57` | `GRAVITY_PRESETS = [{Earth: 9.81, Mars: 3.71, Moon: 1.62}]` | Legitimate scientific reference — gravity presets for experiment setup |

**Classification:** Static educational reference content — legitimate. Keep.

---

## 5. Legitimate `is_demo` Flag on Equipment Kits (Legitimate Data Field)

The `is_demo` boolean on equipment kits is a legitimate data field indicating whether a physical kit is a demonstration unit. It is not demo application data.

| File | Usage |
|------|-------|
| `frontend/src/lib/equipment/equipment-types.ts:38` | `is_demo: boolean` in `CatalogueKit` interface |
| `frontend/src/lib/equipment/equipment-api.ts:180` | `is_demo: boolean` in hub inventory response |
| `frontend/src/app/hub/inventory/page.tsx:60` | Displays "· DEMO" badge for demo kits |
| `frontend/src/app/school/equipment/catalogue/page.tsx:116` | Displays "· DEMO" badge for demo kits |
| `frontend/src/app/hub/inventory/[kitId]/page.tsx:61` | Displays "· DEMO DATA" in kit passport header |
| `frontend/src/app/school/equipment/kits/[kitId]/page.tsx:60` | Displays "· DEMO DATA" suffix on kit code |
| `backend/app/models/equipment.py:211` | `is_demo: bool` in `EquipmentKit` model |
| `backend/app/services/equipment_application.py:123,166,795` | Serializes `is_demo` flag in API responses |

**Classification:** Legitimate data field. The `is_demo` flag is real metadata about physical equipment, not fake application data. Keep.

---

## 6. Marketing Claims About Demo Status (Review Required)

These are not demo data, but they make claims about the platform's demo status that must remain accurate after demo data removal.

| File | Claim | Line |
|------|-------|------|
| `frontend/src/components/landing/InsidePrithvix.tsx` | "The flagship experiment is complete — not a mock-up" | 55 |
| `frontend/src/components/landing/InsidePrithvix.tsx` | "Not a demo — a working classroom platform underneath the lab" | 110 |
| `frontend/src/app/teacher/dashboard/page.tsx` | "Everything below is live from your backend — no demo numbers." | 55 |

**Classification:** Marketing/UI claims. Must be verified true after demo data removal. The teacher dashboard claim is accurate only when the backend is configured and running.

---

## 7. Summary Table

| # | File | Function/Component | Type | Current Behavior | Required Replacement |
|---|------|-------------------|------|-----------------|---------------------|
| 1 | `backend/app/api/v1/pendulum.py:58` | `DEMO_TRIALS` | Demo data (production API) | Hardcoded `[20.10, 20.20, 19.90]` | Remove `/demo` endpoint or gate behind dev flag |
| 2 | `backend/app/api/v1/pendulum.py:112-122` | `pendulum_demo()` | Demo data (production API) | Returns canned demo experiment | Remove or restrict to admin/dev |
| 3 | `frontend/src/app/lab/page.tsx:164-167` | `LabPage` initial state | Demo data (production UI) | Hardcoded `["20.10", "20.20", "19.90"]` trials | Remove hardcoded trials; connect to real API |
| 4 | `frontend/src/app/lab/page.tsx:235-269` | `LabPage` mount effect | Demo data (production UI) | Probes `/api/v1/pendulum/demo` on mount | Remove demo probe; use real experiment data |
| 5 | `frontend/src/app/lab/page.tsx:438-444` | "Use simulated stopwatch" | Demo/simulated data | Generates synthetic stopwatch readings | Remove or gate as simulation-only |
| 6 | `frontend/src/components/auth/TeacherLoginForm.tsx:213-222` | Demo school staff account | Demo credentials | Displays hardcoded email/password | Remove from production login form |
| 7 | `frontend/src/components/landing/EquipmentNetwork.tsx:31-34,41` | DEMO STAFF LOGIN | Demo credentials/data | Displays hardcoded demo credentials + "DEMO DATA" stamp | Remove from production landing page |
| 8 | `frontend/src/app/student/login/page.tsx:87-95` | Demo · student join | Demo session data | Displays hardcoded session code `ECJ2FZ` + group credential `3VF3TK` | Remove from production student login |
| 9 | `frontend/src/components/pendulum/PendulumLab.tsx:28,116-128` | localStorage notebook | Local-only storage | Observations saved to localStorage only, never to backend | Connect to `/api/v1/experiments/{id}/trials` |
| 10 | `backend/tests/*` | MagicMock unit tests | Test fixtures | Mocked UnitOfWork repositories | Keep isolated from production (no change needed) |
| 11 | `frontend/src/lib/equipment/*is_demo*` | Equipment `is_demo` flag | Legitimate data field | Flags demo physical kits | Keep (legitimate metadata) |
| 12 | `frontend/src/components/pendulum/PendulumWorkbench.tsx:22-28` | `G = 9.81`, `PLANETS` | Scientific constants | Standard gravity and planet gravities | Keep (legitimate reference content) |

---

## 8. Verification Methods for Each Finding

For each demo dependency identified above, the following verification approach should be used after replacement:

1. **`DEMO_TRIALS` / `/demo` endpoint:** Confirm the endpoint returns 404 or 403 in production, or returns real experiment data from the database instead of hardcoded values.
2. **`LabPage` initial trials:** Confirm `/lab` loads with empty trial inputs and no demo probe call in DevTools Network tab.
3. **"Use simulated stopwatch":** Confirm the button is removed or clearly labeled as simulation-only, generating no synthetic measurement data presented as real.
4. **Teacher login demo credentials:** Confirm `/login` no longer displays hardcoded email/password.
5. **Equipment Network demo login:** Confirm landing page no longer displays demo credentials or "DEMO DATA" stamp on passport cards.
6. **Student login demo session codes:** Confirm `/student/login` no longer displays hardcoded session code `ECJ2FZ` or group credential `3VF3TK`.
7. **PendulumLab localStorage:** Confirm observations are POSTed to `/api/v1/experiments/{id}/trials` and not just stored in localStorage.
8. **Test fixtures:** Confirm test files remain in `backend/tests/` and are not imported by any production code path.

---

## 9. Items NOT Classified as Demo Data (Do Not Remove)

| Item | File | Reason |
|------|------|--------|
| `G = 9.81` gravity constant | `PendulumWorkbench.tsx:22`, `calculations.py:5` | Legitimate scientific constant |
| Planet gravity values (`PLANETS`) | `PendulumWorkbench.tsx:24-28` | Legitimate scientific reference data |
| Gravity presets (Earth/Mars/Moon) | `lab/page.tsx:53-57` | Legitimate experiment setup reference |
| `is_demo` flag on equipment kits | Multiple equipment files | Legitimate metadata about physical demo kits |
| `MagicMock` in test files | `backend/tests/` | Legitimate test infrastructure, isolated from production |
| Scientific calculation functions | `scientific_engine/pendulum/` | Genuine application functionality |
| IndexedDB offline queue | `features/offline/` | Genuine offline-first infrastructure |

---

**End of demo data audit.** This report identifies every demo dependency in the production UI and API paths. The next step is to create `docs/PHASE_1_REAL_DATA_INTEGRATION.md` documenting the plan to replace each demo dependency with real backend API integration.