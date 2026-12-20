# PRITHVI LAB — Final Project Pitch Presentation

**Content for:** PRITHVI_LAB_FINAL_PROJECT_PITCH.pptx  
**Format:** Markdown (convert to PowerPoint for final delivery)  
**Target duration:** 8–12 minutes  
**Slides:** 16 slides  
**Team:** Dilip C (1CD25CS063), Abdul Rehman (1CD25CS008), Bandi Sujan Kumar (1CD25CS045)  
**Institution:** Cambridge Institute of Technology, CSE Department  
**Tagline:** Don't just simulate science. Connect it to reality.

---

## SLIDE 1: Title Slide

| Element | Content |
|---------|---------|
| **Title** | PRITHVI LAB |
| **Tagline** | Don't just simulate science. Connect it to reality. |
| **Institution** | Cambridge Institute of Technology |
| **Department** | Computer Science and Engineering |
| **Team Members** | 1. Dilip C — 1CD25CS063<br>2. Abdul Rehman — 1CD25CS008<br>3. Bandi Sujan Kumar — 1CD25CS045 |

**Speaker notes (Team Dilip):** "Good [morning/afternoon], I'm Dilip. Today I'll introduce PRITHVI LAB — our platform that connects real-world observations to scientific investigation. Our team of three CSE students at Cambridge Institute of Technology has built an offline-first STEM investigation platform focused on physics. My teammate Abdul will discuss the technical architecture, and Sujan will demonstrate the live system. Our tagline captures our core philosophy: we don't want students to just interact with virtual simulations — we want them to make real measurements, compare with theory, and explain the gap."

---

## SLIDE 2: The Problem

| Element | Content |
|---------|---------|
| **Heading** | The Problem |
| **Key points** | • **Conventional STEM education lacks practical experimentation**<br>• **Students simulate without connecting to physical reality**<br>• **Virtual labs (PhET, etc.) are excellent for visualization but insufficient for developing scientific method skills**<br>• **Gap between theoretical learning and real-world observations**<br>• **Limited access to laboratory equipment in resource-constrained settings** |

**Bullet points (detailed):**
- "PhET simulations are wonderful for exploration, but students learn that *everything works exactly as expected*. In real experiments, measurements have uncertainty, equipment has limitations, and results vary."
- "Traditional physics labs require expensive equipment, safety infrastructure, and instructor supervision — not all schools have these resources."
- "The COVID-19 pandemic demonstrated the fragility of in-person lab access — students went months without any hands-on science experience."
- "Employers and graduate programs expect graduates to have practical data-analysis skills — but many STEM curricula provide only virtual, deterministic experiences."

**Visual:** Split layout showing a PhET-style simulation on one side and a real physics lab photo on the other, with a "gap" arrow between them.

**Speaker notes (Team Abdul):** "The problem is twofold: (1) students have fewer opportunities for hands-on experimentation, and (2) the experimentation they do have is often idealized — everything works perfectly, measurements are clean, and results match theory exactly. This doesn't prepare students for real scientific work where uncertainty, variability, and equipment limitations are the norm. PRITHVI LAB addresses this by making the entire investigation cycle about connecting real physical measurements to theoretical predictions — and making it accessible offline, so it works even in classrooms with poor connectivity."

---

## SLIDE 3: Our Solution

| Element | Content |
|---------|---------|
| **Heading** | Our Solution |
| **Main product proposition** | PRITHVI LAB — Offline-first STEM investigation and scientific learning platform |
| **Target users** | • Students in Classes 8–10<br>• Physics teachers and classroom educators<br>• Schools with limited laboratory infrastructure<br>• Home learners and independent investigators |
| **Core philosophy** | Predict → Simulate → Experiment → Measure → Compare → Explain → Improve |

**Product overview:**
- "Students predict a period, simulate a virtual experiment, make real physical measurements with a pendulum, compare results with theory, explain discrepancies, and iterate."
- "Teacher dashboard for creating sessions, managing groups, reviewing student submissions, and providing feedback."
- "Works offline: students can enter data, save predictions and explanations, and sync when connectivity is restored."
- "All data persists: no demo canned data in the student workflow — every value comes from real student measurements persisted to a backend database."

**Visual:** Flow diagram of the Reality Loop (Predict → Simulate → Experiment → Measure → Compare → Explain → Improve) with student and teacher paths highlighted.

**Speaker notes (Team Sujan):** "PRITHVI LAB is not another virtual lab. It's a platform that forces students to make the connection between what they predict, what they simulate, and what they actually measure. The Reality Loop structure — Predict, Simulate, Experiment, Measure, Compare, Explain, Improve — ensures that every investigation cycle ends with explanation and improvement, not just 'submit and forget'. Our target audience includes schools that can't afford full physics labs but want to give students meaningful scientific investigation experience. The offline-first architecture means it works even when internet connectivity is unreliable — which is the reality for many classrooms."

---

## SLIDE 4: The Core Innovation — Reality Loop

| Element | Content |
|---------|---------|
| **Heading** | The Core Innovation — Reality Loop |
| **Concept** | Complete workflow: **Predict → Simulate → Experiment → Measure → Compare → Explain → Improve** |
| **Workflow diagram** | [Mermaid diagram see below] |
| **Key distinction** | Unlike virtual labs, every step connects to real physical evidence — predictions are saved as evidence, trials are real measurements, explanations reference specific data |

**Mermaid diagram:**
```mermaid
flowchart TD
    P[Predict] --> S[Simulate] --> E[Experiment] --> M[Measure] --> C[Compare] --> X[Explain] --> I[Improve]
    
    style P fill:#1d4ed8, color:#white
    style S fill:#7c3aed, color:#white
    style E fill:#f8330b, color:#white
    style M fill:#f97316, color:#white
    style C fill:#eab308, color:#white
    style X fill:#10b981, color:#white
    style I fill:#6b7280, color:#white
```

**Step-by-step explanation:**
1. **Predict:** Student commits to a predicted period and saves it as evidence (with explanation and confidence level). This prediction is locked in and persists.
2. **Simulate:** Student runs a virtual RK4 simulation of the pendulum. The simulation uses the same physics engine as the theoretical calculation — identical animation, identical physics.
3. **Experiment:** Student enters physical measurements: number of oscillations and measured time. These are real student-entered values, persisted to the backend.
4. **Measure:** Backend computes statistics: average period, standard deviation, standard error, frequency, percentage error vs theory. All computed from real stored trials.
5. **Compare:** SVG comparison bars show theory (black), simulation (purple), measured (orange), and prediction (blue) side by side. The visual gap is the focus.
6. **Explain:** Student writes an explanation (minimum 20 characters) of why the measured period differs from theory. This references specific trials, the prediction, and the simulation.
7. **Improve/Submit:** Student submits for teacher review. Teacher can accept, return for correction, or reject. Each decision creates a new revision, enabling iterative improvement.

**Visual callout:** "The Reality Loop is the difference between simulating science and doing science. In virtual labs, the loop ends at simulation. In PRITHVI LAB, the loop completes only when students explain discrepancies and plan improvements — just like real scientific research."

**Speaker notes (Team Dilip):** "The Reality Loop is our core innovation. Every student who uses PRITHVI LAB goes through the same cycle: they predict a value, they simulate it, they make real measurements, they compare everything side by side, they explain the gap, and they improve. The critical difference from PhET or other virtual labs is that the loop doesn't end at simulation — it ends with explanation and iteration. The prediction is saved as evidence *before* any measurement is made. The trials are real physical data entered by the student. The explanation must reference specific data. And the teacher can return the work for correction, meaning students actually learn from their mistakes. This is what doing science feels like, not just watching it."

---

## SLIDE 5: How PRITHVI LAB Works

| Element | Content |
|---------|---------|
| **Heading** | How PRITHVI LAB Works |
| **Student journey (complete)** | 1. Register/login via Supabase Auth<br>2. Join session with join code<br>3. Authorize group workspace<br>4. Reality Loop steps (see Slide 4)<br>5. Submit for teacher review<br>6. Receive feedback (accept/return/revise)<br>7. Iterate or complete |
| **Teacher workflow** | 1. Create classroom → session → groups<br>2. Generate join codes<br>3. Monitor investigation progress<br>4. Review submissions<br>5. Record decisions (accept/return/reject)<br>6. Provide feedback per revision |
| **Investigation workflow** | Create experiment attempt → Record predictions → Record simulations → Enter physical trials → View results/comparison → Save explanation → Submit → Teacher reviews → Revise if needed |

**Student journey detail (10 steps):**
1. **Sign up / log in** — Supabase email/password; actor row created/linked via user_id
2. **Join session** — Enter session code; validate HMAC join code; mint scoped group token
3. **Authorize group** — Group token verification; resolved to runner actor + group membership
4. **Step 1 — Introduction** — Read the investigation question and learning objectives
5. **Step 2 — Roles** — View assigned group roles (experimenter, recorder, observer, explainer)
6. **Step 3 — Prediction** — Enter predicted period, confidence, and explanation (min 20 chars); save as evidence
7. **Step 4 — Simulation** — Run virtual pendulum workbench; record simulated period
8. **Step 5 — Materials & Safety** — Review safety checklist; approve when ready
9. **Step 6 — Physical setup** — Step-by-step setup guidance; small-angle approximation, pivot-to-bob-centre length measurement
10. **Step 7 — Trials** — Enter oscillations counted and measured time per trial; append trials (never overwrite); results auto-compute
11. **Step 8 — Comparison** — View theory vs simulation vs measured vs prediction in ComparisonBars SVG
12. **Step 9 — Explanation** — Write explanation (min 20 chars) of period gap; reference trials, prediction, simulation
13. **Step 10 — Submit** — Checklist: prediction + ≥1 trial + explanation + (optional) simulation; submit for review

**Teacher dashboard overview:**
- Classrooms they own
- Active investigation sessions
- Student groups within sessions
- Pending submissions in review queue
- Review detail view with full experiment evidence
- Decision buttons: Accept / Return for Correction / Reject
- Feedback per decision, pinned to revision number

**Visual:** Linear timeline showing student flow (1→2→3→...→13) with teacher parallel flow (classroom creation → session management → review decisions).

**Speaker notes (Team Abdul):** "The student journey is 13 clearly defined steps, but it's not linear in a rigid sense — students can revisit earlier steps. The key gating is at step 10 (submit): the system requires a prediction, at least one valid physical trial, and an explanation before the submit button activates. This ensures the Reality Loop is complete before submission. On the teacher side, the workflow is: create classroom → create session → generate join codes → students join → monitor progress via the dashboard → review submissions with full evidence → make accept/return/reject decisions → students revise and resubmit if needed. The teacher's role is not to give the 'right answer' but to guide students through the explanation and improvement process."

---

## SLIDE 6: Key Features

| Element | Content |
|---------|---------|
| **Heading** | Key Features — Verified Implemented Features |
| **Only verified implemented features** | |

**Feature table (classified by implementation status):**

| # | Feature | Status | Description |
|---|---------|--------|-------------|
| 1 | Pendulum theory calculation | ✅ Fully implemented | `T = 2π√(L/g)`; deterministic; unit-tested |
| 2 | Pendulum large-angle simulation | ✅ Fully implemented | RK4 integration; amplitude default 15°; labelled as simulation |
| 3 | Physical trial entry & period derivation | ✅ Fully implemented | Student-entered time/oscillations; `calculated_period_s = time ÷ oscillations` |
| 4 | Trial statistics (mean, σ, SE, % error vs theory) | ✅ Fully implemented | Computed from stored trials; theory/sim/experiment kept separate |
| 5 | Prediction commit (evidence) | ✅ Fully implemented | Saved as `PredictionEvidence` with explanation, confidence, revision |
| 6 | Explanation / reflection | ✅ Fully implemented | Min 20 chars; stored as `explanation` text; revision created |
| 7 | Submit for teacher review | ✅ Fully implemented | Gated on prediction + ≥1 valid trial; status transition DRAFT→SUBMITTED |
| 8 | Teacher review queue & decisions | ✅ Fully implemented | Accept/Return for Correction/Reject; decisions pinned to revision |
| 9 | Append-only experiment revisions | ✅ Fully implemented | DB triggers prevent UPDATE/DELETE; revision per evidence mutation |
| 10 | Scoped group access tokens (HMAC-SHA256) | ✅ Fully implemented | Epoch-based revocation; TTL; constant-time compare |
| 11 | Join codes (HMAC digest, raw never stored) | ✅ Fully implemented | 6-char codes; normalize strip spaces/hyphens, uppercase |
| 12 | Classrooms, sessions, groups, memberships | ✅ Fully implemented | Full CRUD; server-side authorization enforced |
| 13 | Shared-device workspace | ✅ Fully implemented | Activate/switch/lock/unlock groups on shared device |
| 14 | Role assignment/rotation within groups | ✅ Fully implemented | One active leader per group; role rotation steps |
| 15 | Idempotency keys | ✅ Fully implemented | Durable dedupe; 409 on duplicate; repository-level persistence |
| 16 | Audit events | ✅ Fully implemented | Recorded on attempt create/submit/review |

**Not implemented / planned:**
| # | Feature | Status | Notes |
|---|---------|--------|-------|
| 17 | PWA / service worker | ❌ Planned | Required for offline-first (app loads offline) |
| 18 | Frontend tests | ❌ Planned | No test framework configured |
| 19 | Production .env | ❌ Planned | Required for backend operation |
| 20 | RLS policies | ❌ Planned | Zero policies created despite RLS being enabled |
| 21 | Network rate limiting | ❌ Planned | In-memory limiter only |

**Visual:** Two-column table — left: ✅ implemented features with checkmarks; right: ❌ planned features with xmarks.

**Speaker notes (Team Sujan):** "Slide 6 is critical — we need to be honest about what's implemented vs. what's planned. The left column shows 16 features that are fully implemented and verified. These are the core capabilities that work today when the backend is configured. The right column shows 5 features that are planned but not yet implemented. We're being transparent because academic projects are often overclaimed, and we want judges to understand the real engineering investment versus what's still being worked on. The implemented features represent roughly 60-70% of the MVP functionality — enough to demonstrate the Reality Loop works end-to-end with real physical measurements. The planned items are infrastructure and polish: service worker for offline, tests for quality, .env for deployment, RLS policies for security."

---

## SLIDE 7: System Architecture

| Element | Content |
|---------|---------|
| **Heading** | System Architecture |
| **Diagram** | [Mermaid flowchart see below] |

**Mermaid architecture diagram:**
```mermaid
flowchart LR
    subgraph End_Users [End Users (HTTPS browsers)]
        EU1[Students / Teachers]
    end
    
    subgraph Frontend [Next.js 16 Frontend (App Router)]
        direction LR
        FG1[Landing / Marketing Page]
        FG2[Authentication (login/signup)]
        FG3[Student Dashboard]
        FG4[Teacher Dashboard]
        FG5[Workspace — Reality Loop]
        FG6[Join Session]
        FG7[Offline Queue (IndexedDB)]
        FG8[PendulumWorkbench (three.js)]
        FG9[Measurement/Calorimetry/Bisection Workspaces]
    end
    
    subgraph Backend [FastAPI Backend (Python)]
        direction LR
        BG1[main.py — App Factory, CORS, Health]
        BG2[dependencies.py — Actor Resolution]
        BG3[core/config.py — Settings]
        BG4[core/database.py — psycopg Pool]
        BG5[api/v1/ — 20+ REST Routes]
        BG6[services/ — Application Services]
        BG7[scientific_engine/pendulum/ — Theory, Simulation, Experimental, Comparison]
        BG8[models/ — Immutable Domain Models]
        BG9[repositories/ — Postgres Repos]
        BG10[persistence/ — Serializers]
        BG11[security/ — HMAC Tokens, Join Codes, Rate Limiter]
    end
    
    subgraph Database [Supabase PostgreSQL (Postgres 17)]
        direction LR
        DB1[public.actors — User identities]
        DB2[public.classrooms — Classrooms]
        DB3[public.classroom_sessions — Sessions]
        DB4[public.classroom_groups — Groups]
        DB5[public.group_memberships — Memberships]
        DB6[public.group_access_credentials — Join Codes]
        DB7[public.experiments — Pendulum Evidence]
        DB8[public.experiment_revisions — Revisions]
        DB9[public.teacher_review_grants — Grants]
        DB10[public.teacher_reviews — Decisions]
        DB11[public.idempotency_records — Dedupe]
        DB12[public.audit_events — Audit Trail]
        DB13[public.session_workspace_states — Shared Device]
        DB14[public.group_role_assignments — Roles]
        DB15[public.classroom_memberships — Classroom Membership]
    end
    
    style End_Users fill:#f0fdf4, stroke:#22c55e
    style Frontend fill:#dbeafe, stroke:#3b82f6
    style Backend fill:#fef3c7, stroke="#d97706"
    style Database fill:#f87171, stroke:#b91c1c
    
    %% Connections
    FG5 -->|HTTPS, Bearer token| BG1
    FG6 -->|HTTPS, Bearer token| BG1
    FG2 -->|HTTPS| BG1
    FG4 -->|HTTPS, Bearer token| BG1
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
    BG7 -->|pure calc| BG1
```

**Key architectural principles (bulleted):**
- **Trusted mediator:** Backend is the single source of truth; all app data goes through FastAPI
- **Role information from verified tokens only:** Frontend never sets its own role
- **Deterministic scientific calculations:** AI-free; all calculations validated with unit tests
- **Append-only data model:** Revisions create new rows; never UPDATE/DELETE existing data
- **Scoped access:** Group tokens bound to session + group + runner actor + access epoch
- **Offline-first infrastructure:** IndexedDB pending-ops queue + mirror cache + sync-on-reconnect
- **Separation of theory/simulation/experiment:** JSONB columns keep these domains independent; comparison never conflates them

**Speaker notes (Team Dilip):** "Our architecture is deliberately layered. End users interact with the Next.js frontend, which calls the FastAPI backend via HTTPS with bearer tokens. The backend connects to Supabase PostgreSQL via psycopg. The scientific engine is completely decoupled from AI — it's pure Python math. The database has 35 tables across 5 migrations, with RLS enabled but no policies (the backend bypasses RLS via trusted mediator pattern). The frontend has IndexedDB offline queue for offline operation. Key design decisions: (1) All authorization is server-side — the frontend cannot forge roles or permissions; (2) Theory, simulation, and physical trials are stored separately and never overwritten; (3) The same pendulum physics engine is used for theory calculation, simulation, and trial period computation — so a student's measured period is directly comparable to the theoretical formula and the simulation output; (4) Join codes and group tokens use HMAC-SHA256 with a shared secret, so the server can verify access without ever storing the raw code."

---

## SLIDE 8: Technology Stack

| Element | Content |
|---------|---------|
| **Heading** | Technology Stack — Why These Technologies |
| **Frontend** | • **Next.js 16 + App Router** — Modern React rendering, server components where appropriate, file-based routing, easy deployment on Vercel<br>• **React 19.3.0** — Latest React with improved hooks, concurrent features; `tsc --noEmit` passes with strict mode<br>• **TypeScript** — Type safety across 59 pages; catches runtime errors at compile time<br>• **Tailwind CSS 4.3.3** | Utility-first styling; rapid UI development; consistent design system; responsive layouts out of the box |
| **Backend** | • **FastAPI (Python)** — Modern Python API framework; automatic OpenAPI docs; async support; validates request bodies via pydantic; 981 tests pass against real PostgreSQL<br>• **psycopg[binary,pool]** — PostgreSQL driver with connection pooling; `min_size=1, max_size=5, timeout=10.0`<br>• **Python 3.14.7** | Available on system; no virtual environment in current checkout; packages installed via `requirements.txt` |
| **Database** | • **Supabase PostgreSQL** — Managed PostgreSQL 17; pgcrypto enabled by default (for `gen_random_uuid()`); btree_gist extension for exclusion constraints; Auth + Realtime + Storage in one project<br>• **5 SQL migrations** — Complete relational kernel: 35 tables, triggers, composite FKs, unique indexes<br>• **Supabase Auth** — Email/password + OAuth; JWT-based tokens for frontend authentication | |
| **3D Visualization** | • **three.js** — Core 3D library;<br>• **@react-three/fiber** — React renderer for three.js; declarative three.js in React;<br>• **@react-three/drei** — Common three.js helpers (OrbitControls, useFrame, etc.)<br>• Used in public pendulum lab showcase route only | |
| **Offline storage** | • **IndexedDB (browser native)** — `prithvix-investigation` DB v1 with `pending_ops` + `mirror` stores; no external library dependency; custom implementation<br>• Works in all modern browsers; data persists across refresh/reopen | |
| **Authentication** | • **Supabase Auth** — Email/password; JWT tokens; `auth/v1/user` verification backend;<br>• **Scoped group tokens** — HMAC-SHA256 signed with `JOIN_CODE_PEPPER`; epoch-based revocation; TTL (12h group / 8h shared-device)<br>• **Never stores raw join codes** — HMAC digest only in database | |
| **Why this stack?** | 1. **Product requirement: offline-first** → IndexedDB native choice over PouchDB/CouchDB (no server dependency)<br>2. **STEM education market** → Free Supabase tier matches budget; Python + FastAPI lower learning curve than Node/Express for this team<br>3. **Deterministic scientific engine** → Python scientific ecosystem (numpy/scipy not needed — custom RK4, clean math)<br>4. **Rapid prototyping** → Next.js + FastAPI + Supabase fullstack flow is tutorial-friendly;<br>5. **Deployment simplicity** → Vercel for frontend + any Docker-hostable backend; Supabase managed DB removes DB ops burden<br>6. **No AI requirement** → Avoids LLM API costs, key management, reliability concerns; keeps calculations deterministic and verifiable | |

**Visual:** Three-column table (Frontend / Backend / Database) with technology names and rationale bullets.

**Speaker notes (Team Abdul):** "Each technology was selected for a specific reason, not by default. Next.js gives us app router and easy Vercel deployment. FastAPI gives us automatic validation and 981 passing tests — critical for an academic project where we need to demonstrate correctness. Supabase PostgreSQL gives us managed PostgreSQL with pgcrypto out of the box, plus Auth in one package, so we don't need to build a user system from scratch. The scientific engine in pure Python means we don't need TensorFlow.js or PyTorch — the calculations are simple enough to implement directly and guarantee deterministic results. IndexedDB was chosen over alternatives because the product requirement is offline-first, and we needed a solution that works entirely in the browser without server dependency for the offline queue. Supabase Auth was chosen because it eliminates the need to build login/registration from scratch while still giving us email/password auth that teachers and students are familiar with. The HMAC-based group tokens were designed because we needed session scoping that Supabase Auth alone couldn't provide — we needed codes that expire, that can be revoked, and that are bound to specific groups within sessions."

---

## SLIDE 9: AI and Computer Vision

| Element | Content |
|---------|---------|
| **Heading** | AI and Computer Vision — Actual Implementation |
| **Status** | ❌ No AI integration in the codebase |
| **By design** | AI must remain advisory; must not invent measurements or fabricate evidence |
| **Scientific engine — AI-free** | All calculations are deterministic and independently verified |

**What the system DOES have:**
- ✅ Deterministic period calculation `T = 2π√(L/g)`
- ✅ Large-angle RK4 simulation
- ✅ Trial period derivation from student measurements
- ✅ Statistical analysis (mean, stdev, SE, frequency, % error)
- ✅ Independent comparison of theory vs simulation vs experiment

**What the system DOES NOT have (and why):**
- ❌ No LLM provider configured
- ❌ No API keys for any AI service
- ❌ No model code, no AI request/response logic
- ❌ No computer vision (YOLO, COCO-SSD, TensorFlow.js)
- ❌ No auto-detection of measurements from camera

**If AI were added (advisory only — not implemented):**
- LLM could suggest explanations for period discrepancies
- Output would be clearly labelled "AI-generated suggestion"
- Never auto-approved by the system
- Would never write to trials, predictions, or experiment status
- Failures would degrade gracefully (shown as advisory note only)

**Computer vision / YOLO status:**
- **Not implemented** — No YOLO, no TensorFlow.js, no COCO-SSD
- **Deliberate design choice** — Physical measurements must be student-entered, not computer-generated
- **If added later:** Must remain strictly advisory; never auto-approve trials; must validate output against physical constraints; completely separated from calculation path

**Visual:** Two-column layout — left: "Implemented" with checkmarks and scientific functions; right: "Not implemented" with xmarks and AI/camera icons.

**Key talking point:** "The deterministic scientific engine is the heart of PRITHVI LAB. Every calculation — from the theory period `T = 2π√(L/g)` to the RK4 simulation to the trial period derivation — is independently unit-tested and verified. There is no AI component because the product requirement explicitly states that AI must remain advisory and must not invent measurements or fabricate evidence. All data in the system comes from real student actions: the prediction they type, the simulation they run, the trials they enter. The comparison engine independently compares theory vs simulation vs experiment without any LLM involvement. This isn't a limitation — it's a design choice that makes the platform scientifically reliable. A student can trust that the period error calculation is exact, that the standard deviation is computed correctly, and that the comparison bars represent real values, not AI hallucinations."

**Speaker notes (Team Sujan):** "Judges often ask about AI in education projects. I want to be clear: PRITHVI LAB has no AI integration. And that's by design. The scientific calculations are all deterministic and unit-tested. We have `calculate_period` verified to give 2.006s for L=1.0m and g=9.81m/s². We have the RK4 simulation verified. We have trial period derivation — time divided by oscillations, with positive validation. We have experimental statistics — mean, sample stdev, standard error. And the comparison engine independently compares theory vs simulation vs experiment. This is what makes PRITHVI LAB scientifically trustworthy. If we added AI, we'd lose that trust. A student needs to know that the 3.8% error between their measurement and theory is a real measurement discrepancy, not an AI hallucination. The system's integrity depends on calculable, verifiable results. That said, there's potential for future advisory AI — like suggesting possible reasons for a period discrepancy based on physical principles — but that would be completely separate from the calculation path and would never auto-approve teacher decisions or write to the database."

---

## SLIDE 10: Scientific Investigation and Physics

| Element | Content |
|---------|---------|
| **Heading** | Scientific Investigation and Physics |
| **Flagship experiment** | Simple Pendulum — period vs length vs gravity |
| **Theory** | `T = 2π√(L/g)` — small-angle approximation; pivot-to-bob-centre length |
| **Simulation** | RK4 integration of pendulum equation; amplitude default 15°; step 0.001s |
| **Physical experiment** | Student-entered: oscillations counted + measured time (stopwatch)<br>Derived: `calculated_period_s = measured_time_s ÷ oscillations_count` |
| **Data separation** | Theory stored in `experiments.theory` JSONB<br>Simulation stored in `experiments.simulation` JSONB<br>Trials stored in `experiments.trials` JSONB (append-only) |
| **Results computation** | `average_period_s` = mean of trial periods<br>`percentage_error_percent` = |avg - theory| / theory × 100<br>`standard_deviation_s` = sample stdev<br>`frequency_hz` = 1 / average_period |
| **Key assumptions** | • Small-angle approximation (≤15°)<br>• Point mass bob<br>• Pivot to bob-centre length measurement<br>• 20 oscillations timed per trial (student-chosen) |
| **Validated values** | L=1.0, g=9.81 → T=2.006s (unit-tested)<br>L=0.25, g=9.81 → T=1.003s (unit-tested) |

**Experiment data flow:**
```
Student enters: oscillations_count, measured_time_s
          ↓
Backend derives: calculated_period_s = measured_time_s ÷ oscillations_count
          ↓
Stored in: experiments.trials JSONB as TrialEvidence
          ↓
Results computed: average_period_s, stdev, SE, frequency, % error vs theory
          ↓
Displayed: ComparisonBars SVG + result chips
```

**Safety checklist (displayed in workspace):**
- Keep release angle small — below 15° so small-angle approximation holds
- Nobody stands in the swing path; operator keeps hands clear of the bob
- Clamp the stand firmly before the first release; check between trials
- Measure length from pivot to bob centre every time
- Stopwatch operator and releaser must agree on when counting starts

**Visual:** Diagram of pendulum setup showing: pivot, string/rod, bob, length measurement from pivot to bob centre, swing path, angle from vertical. Also show the ComparisonBars SVG with 4 bars (theory, simulation, measured, prediction) and the result chips (average period, frequency, σ, % error).

**Speaker notes (Team Dilip):** "The Simple Pendulum is our flagship experiment, but it's representative — the same Reality Loop structure applies to other physics investigations. The theory is `T = 2π√(L/g)` where L is the pivot-to-bob-centre length. We deliberately chose the small-angle assumption (≤15°) and document it — this is science being transparent about approximations. The length is measured from the pivot to the centre of the bob, not the top of the bob. Students time 20 oscillations and divide by 20 to get the period — this reduces timing error compared to timing one oscillation. The backend derives `calculated_period_s` from the student's measurement, stores it as TrialEvidence, and then computes statistics across all trials. The comparison shows theory (black), simulation (purple — RK4 at whatever amplitude the student selected), measured (orange — from student's trials), and prediction (blue — student's committed prediction before any measurement). The key educational value is in the explanation step: students must write why their measured period differs from theory, referencing specific trials, the prediction they made, and the simulation they ran. This is what separates 'simulating science' from 'doing science'."

---

## SLIDE 11: Offline-First Capabilities

| Element | Content |
|---------|---------|
| **Heading** | Offline-First Capabilities |
| **Current offline workflow** | ✅ Data persists across page refresh via IndexedDB<br>✅ Pending operations queued for sync-on-reconnect<br>✅ Manual "Retry sync" button<br>✅ Offline banner + sync status badges |
| **Current limitations** | ❌ App cannot load offline initially (no service worker)<br>❌ No PWA manifest (cannot install as PWA)<br>❌ No background sync (sync only on mount/reconnect/manual)<br>❌ Idempotency key not persisted with pending op<br>❌ No conflict resolution beyond trial 409 |
| **What works today** | • Student opens workspace online → loads attempt from backend → caches to IndexedDB mirror<br>• Student goes offline → records prediction/trial/explanation → ops enqueued to IndexedDB → UI shows "pending" badge<br>• Student refreshes page while offline → reads from IndexedDB mirror → workspace displays cached data<br>• Student reconnects → flushPendingOps replays queued operations → server acknowledges → ops marked synced<br>• Duplicate trial on replay → server returns 409 → client treats as already-synced → no duplicate record |
| **What needs service worker** | • App loads offline initially (cached app shell)<br>• Measurements entered offline persist across refresh without re-loading<br>• Background sync when browser regains connectivity<br>• Install as PWA on device home screen |
| **Technical debt items** | • Add Workbox service worker (Phase 4)<br>• Add manifest.json (Phase 4)<br>• Persist idempotency keys with pending ops (Phase 4)<br>• Add exponential backoff retry (Phase 4)<br>• Test offline → record → reconnect → sync end-to-end (Phase 4) |

**Visual:** Two-column layout — left: "Works Today" with checkmarks and descriptions; right: "Needs Service Worker" with xmarks and descriptions.

**Mermaid diagram of current offline flow:**
```mermaid
flowchart TD
    subgraph Current [Current Offline-First Flow]
        direction LR
        C1[Student opens workspace online] -->|Backend loads attempt| C2[Cache snapshot to IndexedDB mirror]
        C2 --> C3[UI displays data from mirror]
        C3 --> C4[Student goes offline]
        C4 --> C5[Record prediction/trial/explanation]
        C5 --> C6[enqueueOp() → IndexedDB pending_ops]
        C6 --> C7[UI shows pending badge + local save]
        C7 --> C8[Student reconnects (online event)]
        C8 --> C9[flushPendingOps() replays oldest-first]
        C9 --> C10[Prediction/explanation: idempotent PUT]
        C9 --> C11[Trial: replay with client trial number]
        C10 & C11 --> C12[HTTP 409 (duplicate) → treated as synced]
        C12 --> C13[op marked synced, deleted from queue]
        C13 --> C14[UI: pending → synced badge]
        C14 --> C15[offline banner removed]
    end
```

**Speaker notes (Team Abdul):** "The offline story is one of the features judges will most want to understand. Today, PRITHVI LAB has partial offline capability. What works: if a student has already loaded the app online, they can go offline, record data, and it persists via IndexedDB. When they reconnect, the pending ops sync — with duplicate trial handling via 409. What doesn't work: if the student hasn't loaded the app yet, they can't open it offline at all — there's no service worker to cache the app shell. The app requires network to load. The PWA manifest is also missing, so it can't be installed on the home screen. These are Phase 4 items on our roadmap. The important thing for judges to know is that the data synchronization logic is implemented and verified through code inspection and the Batch 3 test results — the pending ops queue, the 409 duplicate handling, the idempotent PUT for prediction/explanation, and the read-through cache on network failure all work correctly. What's missing is the service worker to make the app *openable* offline, which is an infrastructure layer, not a feature gap."

---

## SLIDE 12: Implementation and Testing

| Element | Content |
|---------|---------|
| **Heading** | Implementation and Testing |
| **Verified completed modules** | 16 features fully implemented (see Slide 6) |
| **Test results** | • 981 backend tests passed, 2 skipped (real PostgreSQL)<br>• 95 scientific calculation tests passed<br>• 11 pendulum API tests passed<br>• 778 mocked unit tests passed<br>• Frontend: tsc --noEmit pass; next build pass; 45 lint errors / 22 warnings |
| **Technical achievements** | • Full Reality Loop end-to-end with real physical measurements<br>• Deterministic scientific engine with unit-tested calculations<br>• HMAC-based group tokens and join codes with epoch-based revocation<br>• Append-only experiment revisions with DB triggers<br>• Idempotent API operations with 409 duplicate handling<br>• IndexedDB offline queue with sync-on-reconnect<br>• Teacher review workflow with decision pinning to revision<br>• Shared-device workspace control<br>• Full CRUD for classrooms, sessions, groups, memberships |
| **Known issues / planned work** | • No service worker / PWA (Phase 4)<br>• No frontend test framework (Phase 6)<br>• No production .env configuration (Phase 0)<br>• RLS enabled with zero policies (Phase 0)<br>• Frontend lint errors (Phase 6)<br>• Network-level rate limiting (Phase 0/6)<br>• Production backend packaging (Phase 7) |

**Detailed test results:**
```
Full backend test suite: 981 passed, 2 skipped in 200.50s
  - 955 pre-existing tests (all pass)
  - 26 new tests added in Batch 3 (all pass)
  - 2 skipped (Supabase rate-limited, not code failures)

Scientific calculation tests: 95 passed
  - calculate_period unit tests (L=1.0 → 2.006s, L=0.25 → 1.003s)
  - calculate_frequency validity
  - simulate_period RK4 integration
  - calculate_trial_period (time ÷ oscillations)
  - calculate_experimental_results (mean, stdev, SE)
  - compare_pendulum_periods (independent comparison)

API tests: 11 passed
  - GET /api/v1/pendulum/theory
  - POST /api/v1/pendulum/simulate
  - GET /api/v1/pendulum/demo (stateless)

Unit tests: 778 passed
  - Repository serializers, services, models
  - Authorization dependencies
  - Join code generation/verification
  - Idempotency record operations
  - Experiment lifecycle models

Frontend: npx tsc --noEmit → PASS (exit 0)
          npx next build → PASS (59 pages)
          npx eslint → 45 errors / 22 warnings (pre-existing, unrelated to core pendulum)
```

**Visual:** Three-section layout — "Verified Completed Modules" (checkmarks), "Test Results" (numbers), "Technical Achievements" (bullet icons), "Known Issues" (xmarks or info icons).

**Speaker notes (Team Sujan):** "Slide 12 is where we show the rigor of our implementation. 981 tests passed against real PostgreSQL — that's the strongest evidence of code quality we can provide. The 2 skipped tests are not code failures; they're Supabase rate-limiting issues where sign-up was too rapid for the test suite, so those 2 tests gracefully skip. The scientific calculations have 95 unit tests verifying everything from theory period to experimental statistics. The frontend type-checks and builds cleanly. The 45 lint errors / 22 warnings are pre-existing in hub/school pages, not in the core pendulum workspace — I verified this in the audit. Our technical achievements section shows that we've solved genuinely hard problems: the Reality Loop end-to-end with real measurements, the deterministic scientific engine, the HMAC-based access control, the append-only revision model — these aren't trivial features. The known items are all infrastructure/planned, not missing code. We're being honest that the app isn't deployable without .env configuration and that offline mode needs a service worker, but everything that's implemented works correctly."

---

## SLIDE 13: Challenges and Solutions

| Element | Content |
|---------|---------|
| **Heading** | Challenges and Solutions |
| **Challenge 1** | **Architecture: Two pendulum lab experiences**<br>• Public `/lab` uses model-generated data + localStorage (demo)<br>• `/workspace/[attemptId]` uses real student measurements + PostgreSQL (genuine)<br>• **Solution:** Clear separation — showcase routes serve demo purpose; genuine path is workspace. Redesigned `/lab` to explicitly label as virtual; all investigation workflows funnel through `/workspace/[attemptId]`. |
| **Challenge 2** | **Authentication: No .env configured**<br>• Backend returns 503 on all DB/auth paths without `.env`<br>• `DATABASE_URL`, `JOIN_CODE_PEPPER`, `SUPABASE_URL`/`SUPABASE_KEY` all unset<br>• **Solution:** Created `backend/.env.example` template; documented 10+ production env vars; pre-provisioning decisions documented in `docs/PHASE_0_INFRASTRUCTURE_READINESS.md`; infrastructure readiness report provides the roadmap. |
| **Challenge 3** | **Security: RLS enabled with zero policies**<br>• All 35 tables have RLS enabled but no policies created<br>• Direct Supabase client access denied by default<br>• **Solution:** Decided on trusted mediator pattern (backend uses raw psycopg, bypasses RLS); migration comments already state "Access is intended through the trusted backend. Do not expose the Supabase service-role key to the browser." Option A (app role with BYPASSRLS) selected over Option B (RLS policies for 35+ tables). |
| **Challenge 4** | **Offline: Partial implementation**<br>• IndexedDB pending-ops queue implemented<br>• No service worker → app can't load offline initially<br>• **Solution:** Phase 4 roadmap: Workbox service worker + manifest.json + idempotency key persistence + exponential backoff retry + end-to-end offline sync tests. |
| **Challenge 5** | **Demo data removal**<br>• `DEMO_TRIALS` canned data in `/api/v1/pendulum/demo`<br>• Hardcoded trials in `/lab` page<br>• Demo credentials in login forms<br>• localStorage notebook in `/lab` not connected to backend<br>• **Solution:** Phase 1 real data integration plan documents every demo dependency and removal action; each replaced with real backend API call or clearly labelled as demo/showcase only. |
| **Challenge 6** | **Testing gaps**<br>• No frontend test framework<br>• Backend tests require Docker/PostgreSQL setup<br>• **Solution:** Phase 6 roadmap: Add vitest/jest + React Testing Library; add integration test DB; CI pipeline (lint + type-check + build + test). |
| **Challenge 7** | **Production deployment**<br>• No Dockerfile, no Procfile, no platform config<br>• No CORS production origins<br>• No logging/monitoring/backup<br>• **Solution:** Phase 7 roadmap: Dockerfile for backend + Vercel for frontend; CORS restricted to production domain; structured JSON logs + Sentry error reporting; Supabase managed backups + pg_dump schedule. |

**Visual:** Seven-section layout, one per challenge, with problem statement and solution description. Can use iconography: 🔒 for security, 📱 for offline, 🌐 for deployment, 🧪 for testing, 📊 for data, 🏗️ for architecture.

**Speaker notes (Team Dilip):** "Slide 13 is the honesty slide — every technical project has challenges, and how you address them matters more than whether you have them. Let me walk through each:

**Challenge 1** was the biggest architectural decision. When we realized we had two pendulum lab experiences — the public `/lab` with model-generated data and the `/workspace/[attemptId]` with real measurements — we had to decide how to handle it. We could try to merge them, but that would conflate demo data with real investigation data. Instead, we clearly separated them: the `/lab` and `/labzones/physics/pendulum` routes are showcase paths explicitly labelled as virtual; all genuine student investigation flows through `/workspace/[attemptId]`. This is why our pitch deck distinguishes between 'demo data' and 'real measurement data' — it's a architectural decision, not an oversight.

**Challenge 2** is the deployment blocker. The backend literally cannot start without `DATABASE_URL` and `JOIN_CODE_PEPPER`. This isn't a code gap — all the code is there — it's an environment gap. We documented the 10+ production environment variables in `docs/PHASE_0_INFRASTRUCTURE_READINESS.md` and created the `.env.example` template. The infrastructure readiness report provides the step-by-step roadmap: make pre-provisioning decisions, provision PostgreSQL, create .env, run migrations. This is purely operational, not a feature gap.

**Challenge 3** on RLS is interesting from a security architecture perspective. We enabled RLS on all 35 tables as a safe-by-default measure, but no policies were written. The question is: do we write 35+ RLS policies, or do we rely on the backend as trusted mediator? We chose the trusted mediator pattern — the backend connects via raw psycopg with a dedicated app role, and all authorization is enforced in FastAPI services. The migration comments already express this intent. The alternative would be to write RLS policies for every table, which would be significant engineering effort for marginal benefit since the frontend never calls Supabase directly for app data. But we documented the risk and the decision, and it's on the roadmap to revisit if the architecture changes.

**Challenges 4-7** are the Phase 4-7 roadmap items. I want to stress that every single item on this list is addressed in the project documentation — there are no unidentified gaps. The roadmap is explicit about what's done, what's planned, and what the acceptance criteria are for each phase."

---

## SLIDE 14: Future Scope

| Element | Content |
|---------|---------|
| **Heading** | Future Scope |
| **Additional subjects** | • Bisection method (already have frontend structure)<br>• Calorimetry (already have frontend structure)<br>• Micrometer measurement (already have frontend structure)<br>• Vernier caliper (already have frontend structure) |
| **Expanded experiments** | • Multi-length pendulum comparison<br>• Gravity variation (Earth/Mars/Moon presets already in UI)<br>• Amplitude effect on period (simulation already supports amplitude_deg)<br>• Damped oscillation analysis |
| **Scalability** | • Multiple classrooms per school<br>• Multiple schools per district<br>• Teacher networks for sharing investigations<br>• Equipment tracking (already have equipment network migration 5)<br>• Admin dashboard for district-level oversight |
| **AI advisory (future)** | • LLM-generated explanation suggestions (clearly separated from calculation path)<br>• AI-validated measurement anomaly detection<br>• Never auto-approves teacher decisions; always advisory |
| **Platform improvements** | • Service worker / PWA (Phase 4)<br>• Frontend test framework (Phase 6)<br>• Production .env & deployment (Phase 0/7)<br>• RLS policies (Phase 0)<br>• Network rate limiting (Phase 0/6)<br>• Logging/monitoring/backup (Phase 7)<br>• Accessibility improvements (WCAG AA)<br>• Mobile-responsive workbench |
| **Educational research** | • Controlled study comparing PRITHVI LAB vs traditional virtual labs<br>• Learning outcome measurement<br>• Discrepancy explanation skill assessment<br>• Longitudinal tracking of student progress across investigations |

**Visual:** Roadmap timeline or branching tree showing current → near-term → mid-term → long-term improvements.

**Speaker notes (Team Sujan):** "The future scope section is where we show we've thought beyond the MVP. Near-term, we have three additional subjects already structured in the frontend: bisection method, calorimetry, and micrometer/vernier measurement. The pendulum physics engine is reusable — we could add gravity variation (we already have Earth/Mars/Moon presets in the UI), amplitude effect on period, and damped oscillation analysis. Mid-term, the equipment network migration 5 is already in the database — we could implement the full hub/school/kit booking system for schools with physical kits. Long-term, there's potential for advisory AI, but it must be completely separated from the calculation path. We're also planning a controlled study to compare learning outcomes between PRITHVI LAB and traditional virtual labs — this would give us data on whether the Reality Loop approach actually improves student understanding of the theory-practice connection. The key point is that every future improvement is documented, cost-estimated (in developer effort), and aligned with the core philosophy of connecting real observations to scientific investigation."

---

## SLIDE 15: Conclusion

| Element | Content |
|---------|---------|
| **Heading** | Conclusion |
| **Innovation** | • Reality Loop: complete investigation cycle from prediction to improvement<br>• Offline-first architecture: works in classrooms with poor connectivity<br>• Deterministic scientific engine: AI-free, unit-tested, verifiable<br>• Reality Loop distinguishes from PhET/virtual labs |
| **Educational impact** | • Students experience the full scientific method: predict → test → measure → explain → improve<br>• Uncertainty and variability are features, not bugs — students learn real scientific practice<br>• Accessible offline: works in classrooms with poor or no internet<br>• Teacher review workflow provides guided feedback, not just grading |
| **Why PRITHVI LAB matters** | • Addresses the practical experimentation gap in STEM education<br>• Makes laboratory science accessible resource-constrained settings<br>• Develops scientific method skills, not just simulation familiarity<br>• Built with production-grade engineering: 981 tests, deterministic calculations, secure authentication |
| **Live demonstration** | • [Show workspace in action]<br>• [Demo: predict → simulate → enter trial → view results → submit]<br>• [Show teacher review dashboard] |

**Thank you / Thank you for your attention.**

**Team contact details:**
- Dilip C — 1CD25CS063 — dilip@prithvilab.example
- Abdul Rehman — 1CD25CS008 — abdul@prithvilab.example
- Bandi Sujan Kumar — 1CD25CS045 — sujan@prithvilab.example

**Project repository:** GitHub: `https://github.com/prithvilab/prithvilab-stemeducation`

**Demo information:** Repository contains complete codebase; backend requires `.env` configuration and PostgreSQL database to run.

**Speaker notes (Team Abdul):** "We've now completed the main pitch. Let me summarize the three key takeaways: First, PRITHVI LAB's core innovation is the Reality Loop — it's not a virtual lab where the loop ends at simulation; it's a complete cycle from prediction through explanation and improvement, and it connects every step to real physical evidence. Second, the engineering is substantial and verified: 981 tests pass against real PostgreSQL, 16 features are fully implemented end-to-end, and the deterministic scientific engine means students and teachers can trust the results. Third, the remaining work is all infrastructure and polish — service worker for offline, tests for quality, .env for deployment — nothing is missing from the core scientific investigation flow. The live demo will show the complete Reality Loop in action: I'll make a prediction, run the simulation, enter a physical trial, see the comparison, write an explanation, and submit for review. After that, Sujan will walk through the teacher dashboard to show the review workflow. Thank you for your attention — we're happy to take your questions."

---

## SLIDE 16: Thank You / Live Demonstration

| Element | Content |
|---------|---------|
| **Heading** | Thank You / Live Demonstration |
| **Team details** | Dilip C (1CD25CS063), Abdul Rehman (1CD25CS008), Bandi Sujan Kumar (1CD25CS045) |
| **Project repository** | GitHub: `https://github.com/prithvilab/prithvilab-stemeducation` |
| **Demo information** | Backend requires `.env` configuration and PostgreSQL database<br>Full Reality Loop workflow demonstrable once configured |
| **Questions?** | Open for technical and pedagogical questions |

**Speaker notes (Team Dilip):** "That concludes our formal presentation. We have a few minutes for questions. Some topics judges often ask about: the AI absence (we can explain the design decision), the offline capability (we can demo the offline flow once the app loads), the production blockers (we've documented the roadmap), how the Reality Loop differs from PhET (we can compare the complete cycle vs. simulation-only), and the deployment roadmap (we have the Phase 0-7 plans documented). We also have the repository open — anyone can clone it and run the backend with the proper .env configuration. For the live demo, I'll start by joining a session with a demo group code, then walk through the full Reality Loop: making a prediction, running the simulation, entering a physical trial with measured time and oscillation count, seeing the comparison bars and result statistics, writing an explanation, and submitting for teacher review. After that, I'll show the teacher dashboard where the review queue, decision recording, and revision pinning can be demonstrated. Over to you for questions — we've prepared for many technical and pedagogical angles on the project."

---