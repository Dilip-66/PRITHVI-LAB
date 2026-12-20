# PRITHVIX — Round 2 Final Evaluation Pitch

> **The lab is not a place. It is a workflow.**
>
> Predict → Simulate → Measure → Compare → Explain → Keep the evidence.

This is the final-round pitch pack: the spoken script, the exact live-demo choreography, the feature map, the security deep dive, the numbers we can defend, and the jury Q&A.

---

## 0. The 30-second version (memorise this)

> "Every science syllabus promises a laboratory. Most classrooms deliver a diagram.
>
> PRITHVIX closes that gap with three layers: a browser science lab where students **predict, simulate and measure**; a classroom layer where teachers **see every group's evidence live and review it without rewriting it**; and a shared equipment network that moves **real physical kits** between schools that cannot afford their own.
>
> Four experiments are live. The whole loop — teacher opens a session, students join, run the experiment, submit evidence, teacher reviews — works today. And it is built like a system that can be trusted: scoped credentials, immutable revisions, row-level security, and a scientific engine we can prove.
>
> This is PRITHVIX. **Predict. Measure. Prove.**"

---

## 1. The architecture in one picture

```
                        ┌──────────────────────────────────────────┐
                        │              PRITHVIX                    │
                        │   "the operating system for the lab"     │
                        └──────────────────────────────────────────┘
                                           │
        ┌──────────────────────────────────┼──────────────────────────────────┐
        │                                  │                                  │
┌───────▼────────┐              ┌──────────▼──────────┐            ┌──────────▼──────────┐
│  1. THE LAB    │              │  2. THE CLASSROOM   │            │  3. THE KIT NETWORK │
│                │              │                     │            │                     │
│ 4 live labs    │              │ Teacher sessions    │            │ Hubs ↔ schools      │
│ 3 subjects     │              │ Groups + roles      │            │ 11 demo kits        │
│ 51 3D assets   │              │ Join codes          │            │ Availability from   │
│ Theory + RK4   │              │ Shared-device mode  │            │ inspection +        │
│ Real numbers   │              │ Live progress       │            │ bookings            │
│                │              │ Evidence + review   │            │ Full handover chain │
└───────┬────────┘              └──────────┬──────────┘            └──────────┬──────────┘
        │                                  │                                  │
        └──────────────────────────────────┼──────────────────────────────────┘
                                           │
                        ┌──────────────────▼──────────────────┐
                        │        THE TRUST LAYER              │
                        │ Scoped tokens · HMAC codes · RLS    │
                        │ Immutable revisions · Audit events  │
                        │ Idempotency · Rate limits · Tests   │
                        └─────────────────────────────────────┘
```

**One sentence for the judges:** *PRITHVIX turns the science lab from a place you visit into a workflow you can audit.*

---

## 2. Full 12-minute pitch script

> Timing assumes 12 minutes + 3–5 minutes Q&A. Cut-down versions are in §11.
> Stage directions are in `[brackets]`. Spoken words are in quotes.

### 0:00 – 0:45 · The hook

`[Stand centre. No slide. Speak slowly.]`

> "Good morning.
>
> Every science syllabus promises a laboratory. Most classrooms deliver a diagram.
>
> Think about what that costs. A student memorises **T = 2π√(L/g)** for an exam, but she has never watched a real pendulum disagree with that formula. She has never had to explain *why* the measurement was 2.007 seconds when the theory said 2.006. She has never kept evidence that a teacher could actually check.
>
> That gap — between the science we promise and the science a student can touch — is what we built PRITHVIX to close.
>
> Not with a video. Not with a quiz. With the actual scientific workflow: **predict, simulate, measure, compare, explain, and keep the evidence.**
>
> Today we will show you the complete loop, live: a teacher opening a class, students running an experiment, the teacher reviewing real evidence, and the physical kit network that makes the hands-on part possible.
>
> Let's go into the lab."

### 0:45 – 1:45 · The problem (three shortages, one consequence)

`[Count them on your fingers. Keep it human, not market-sizing.]`

> "Schools face three shortages.
>
> **One: equipment.** A real lab needs space, apparatus, consumables and safety. For thousands of schools, that building does not exist. And even where it does, one kit is shared by six periods a day.
>
> **Two: teacher time.** One teacher cannot watch twelve groups, time twelve pendulums, and grade twelve lab notebooks in a 45-minute period. So lab work becomes a demonstration — or a worksheet.
>
> **Three: trust.** Group work hides who did what. A simulation can hide whether anyone learned anything. And a paper notebook can be rewritten after the teacher's feedback.
>
> Put those together and the consequence is bigger than missing equipment: **students consume science instead of producing it.**
>
> We asked a different question: what if the lab came to the classroom — and what if every step left evidence?"

### 1:45 – 2:30 · The solution and the three kinds of sharing

`[Switch to the live landing page. Do not read the slide.]`

> "PRITHVIX is three layers in one product.
>
> **The Lab.** Four live experiments across Physics, Chemistry and Mathematics, with 51 curated 3D assets and a real scientific engine behind the numbers.
>
> **The Classroom.** A teacher owns the session, creates groups, gives each group a scoped credential, watches progress live, and reviews submitted evidence.
>
> **The Kit Network.** Physical apparatus is shared between partner hubs and schools, with availability computed from inspections and bookings — not from a badge.
>
> And that gives us three kinds of sharing, which is the heart of the design:
>
> **Share the work** — one group, four roles, one evidence trail.
> **Share the device** — one classroom computer rotates between groups, safely.
> **Share the kit** — one physical kit serves many schools.
>
> Three kinds of sharing. One system.
>
> Now — you may be thinking, *PhET is free, and Labster has three hundred labs.* Both are true, and both are good at the lab itself. But neither runs the classroom around the lab: committed predictions, group-scoped evidence, immutable revisions, a shared-device handover, or a physical kit chain. **They optimize the experiment. We optimize the evidence that the experiment happened.**"

`[If short on time, deliver only the last sentence. The full competitive answer is in §7.5.]`

### 2:30 – 3:25 · Demo 1: the teacher opens the investigation

`[Tab 1: /login → /teacher/dashboard]`

> "This is the teacher console. I'm signed in as a Grade 9 science teacher.
>
> One investigation is live: **Simple Pendulum — Unit 4 Practical**, with two groups.
>
> Watch what the teacher controls. She opens the session. The system generates a **six-character class join code**, and a **separate six-character credential for each group** — Group A and Group B.
>
> Two things matter here. First, these codes are **shown once**. The database stores only an HMAC digest — never the raw code. Second, she can **revoke every code** with one action.
>
> She can run this class in two modes: **student devices** — every group joins from their own phone or laptop — or **shared classroom device** — one computer rotates between groups. We built both because both are real classrooms.
>
> The live monitor is not a checklist. Every stage — prediction done, simulation done, trials recorded, explanation written, submitted, reviewed — is **derived from persisted evidence**. If it says 'trials recorded', there are trials in the database."

### 3:25 – 5:45 · Demo 2: the student runs the real experiment

`[Tab 2: /join. Enter the class code, then Group A's credential.]`

> "Now I'm the student. I open the join page, type the class code from the board, then my group's credential.
>
> I'm inside our group workspace. Ten steps: introduction, roles, prediction, virtual experiment, materials and safety, physical setup, measurements, results, explanation, submit.
>
> **Step one is prediction — before any measurement.**
>
> The group predicts the period of a 1-metre pendulum. They enter **2.00 seconds** and commit it. The prediction is now evidence. They cannot quietly change it after seeing the answer.
>
> Now the virtual experiment. Three numbers appear side by side:
>
> - **Theory: 2.0061 seconds** — `T = 2π√(L/g)`
> - **Simulation: 2.0147 seconds** — our RK4 integration of the exact equation, `θ″ = −(g/L)·sin θ`
> - **Measured: 2.0067 seconds** — from the group's trials, **0.03% error**
>
> And here is the part I love. Theory and simulation **disagree by 0.43%** at 15 degrees. That is not a bug. That is the small-angle approximation failing, exactly as it should. The lesson is the gap.
>
> Watch what happens when I increase the release angle to 45 degrees. Theory stays at 2.006. Simulation grows to **2.086 seconds — a 4% difference.** The student can *see* the approximation break.
>
> Change gravity to the Moon: theory jumps to **4.94 seconds**. Same length, same formula, different world.
>
> Now the physical trials. The group times 20 oscillations, records the time, and the system computes the period. A wrong reading does not overwrite the old one — **it becomes a new trial.** The notebook is append-only.
>
> And notice this badge: **pending sync.** If the school Wi-Fi drops, the workspace keeps working from a local copy, queues the evidence in the browser, and replays it safely when the connection returns. The lab does not die because the network did.
>
> Finally, the explanation. The group has to answer: *why* does the simulation differ from the theory? That is the actual learning. Then they submit.
>
> Every number, every trial, every sentence is now evidence."

### 5:45 – 6:45 · Demo 3: sharing one device safely

`[Optional but high-impact. Tab 3: the pre-created shared-device session → /shared-device]`

> "Now the reality for most schools: one computer for the whole class.
>
> This is the shared-device handover screen. Group A is finished. The teacher activates Group B.
>
> Watch the screen. Group A's work is **gone from the display** — but not from the database. The next group never sees the previous group's prediction or trials.
>
> The teacher can also **lock the workspace**. While locked, no group can read or write. One button. That is privacy and control on a single device.
>
> This is how a school with one laptop still runs a real group investigation."

### 6:45 – 7:50 · Demo 4: the teacher reviews evidence, not answers

`[Tab 4: /teacher/reviews → open the submission]`

> "The group has submitted. This is the review queue.
>
> Open the submission and the teacher sees the whole story: the committed prediction, the virtual simulation and its provenance, every physical trial, the calculated period, the comparison against theory, and the group's explanation.
>
> Notice the language on the screen: **'Simulated evidence is never presented as a physical measurement.'** We keep those two categories separate on purpose.
>
> The teacher can approve — or return it for correction. If she returns it, the system does **not** edit revision 1. It opens **revision 2**. Revision 1 stays exactly as it was reviewed, pinned to the exact revision number.
>
> That means feedback cannot be gamed. A student cannot change the answer after seeing the teacher's comment and pretend it was always right. The mistake stays visible — because mistakes are part of honest science.
>
> Every decision is written to an audit trail. No AI grades this. The teacher decides."

### 7:50 – 8:35 · Demo 5: the physical kit network

`[Tab 5: /school/equipment → catalogue → a kit passport. Keep it to 40 seconds.]`

> "The digital lab is only half the story. A pendulum on a screen is not a pendulum in your hand.
>
> This is the shared equipment network. Schools browse real kits — pendulum, vernier, electricity, titration — from partner hubs.
>
> Look at this kit passport. Availability is not a green badge someone typed in. It is computed from **inspection status, condition, maintenance blocks and confirmed bookings**. This kit is blocked because its inspection is pending. It cannot be booked until a human inspects it.
>
> The chain is complete: request → approve → prepare → dispatch → receive → use → return → inspect → release. Every handover is tracked.
>
> So the digital lab and the physical lab are one supply chain, not two products."

### 8:35 – 9:35 · Under the hood (make it credible, not boastful)

`[Switch to /docs — the live FastAPI schema. Let them see it is real.]`

> "How is this built?
>
> Frontend: **Next.js 16, React 19, React Three Fiber** — 56 routes, 51 GLB lab assets, offline-first workspace in IndexedDB.
>
> Backend: **FastAPI** with **124 endpoints**, **35 PostgreSQL tables**, and **937 passing tests.**
>
> The scientific engine is deterministic. Theory, RK4 simulation, trial statistics and comparison are separate modules. The tests check that small angles converge to theory within 0.01%, that period scales as √L, and that larger amplitudes always increase the period. We are not animating a number. We are computing it.
>
> The database is PostgreSQL via Supabase, with row-level security enabled on **all 35 tables**. The browser never talks to the database. The service-role key never leaves the server.
>
> And the API is not a mock — this is the live OpenAPI schema."

### 9:35 – 10:50 · Security: five threats, five answers

`[This is the section judges remember. Speak in threats, not features.]`

> "You should ask us how this survives contact with real students. Five threats.
>
> **Threat one: guessing another group's code.** Codes are six characters from a 32-character alphabet — about a billion combinations. Only an HMAC-SHA256 digest with a server-side pepper is stored. Raw codes never touch the database or the logs. Join attempts are limited to 10 per minute; group credentials to 5 per minute.
>
> **Threat two: keeping access after class.** A group credential is not a password. It is a signed, scoped token — HMAC-SHA256, bound to one session, one group and one runner, valid for 12 hours. Revocation is one integer: the session's access epoch. Rotate the codes and every old token dies instantly.
>
> **Threat three: changing evidence after feedback.** Revisions are append-only. Teacher reviews are append-only. Database triggers reject `UPDATE` and `DELETE` on both. The reviewer's decision is pinned to the exact revision number, and the API rejects stale decisions with a 409.
>
> **Threat four: seeing another class's data.** Every teacher route checks ownership. Review access is not implied by ownership — it requires an explicit, scoped grant. Row-level security is on for every table, and there are no client-facing policies: access is backend-mediated only.
>
> **Threat five: replay, duplicates and data loss.** Write operations accept idempotency keys. Offline trials replay with client-chosen trial numbers; the server rejects duplicates, and the client treats that as acknowledged. Nothing is silently lost, and nothing is silently duplicated.
>
> One more, because it matters: the development login bypass is **hard-disabled when `ENVIRONMENT=production`**. It cannot be turned on by a header or a query string.
>
> Security here is not a slide. It is a state machine."

### 10:50 – 11:35 · Impact and business

> "Why does this matter?
>
> **Access:** a school with no lab can run four experiments tomorrow in a browser.
> **Learning:** prediction-first makes students commit before they know. The gap between theory and reality becomes the lesson.
> **Teacher time:** live progress replaces walking between benches; the review queue replaces paper notebooks.
> **Equity:** shared-device mode works on one computer; offline mode works on bad Wi-Fi.
>
> The model is simple. **Classroom is free** for one teacher and one class. **School** is an annual licence for departments. **District** adds rollout and analytics. The equipment network is a per-cluster service — hubs kit the experiments, schools book them, we run the logistics layer.
>
> Our wedge is one curious teacher. Our expansion is the department. Our moat is the evidence trail and the kit network — not the 3D models."

### 11:35 – 12:00 · The close

`[Stop moving. Slow down. Land it.]`

> "Every science syllabus promises a laboratory.
>
> Today, every classroom can run one.
>
> Students predict. They measure. They explain the difference. And the evidence survives.
>
> This is **PRITHVIX** — the virtual science lab for schools.
>
> **Predict. Measure. Prove.**
>
> Thank you. We'll take your questions."

---

## 3. Live demo runbook (the part that decides the demo)

### 3.1 Pre-flight — 10 minutes before judges arrive

| # | Check | Command / action |
|---|---|---|
| 1 | API up | `curl http://127.0.0.1:8000/health` → `healthy` |
| 2 | DB ready | `curl http://127.0.0.1:8000/health/ready` → `database: connected` |
| 3 | Web up | `http://localhost:3000` returns 200 |
| 4 | Teacher session | Sign in once; keep the tab alive |
| 5 | Active investigation | Open `Simple Pendulum — Unit 4 Practical`; confirm 2 groups |
| 6 | Fresh codes | Press **Access codes → Regenerate**, keep the revealed codes panel open |
| 7 | Student tab | Clean tab at `/join`; no old group token |
| 8 | Review queue | Confirm at least one submission exists, or run the student flow once during prep |
| 9 | Shared-device session | Pre-create a second session in **Shared classroom device** mode with 2 groups |
| 10 | Equipment login | Pre-authenticate the school account; open the catalogue |
| 11 | API docs | `http://127.0.0.1:8000/docs` open in a background tab |
| 12 | Fallback | 90-second screen recording of the full loop on the desktop |

### 3.2 Tab order (left to right — never search for a tab on stage)

1. **Landing page** — `http://localhost:3000/`
2. **Physics pendulum** — `/labzones/physics/pendulum`
3. **Teacher dashboard** — `/teacher/dashboard`
4. **Investigation** — `/teacher/investigations/<id>` (codes panel open)
5. **Student join** — `/join`
6. **Live monitor** — `/teacher/investigations/<id>/live`
7. **Shared device** — `/teacher/investigations/<shared-id>/shared-device`
8. **Review queue** — `/teacher/reviews`
9. **Equipment** — `/school/equipment`
10. **API docs** — `http://127.0.0.1:8000/docs`

### 3.3 Exact click path (the 6-minute demo)

**A. Teacher (60s)**
1. `/teacher/dashboard` → point at active investigation + counts.
2. Open the investigation.
3. `Access codes` → `Regenerate` → point at class code + per-group credentials.
4. Say: "shown once, stored as a digest, revocable."
5. Point at the access mode label: student devices vs shared classroom device.
6. Open `Live monitor` → point at stages derived from evidence.

**B. Student (2m 20s)**
1. `/join` → class code → `Continue`.
2. Group credential → `Open our workspace`.
3. Point at the 10-step strip.
4. `Prediction` → enter `2.00` → commit.
5. `Virtual experiment` → run → read the three numbers.
6. Change angle to `45°` → run → point at the growing gap.
7. Moon gravity → `4.94 s`.
8. `Measurements` → record a trial (e.g. time `40.13 s`, 20 oscillations).
9. Point at `Pending sync` / offline badge if available.
10. `Explanation` → type one sentence → save.
11. `Submit` → checklist turns green → submit.

**C. Shared device (60s, optional)**
1. Open the pre-created shared-device session → `Open handover screen`.
2. Activate Group B.
3. Point at the neutral "workspace closed" screen.
4. Lock → say "reads and writes are blocked until unlock."
5. Do **not** linger; this is a 60-second wow, not a second demo.

**D. Teacher review (65s)**
1. `/teacher/reviews` → open the submission.
2. Walk down: prediction → simulation provenance → trials → comparison → explanation → revision.
3. Point at "Simulated evidence is never presented as a physical measurement."
4. Decision: `Returned for correction` (or `Accepted`).
5. Show revision history: revision 1 preserved; revision 2 opened.

**E. Equipment (40s, optional)**
1. `/school/equipment` → catalogue → open a kit passport.
2. Point at `Pending inspection → cannot be booked`.
3. Say the chain: request → approve → prepare → dispatch → receive → return → inspect → release.

### 3.4 If something breaks — say this, don't panic

| Failure | What you say | What you do |
|---|---|---|
| API is down | "This is exactly why the lab is offline-first — the workspace keeps running and queues evidence." | Switch to `/lab` (local fallback computes the same formulas) or the recording. |
| Login fails | "We pre-authenticated the teacher session — let me show you the live state." | Use the already-open tab; never debug login on stage. |
| Codes expired | "Codes are short-lived by design. Let me issue a fresh one." | Regenerate; it takes one click. |
| Network dies | "Watch the sync badge — nothing is lost." | Keep going; the local queue is the demo. |
| DB is down | "The scientific engine is independent of the classroom DB — let me show you the computation." | Use `/labzones/physics/pendulum`; narrate the engine. |
| A page is slow | "The engine is computing, not replaying a video." | Wait 2 seconds, then move on. |

### 3.5 Demo accounts (public demo data only)

| Role | Credentials |
|---|---|
| Teacher (school demo) | `gnaneshmv99+school.demo@gmail.com` · `PrithviDemo!2026` |
| Student | Join with the session code + group credential shown by the teacher |
| Hub operator | Pre-authenticate before stage (demo actor; no mailbox login) |

Never show `.env`, tokens, Supabase keys, or the service-role key on screen.

---

## 4. What is actually built (feature map)

### 4.1 The Lab — 4 live experiments

| Experiment | Subject | What the student actually does | The number that proves it |
|---|---|---|---|
| **Simple Pendulum** | Physics | Predict period → run theory vs RK4 vs trials → compare → explain | Theory 2.0061 s · Simulation 2.0147 s · Measured 2.0067 s · **0.03% error** |
| **Vernier & Micrometer** | Physics | Read calipers/micrometer, correct zero error, measure C and d, regress | Gradient recovers **π = 3.142** · R² = 1.0000 |
| **Solution Calorimetry** | Chemistry | Charge a Dewar, measure adiabatic ΔT, regress ΔT vs moles | **ΔH = −55.84 kJ/mol** · R² = 1.0000 |
| **Bisection Method** | Mathematics | Halve a bracket, record Δx, regress log₂Δx vs k | **C = 0.500** · slope −1.0000 · R² = 1.0000 |

Plus: **51 curated 3D assets** — molecules, glassware, magnets, astronomy dioramas, lab benches — rendered with React Three Fiber.

**Honest boundary:** the pendulum is the only experiment wired end-to-end into the classroom evidence + review pipeline today. Vernier, calorimetry and bisection are live computational labs; they plug into the same experiment-key pipeline next. Say this before a judge finds it.

### 4.2 The Classroom — teacher orchestration

- Teacher-owned classrooms and investigation sessions
- Session lifecycle: draft → active → paused → resumed → closed
- Groups with leaders, members, and four rotating roles: **Experimenter, Recorder, Observer, Explainer**
- Bulk group creation and student distribution
- Short-lived class join codes + per-group credentials
- Two access modes: **student devices** and **shared classroom device**
- Shared-device handover, switch, lock and unlock
- Live progress derived from real evidence
- Class results aggregation
- Review queue, revision history, approve / return / feedback decisions
- Audit events for session, group, credential and review actions

### 4.3 The Evidence — what makes this different

- Prediction committed **before** the trial
- Virtual simulation recorded with **provenance** (simulated ≠ physical)
- Physical trials appended, never overwritten
- Theory vs simulation vs measurement compared side by side
- Explanation required before submission
- Submission checklist enforced server-side
- Revision model: corrections create revision *n+1*; revision *n* is immutable
- Teacher decision pinned to the reviewed revision (stale decisions → 409)
- Append-only database triggers on revisions and reviews

### 4.4 The Kit Network — shared physical labs

- 2 demo hubs, 1 demo school, **11 demo kits** (all flagged as demo data)
- Kit passports: components, condition, safety requirements, operating instructions
- Availability computed from inspection status, condition, maintenance blocks and confirmed bookings
- Booking lifecycle: request → approve/reject/alternative → prepare → dispatch → receive → use → return → inspect → release
- Hub workspace: inventory, booking requests, inspections, maintenance, exceptions
- School workspace: catalogue, kit detail, availability, bookings, issue reporting
- Notifications on state changes

### 4.5 The Platform

- 56 frontend routes
- 124 API endpoints
- 35 PostgreSQL tables, RLS enabled on all 35
- 937 backend tests passing
- Offline-first workspace: IndexedDB mirror + pending-op queue + idempotent replay
- Read-through cache so a dead network never loses the workspace
- Desktop and mobile layouts (verified at 1440 px and 390 px)

---

## 5. Security deep dive (the judges' favourite section)

### 5.1 Threat model

| # | Threat | Control | Where it lives |
|---|---|---|---|
| 1 | Student guesses another group's code | 6 chars from 32-char alphabet (~1.07B); HMAC-SHA256 digest + server pepper; constant-time compare; 5 attempts/min per session | `security/join_codes.py`, `student_access_application.py` |
| 2 | Student keeps access after class | Signed `grp.*` token: session + group + runner + access epoch, 12h TTL; epoch bump revokes every token instantly | `security/group_tokens.py`, `api/dependencies.py` |
| 3 | One group reads another's work | Group-scoped token; no cross-group endpoints; shared-device token additionally requires the workspace to reference that group and be unlocked | `verify_group_token()` |
| 4 | Student edits evidence after feedback | Append-only revisions; append-only reviews; DB triggers reject UPDATE/DELETE; decision pinned to revision; stale → 409 | migrations + `teacher_review_application.py` |
| 5 | Teacher sees another teacher's class | Session ownership checks on every route; review requires an explicit scoped grant, not ownership | `investigation_support.py`, `authorization.py` |
| 6 | Browser reaches the database | RLS on all 35 tables; no client-facing policies; backend-mediated access only; service-role key server-side only | all migrations |
| 7 | Replay / duplicate submissions | `Idempotency-Key` support; offline trials replay with client trial numbers; duplicates acknowledged | `services/idempotency.py`, `features/offline/sync.ts` |
| 8 | Dev bypass leaks to production | Hard-disabled when `ENVIRONMENT=production`; requires explicit server env; constant-time compare | `api/dependencies.py` |
| 9 | Token theft from browser | Access tokens in `sessionStorage`, cleared on tab close; no secrets in `NEXT_PUBLIC_*`; CORS allowlist | `lib/api.ts`, `core/config.py` |
| 10 | Silent privilege escalation | Actor type/identity immutable; session owner immutable; group membership checked at request time | DB triggers + `authorization.py` |

### 5.2 The one-paragraph security answer

> "We assume the student is adversarial and the network is unreliable. So the code is a one-time discovery secret, not a password. The group pass is a signed, scoped, expiring token, not a login. The evidence is append-only, not editable. The reviewer's decision is pinned to a revision, not a snapshot. The database is behind the backend, not in the browser. And every privileged action is checked twice: once in the service policy, once in the database trigger."

### 5.3 What not to claim

- Do **not** claim SOC 2, ISO 27001 or DPDP certification. Say "designed for data minimisation and auditable access."
- Do **not** claim all 35 tables have client-facing RLS policies. They have RLS **enabled** and no client policies — access is backend-mediated.
- Do **not** claim the equipment inventory is real. It is demo-seeded and explicitly flagged `is_demo`.
- Do **not** claim AI grading. The product deliberately keeps the teacher as the decision-maker.

---

## 6. The science is real (backup for the technical judge)

### 6.1 Pendulum

| Check | Result |
|---|---|
| Theory | `T = 2π√(L/g)` → 2.0060667 s at L = 1 m, g = 9.81 |
| Simulation | RK4 on `θ″ = −(g/L)·sin θ`, dt = 0.001 s → 2.0146939 s at 15° |
| Difference | +0.43% — the finite-amplitude correction, not an error |
| Measured | 2.0066667 s from trials → 0.030% error vs theory |
| Frequency | 0.4985 Hz |
| Std dev | 0.01528 s |
| 30° check | Simulation 1.4432 s vs theory 1.4185 s → +1.74%, as predicted |
| 45° check | Simulation 2.0863 s vs theory 2.0061 s → +4.0% |
| Moon (g = 1.62) | Theory 4.9365 s |
| √L scaling | 4 m gives exactly 2× the 1 m period |
| Small angle | 0.5° simulation converges to theory within 0.01% |

**Killer line:** "Change any input and every number updates — including the error. Nothing is hard-coded."

### 6.2 Vernier / micrometer

- Least count 0.02 mm; zero-error correction is live.
- Measure C and d across a series; regress C = πd.
- Gradient recovers π = 3.142 within 0.013%; R² = 1.0000.

### 6.3 Calorimetry

- `C_eff = m_soln·c_p + C_cal`; ΔT = n·|ΔH|/C_eff.
- Regress ΔT vs n; ΔH = −C_eff · slope.
- Recovers **−55.84 kJ/mol**, the CIPM reference value; R² = 1.0000.

### 6.4 Bisection

- f(x) = x³ − x − 2 on [1, 2]; Bolzano sign check.
- Δx_k = 1/2^k; log₂Δx = −k exactly.
- OLS recovers slope −1.0000 and C = 2^slope = 0.500 — one binary bit per iteration.

---

## 7. Impact and business model

### 7.1 Impact

| Dimension | Before | With PRITHVIX |
|---|---|---|
| Access | Lab is a building; equipment is a budget line | Four experiments in a browser; physical kits when needed |
| Learning | Memorise the formula; never see it fail | Predict → measure → explain the gap |
| Teacher time | Walk between benches; grade paper notebooks | Live progress + evidence review queue |
| Equity | One lab, many students; one computer, many groups | Shared-device mode + offline-first workspace |
| Accountability | Group work hides who did what | Four roles + committed predictions + revisions |

### 7.2 Business

| Plan | Who | Price |
|---|---|---|
| **Classroom** | One teacher, one class | Free forever |
| **School** | Department / whole school | Custom, per school / year |
| **District** | District rollout + analytics | Custom, per district / year |
| **Kit network** | Hub + member schools | Per cluster / service |

**Wedge → expansion → moat:** one teacher → department → district. The moat is the evidence trail and the kit logistics, not the 3D art.

### 7.3 What we would measure next

- Experiment completion rate (prediction → submission)
- Prediction revision rate after evidence (does the student change their model?)
- Quality of the explanation (teacher rubric, not AI)
- Teacher review time per group
- Kit utilisation and turnaround time

---

## 7.5 Competitive landscape — the 60-second answer

> Full competitor cards, the feature matrix, sources and the six hardest challenges are in **`COMPETITIVE_LANDSCAPE.md`**. Keep this beat in your head.

**The market in one line:** the lab-content market is crowded; the lab-accountability market is empty.

| Category | Examples | What they solve | What they miss |
|---|---|---|---|
| Free simulation libraries | PhET, OpenSTEMLab, ChemCollective | Great simulations, theory, sample reports | No classroom, groups, evidence, review or kits |
| Curriculum virtual labs | Labster, PraxiLabs, Gizmos, Pivot | Course-aligned labs, LMS, auto-grading | Higher-ed/seat pricing, no physical kit network, no immutable evidence model |
| India digital-lab initiatives | Virtual Labs, OLabs, DIKSHA, ATL | Access and local curriculum content | Content distribution, not classroom accountability |
| Classroom/LMS | Google Classroom, Canvas, Teams | Assignments, rosters, grades | Does not run the experiment or capture evidence |
| Physical suppliers | Lab vendors, kit libraries | Apparatus | No digital workflow or inspection-gated availability |

**The positioning statement:**

> **PhET is the library. Labster is the course. Google Classroom is the binder. PRITHVIX is the lab.**
>
> We are not a better simulation. We are the missing layer between a simulation and a school.

**The honest answer to "aren't you just OpenSTEMLab?"**

> "We used OpenSTEMLab as a design benchmark for the lab surface — their layout and method writing are excellent. But a benchmark is not a business. OpenSTEMLab gives one student one simulation and a sample report. We give a teacher a live class, scoped group codes, roles, shared-device handover, immutable trials, revision-pinned review and a physical kit chain. We built the system around the page."

**The honest answer to "Labster has 300 labs, you have four":**

> "Correct. We are not competing on content breadth yet. Labster is higher-ed courseware at $5,000+ a year, built around auto-graded simulations. We are building the K-12 lab operating system: groups, shared devices, evidence, review and physical kits. Four labs proves the loop; the platform is built to add more."

**The moat:** not the 3D. The append-only evidence model, the classroom access state machine, and the physical kit logistics network. Content libraries can copy a screen; they cannot easily retrofit immutability and a supply chain.

---

## 8. Judge Q&A — 25 questions, crisp answers

| # | Question | Answer |
|---|---|---|
| 1 | "Is this just a simulation?" | No. A simulation shows a result. PRITHVIX makes the student commit a prediction, run a virtual experiment, record physical trials, compare, explain, and submit evidence a teacher can audit. The simulation is one step, not the product. |
| 2 | "Why won't students cheat?" | Predictions are committed before trials. Trials are append-only. Corrections create revisions. The teacher's decision is pinned to a revision. And the group has four named roles. Cheating is possible in any system; here it leaves a trail. |
| 3 | "Is the physics real or animated?" | Real. Theory, RK4 integration, statistics and comparison are separate modules. Change length, angle or gravity and every number updates. 937 tests include convergence, √L scaling and the large-angle correction. |
| 4 | "What happens if the internet dies?" | The workspace is offline-first: IndexedDB mirror + pending-op queue. The student keeps working; evidence replays safely when the network returns. The API also has a local fallback on the standalone lab page. |
| 5 | "How is this different from PhET, OpenSTEMLab or Labster?" | All three are good at the lab content: PhET is a free simulation library, OpenSTEMLab is an 895-experiment free library, Labster is higher-ed courseware at $5k+/year. None runs the classroom around the lab — committed predictions, group-scoped evidence, immutable revisions, shared-device handover, teacher review, physical kits. We used OpenSTEMLab as a design benchmark; we built the system around the page. See `COMPETITIVE_LANDSCAPE.md`. |
| 6 | "How do you make money?" | Free classroom plan; annual school and district licences; per-cluster kit-network service. The free teacher is the wedge. |
| 7 | "Can this scale?" | Stateless FastAPI + PostgreSQL + RLS; all state in the DB; the scientific engine is pure computation. The architecture is horizontally scalable; the tests are the regression net. |
| 8 | "How do you protect student data?" | Data minimisation: display name, group, evidence. Scoped tokens instead of broad sessions. No raw codes stored. RLS on every table. Audit events. No service-role key in the browser. |
| 9 | "Why no AI grading?" | Because the teacher is accountable for the grade. AI can help a teacher later, but it must never be the decision-maker on evidence. We made that a product principle, not an omission. |
| 10 | "Does it work on a phone?" | Yes. The join flow and workspace are responsive; verified at 390 px. The 3D lab is desktop-first but degrades gracefully. |
| 11 | "What does a teacher need?" | One laptop and a browser. Open a session, put the code on the board, create groups, review submissions. No install, no server, no IT project. |
| 12 | "Is it curriculum-aligned?" | Grades 6–12, Physics/Chemistry/Mathematics. The pendulum, vernier, calorimetry and bisection labs map to standard practicals; the method and theory sections carry the derivation. |
| 13 | "How do you add experiments?" | The platform is experiment-key driven: a new lab implements the same evidence contract (prediction, simulation, trials, explanation, review) and plugs into the existing session/group/review pipeline. |
| 14 | "What hardware do you need?" | None for the digital lab. Optional physical kits for the hands-on part; the kit network handles logistics. |
| 15 | "What is not built yet?" | Three of the four labs are not yet wired into the evidence/review pipeline. The equipment inventory is demo-seeded. There is no native mobile app. Say it plainly. |
| 16 | "How do you stop one group seeing another's work?" | Group-scoped tokens, no cross-group endpoints, and the shared-device workspace is bound to the active group and can be locked. |
| 17 | "How do late joiners or group changes work?" | The teacher adds/removes members, moves students between groups, and rotates roles. The group owns the experiment, not the individual device. |
| 18 | "Why group roles?" | Because real lab work is collaborative and assessable. Experimenter, Recorder, Observer, Explainer gives every student a job and the teacher a basis for questioning. |
| 19 | "How does grading work?" | The teacher reviews the full evidence bundle and records a decision with feedback. The decision is pinned to the revision; the queue and history are per teacher. |
| 20 | "What happens when work is returned?" | The experiment returns to in-progress and a new revision opens. Revision 1 is preserved exactly as reviewed. The student resubmits against revision 2. |
| 21 | "What happens when the session closes?" | The evidence is preserved; group passes stop working; the teacher can still read and review. The session is the boundary for student access. |
| 22 | "Why 3D at all?" | Spatial apparatus builds intuition and engagement, and the models are curated, not generated. But 3D is not required for the evidence loop — the computation works without it. |
| 23 | "What is the latency?" | The scientific engine is pure computation on the server (milliseconds); the workspace is local-first, so interaction does not wait on the network. |
| 24 | "How do you handle privacy/compliance?" | Data minimisation, scoped access, RLS, audit events, no raw codes, server-only secrets. We are designed for compliance; we do not claim a certification we have not earned. |
| 25 | "What is the one thing you want us to remember?" | **The evidence trail.** Anyone can draw a pendulum. We make the student predict, measure, explain the difference, and leave proof that cannot be rewritten. |

---

## 9. Honest boundaries (say these before the judges do)

1. **One lab is end-to-end.** The pendulum is wired into the full classroom/evidence/review flow. Vernier, calorimetry and bisection are live labs but not yet in that pipeline.
2. **Equipment data is demo.** 11 kits, 2 hubs, 1 school — all flagged `is_demo`. The workflow is real; the inventory is seeded.
3. **Shared device is teacher-mediated.** The teacher activates and hands over; it is not an unattended kiosk OS.
4. **No AI grading.** Deliberate. The teacher decides.
5. **Offline replay is best-effort.** The queue is durable in the browser and idempotent on the server, but a cleared browser profile clears the queue.
6. **Lint is not clean right now.** 937 backend tests pass; the frontend builds and runs, but the lint baseline has open errors. Do not claim "zero lint errors" on stage.

---

## 10. If you only have 7 minutes

| Time | Segment |
|---|---|
| 0:00–0:30 | Hook + problem |
| 0:30–1:00 | Three layers / three kinds of sharing |
| 1:00–1:40 | Teacher opens session, codes, groups |
| 1:40–3:40 | Student prediction → three numbers → 45° gap → trial → submit |
| 3:40–4:30 | Teacher review + revision immutability |
| 4:30–5:20 | Security: five threats, five answers |
| 5:20–6:10 | Kit network (40s) + numbers (937 tests, 124 endpoints, 35 tables) |
| 6:10–7:00 | Impact + close |

**Cut first:** equipment network, 3D model tour, offline demo.
**Never cut:** the three numbers (theory/simulation/measured), the 45° gap, the revision immutability, and the security section.

---

## 11. If you only have 3 minutes (elevator / finalist lightning round)

> "Every science syllabus promises a lab; most classrooms deliver a diagram. PRITHVIX is the lab workflow in a browser: students predict, simulate, measure, compare and explain — and every step becomes evidence a teacher can audit.
>
> Here is the proof. A 1-metre pendulum: theory says 2.0061 seconds, our RK4 simulation says 2.0147, the group measured 2.0067 — a 0.03% error. At 45 degrees the simulation is 4% slower than theory. That gap is the lesson, not a bug.
>
> Around that experiment we built the classroom: teacher-owned sessions, per-group scoped credentials, a shared-device mode for schools with one computer, and a review flow where corrections create new revisions instead of rewriting history.
>
> And because a screen is not a pendulum, we built a shared kit network that moves real apparatus between hubs and schools, with availability computed from inspections and bookings.
>
> 4 live labs. 3 subjects. 124 endpoints. 35 tables. 937 passing tests. Row-level security everywhere, HMAC-scoped passes, append-only evidence.
>
> PRITHVIX. Predict. Measure. Prove."

---

## 12. Closing lines (pick one, memorise it)

**The evidence close:**
> "Anyone can show a student a pendulum. We make the student show us their thinking — and we keep the proof."

**The access close:**
> "The lab was never the building. The lab was the method. We put the method in every classroom."

**The trust close:**
> "In science, the result is only as good as the evidence. In education, the learning is only as good as the evidence. We built both."

**The short close:**
> "Every syllabus promises a lab. Today, every classroom can run one. PRITHVIX — predict, measure, prove."

---

## 13. Final stage checklist

- [ ] Backend on `:8000`, web on `:3000`, DB ready
- [ ] Teacher signed in; codes regenerated; codes panel visible
- [ ] Student tab clean at `/join`
- [ ] One submitted attempt in the review queue
- [ ] Shared-device session pre-created (optional)
- [ ] School equipment tab pre-authenticated (optional)
- [ ] API docs tab open
- [ ] Screen recording fallback on the desktop
- [ ] Phone hotspot ready
- [ ] Notifications off; browser zoom at 100%; one window, tabs in order
- [ ] Say the three numbers out loud once before entering: **2.0061 · 2.0147 · 2.0067**
- [ ] Say the close out loud once: **"Predict. Measure. Prove."**

---

*Pitch pack prepared for PRITHVIX Round 2 final evaluation. All numbers verified against the running system on 18 Nov 2026; 937 backend tests passing.*
