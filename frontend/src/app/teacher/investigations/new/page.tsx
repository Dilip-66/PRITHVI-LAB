"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  listClassrooms,
  listInvestigationSessions,
  createInvestigationSession,
  ApiError,
  type ClassroomView,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

const STEPS = ["Classroom", "Experiment", "Groups", "Setup", "Review", "Create"] as const;

const EXPERIMENTS = [
  {
    key: "simple-pendulum",
    title: "Simple Pendulum",
    subject: "Physics",
    grade: "Classes 8–10",
    version: "1.0.0",
    duration: "35–45 min",
    objectives: [
      "Measure the period of a simple pendulum",
      "Relate period to length and gravity",
      "Compare theory, simulation and physical measurement",
    ],
    materials: [
      "Retort stand with clamp",
      "Light string (about 1 m)",
      "Metal bob or a stone tied in a cloth",
      "Stopwatch or phone timer",
      "Metre scale",
    ],
    alternatives: ["A bunch of keys tied with string works as a bob", "Any rigid support works as a retort stand substitute"],
    safety: [
      "Keep the swing amplitude small (below 15°)",
      "No one should stand in the swing path",
      "Secure the clamp firmly before releasing the bob",
    ],
  },
  {
    key: "vernier-micrometer",
    title: "Vernier Caliper",
    subject: "Physics",
    grade: "Classes 8–10",
    version: "1.0.0",
    duration: "30–40 min",
    objectives: [
      "Read the main scale and the coinciding vernier division",
      "Determine the least count from the scale specification",
      "Correct readings for positive or negative zero error",
    ],
    materials: [
      "Vernier caliper (0.02 mm)",
      "Cylindrical specimen",
      "Lens paper",
      "Notebook",
    ],
    alternatives: ["Any caliper with a stated least count works"],
    safety: [
      "Close the jaws gently — never force the slide",
      "Handle the specimen so it does not roll off the bench",
    ],
  },
  {
    key: "micrometer",
    title: "Micrometer Screw Gauge",
    subject: "Physics",
    grade: "Classes 8–10",
    version: "1.0.0",
    duration: "30–40 min",
    objectives: [
      "Read the sleeve scale and the thimble division",
      "Determine the least count from pitch and thimble divisions",
      "Correct readings for positive or negative zero error",
    ],
    materials: [
      "Micrometer screw gauge (0.01 mm)",
      "Thin specimen or sheet",
      "Lens paper",
      "Notebook",
    ],
    alternatives: ["Any micrometer with a stated pitch and thimble divisions works"],
    safety: [
      "Use the ratchet — never overtighten the thimble",
      "Clean the anvil faces before closing",
    ],
  },
  {
    key: "solution-calorimetry-neutralization",
    title: "Solution Calorimetry",
    subject: "Chemistry",
    grade: "Classes 9–10",
    version: "1.0.0",
    duration: "40–50 min",
    objectives: [
      "Record initial and final temperatures of a neutralization",
      "Determine the limiting reagent from concentrations and volumes",
      "Calculate the heat of reaction and the molar enthalpy of neutralization",
    ],
    materials: [
      "Vacuum-insulated (Dewar) calorimeter with lid",
      "Thermometer (0.1 °C or better) or thermistor probe",
      "Measuring cylinders (50 mL and 100 mL)",
      "1.0 M hydrochloric acid and 1.0 M sodium hydroxide",
      "Stirrer or glass rod",
      "Balance for the solution mass",
    ],
    alternatives: [
      "A polystyrene-cup calorimeter with a lid works for the same heat balance",
      "Any strong acid/base pair with stated concentrations works; record the actual values",
    ],
    safety: [
      "Wear goggles and gloves — both solutions are corrosive",
      "Add base to acid slowly and stir; avoid splashing",
      "Handle hot/cold glassware with care and keep the lid on between readings",
    ],
  },
  {
    key: "bisection-method-root-convergence",
    title: "Bisection Method",
    subject: "Mathematics",
    grade: "Classes 9–10",
    version: "1.0.0",
    duration: "30–40 min",
    objectives: [
      "Bracket a root using a sign change in f(x)",
      "Apply the Bisection Method step by step",
      "Interpret convergence, residual and interval width",
    ],
    materials: [
      "Function f(x) to investigate",
      "Calculator / computation workspace",
      "Graph or sign table (optional)",
    ],
    alternatives: ["Any continuous function with a sign-change interval works"],
    safety: [
      "No physical safety hazards; verify inputs before running calculations",
      "Use the supported function syntax only (no code execution)",
    ],
  },
] as const;

type ExperimentOption = (typeof EXPERIMENTS)[number];


type GroupMode = "reuse" | "fresh" | "none";
type AccessMode = "shared_device" | "student_devices";

function InvestigationWizard() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [step, setStep] = useState(0);
  const [classrooms, setClassrooms] = useState<ClassroomView[] | null>(null);
  const [latestGroupCount, setLatestGroupCount] = useState<number | null>(null);
  const [selectedClassroom, setSelectedClassroom] = useState<string>(searchParams.get("classroom") ?? "");
  const [groupMode, setGroupMode] = useState<GroupMode>("reuse");
  const [freshGroupCount, setFreshGroupCount] = useState(3);
  const [freshGroupNames, setFreshGroupNames] = useState("");
  const [title, setTitle] = useState("Simple Pendulum — Investigation");
  const [experimentKey, setExperimentKey] = useState<string>("simple-pendulum");
  const experiment = (EXPERIMENTS.find((item) => item.key === experimentKey) ?? EXPERIMENTS[0]) as ExperimentOption;
  const [accessMode, setAccessMode] = useState<AccessMode>("shared_device");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listClassrooms()
      .then(setClassrooms)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load your classrooms."));
  }, []);

  useEffect(() => {
    if (!selectedClassroom) {
      setLatestGroupCount(null);
      return;
    }
    listInvestigationSessions(selectedClassroom)
      .then((sessions) => setLatestGroupCount(sessions[0]?.group_count ?? null))
      .catch(() => setLatestGroupCount(null));
  }, [selectedClassroom]);

  const resolvedGroups: string[] | null = useMemo(() => {
    if (groupMode === "reuse") return null;
    if (groupMode === "none") return [];
    const manual = freshGroupNames.split("\n").map((name) => name.trim()).filter(Boolean);
    if (manual.length > 0) return manual;
    return Array.from({ length: freshGroupCount }, (_, index) => `Group ${index + 1}`);
  }, [groupMode, freshGroupCount, freshGroupNames]);

  const classroom = classrooms?.find((item) => item.classroom_id === selectedClassroom) ?? null;

  const canAdvance =
    (step === 0 && Boolean(selectedClassroom)) ||
    step === 1 ||
    (step === 2 && (groupMode === "reuse" ? true : resolvedGroups !== null)) ||
    (step === 3 && title.trim().length > 0) ||
    step === 4;

  const handleCreate = async () => {
    setBusy(true);
    setError(null);
    try {
      const session = await createInvestigationSession({
        classroom_id: selectedClassroom,
        title: title.trim(),
        access_mode: accessMode,
        experiment_key: experiment.key,
        experiment_version: experiment.version,
        groups: resolvedGroups ?? undefined,
      });
      router.push(`/teacher/investigations/${session.session_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the investigation.");
      setBusy(false);
    }
  };

  if (error && !classrooms) {
    return <ErrorState title="Could not load your classrooms" message={error} onRetry={() => window.location.reload()} />;
  }

  return (
    <div className="t-content" style={{ maxWidth: 860 }}>
      <Link href="/teacher/investigations" className="t-help" style={{ textDecoration: "none" }}>← All investigations</Link>
      <span className="subject-pill" style={{ marginTop: 12 }}>New investigation</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
        SET UP THE <span className="accent">INVESTIGATION</span>
      </h1>

      {/* Stepper */}
      <ol className="t-steps" aria-label="Wizard steps" style={{ marginTop: 16 }}>
        {STEPS.map((label, index) => (
          <li key={label} className={`t-step${index < step ? " t-step--done" : ""}${index === step ? " t-step--current" : ""}`} aria-current={index === step ? "step" : undefined}>
            <span className="t-step-num">{index < step ? "✓" : index + 1}</span>
            {label}
          </li>
        ))}
      </ol>

      {/* STEP 1 — classroom */}
      {step === 0 && (
        <section aria-labelledby="step-classroom">
          <h2 id="step-classroom" className="t-section-title">Which classroom is running this?</h2>
          {!classrooms ? (
            <LoadingState label="Loading your classrooms…" />
          ) : classrooms.length === 0 ? (
            <EmptyState
              title="No classrooms yet"
              sub="Every investigation belongs to a classroom. Create one first."
              action={<Link className="t-btn" href="/teacher/classrooms/new">Create a classroom</Link>}
            />
          ) : (
            <div className="t-grid-2" style={{ marginTop: 12 }}>
              {classrooms.map((room) => (
                <label key={room.classroom_id} className={`t-card${selectedClassroom === room.classroom_id ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
                  <input
                    type="radio"
                    name="classroom"
                    className="sr-only"
                    checked={selectedClassroom === room.classroom_id}
                    onChange={() => setSelectedClassroom(room.classroom_id)}
                  />
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                    <span className="t-side-kicker" style={{ borderColor: "var(--ink)", color: "var(--ink)" }}>Grade {room.grade_level}</span>
                    <span className="t-help">{room.academic_year}</span>
                  </div>
                  <div className="t-card-title">{room.name}</div>
                  <div className="t-chip-row"><span className="t-chip">{room.session_count} investigations</span><span className="t-chip">{room.group_count} groups so far</span></div>
                </label>
              ))}
            </div>
          )}
        </section>
      )}

      {/* STEP 2 — experiment */}
      {step === 1 && (
        <section aria-labelledby="step-experiment">
          <h2 id="step-experiment" className="t-section-title">Choose the experiment</h2>
          <div className="t-grid-3" style={{ marginTop: 12 }}>
            {EXPERIMENTS.map((option) => (
              <label key={option.key} className={`t-card${experimentKey === option.key ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
                <input
                  type="radio"
                  name="experiment"
                  className="sr-only"
                  checked={experimentKey === option.key}
                  onChange={() => {
                    setExperimentKey(option.key);
                    setTitle(`${option.title} — Investigation`);
                  }}
                />
                <span className="t-side-kicker" style={{ borderColor: "var(--ink)", color: "var(--ink)", alignSelf: "flex-start" }}>{option.subject}</span>
                <span className="t-card-title">{option.title}</span>
                <span className="t-card-sub">{option.grade} · {option.duration} · v{option.version}</span>
              </label>
            ))}
          </div>

          <div className="t-card t-card--active" style={{ marginTop: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
              <div>
                <h3 className="t-card-title">{experiment.title}</h3>
                <p className="t-card-sub" style={{ margin: 0 }}>{experiment.subject} · {experiment.grade} · {experiment.duration} · experiment v{experiment.version}</p>
              </div>
              <span className="exp-badge exp-badge--live">Live now</span>
            </div>
            <div className="t-grid-2" style={{ marginTop: 4 }}>
              <div>
                <div className="t-label">Learning objectives</div>
                <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13, lineHeight: 1.6 }}>
                  {experiment.objectives.map((item) => <li key={item}>{item}</li>)}
                </ul>
                <div className="t-label" style={{ marginTop: 10 }}>Materials</div>
                <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13, lineHeight: 1.6 }}>
                  {experiment.materials.map((item) => <li key={item}>{item}</li>)}
                </ul>
                <div className="t-help" style={{ marginTop: 8 }}>Approved alternatives: {experiment.alternatives.join("; ")}.</div>
              </div>
              <div>
                <div className="t-label">Safety</div>
                <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 13, lineHeight: 1.6 }}>
                  {experiment.safety.map((item) => <li key={item}>{item}</li>)}
                </ul>
                <div className="lab-banner lab-banner--info" style={{ marginTop: 12, marginBottom: 0 }}>
                  Measurements are recorded by each group on the bench. Teacher supervision required.
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* STEP 3 — groups */}
      {step === 2 && (
        <section aria-labelledby="step-groups">
          <h2 id="step-groups" className="t-section-title">Who works together?</h2>
          <div className="t-grid-3" style={{ marginTop: 12 }}>
            <label className={`t-card${groupMode === "reuse" ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
              <input type="radio" name="group-mode" className="sr-only" checked={groupMode === "reuse"} onChange={() => setGroupMode("reuse")} />
              <span className="t-card-title" style={{ fontSize: 17 }}>Reuse the class groups</span>
              <span className="t-card-sub">
                {latestGroupCount === null
                  ? "First run in this classroom: three starter groups (Group 1–3) are created automatically — rename or adjust anytime."
                  : `Clone the ${latestGroupCount} group${latestGroupCount === 1 ? "" : "s"} and memberships from the latest investigation in this classroom.`}
              </span>
            </label>

            <label className={`t-card${groupMode === "fresh" ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
              <input type="radio" name="group-mode" className="sr-only" checked={groupMode === "fresh"} onChange={() => setGroupMode("fresh")} />
              <span className="t-card-title" style={{ fontSize: 17 }}>Create fresh groups</span>
              <span className="t-card-sub">Auto-generate “Group 1…N”, or type your own names below (one per line).</span>
            </label>

            <label className={`t-card${groupMode === "none" ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
              <input type="radio" name="group-mode" className="sr-only" checked={groupMode === "none"} onChange={() => setGroupMode("none")} />
              <span className="t-card-title" style={{ fontSize: 17 }}>Set up groups later</span>
              <span className="t-card-sub">Create the investigation now and add groups on the next screen.</span>
            </label>
          </div>

          {groupMode === "fresh" && (
            <div className="t-card" style={{ marginTop: 14 }}>
              <div className="t-grid-2" style={{ gap: 12 }}>
                <div className="t-field" style={{ marginBottom: 0 }}>
                  <label className="t-label" htmlFor="fresh-count">Number of groups</label>
                  <input id="fresh-count" type="number" min={1} max={40} className="t-input" value={freshGroupCount} onChange={(event) => setFreshGroupCount(Math.max(1, Math.min(40, Number(event.target.value) || 1)))} />
                </div>
                <div className="t-field" style={{ marginBottom: 0 }}>
                  <label className="t-label" htmlFor="fresh-names">Or type names — one per line</label>
                  <textarea id="fresh-names" className="t-textarea" style={{ minHeight: 72 }} placeholder={"Gravity Squad\nSwing Kings\nTime Keepers"} value={freshGroupNames} onChange={(event) => setFreshGroupNames(event.target.value)} />
                </div>
              </div>
            </div>
          )}
        </section>
      )}

      {/* STEP 4 — setup */}
      {step === 3 && (
        <section aria-labelledby="step-setup">
          <h2 id="step-setup" className="t-section-title">Session setup</h2>
          <div className="t-field" style={{ marginTop: 12 }}>
            <label className="t-label" htmlFor="investigation-title">Investigation title *</label>
            <input id="investigation-title" className="t-input" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Simple Pendulum — Term 1" />
          </div>

          <div className="t-label" style={{ marginBottom: 8 }}>Access mode</div>
          <div className="t-grid-2">
            <label className={`t-card${accessMode === "shared_device" ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
              <input type="radio" name="access-mode" className="sr-only" checked={accessMode === "shared_device"} onChange={() => setAccessMode("shared_device")} />
              <span className="t-card-title" style={{ fontSize: 18 }}>One shared classroom device</span>
              <span className="t-card-sub">Your device, passed group to group. You activate each group’s workspace; their evidence stays isolated, and nothing is lost when you switch.</span>
            </label>
            <label className={`t-card${accessMode === "student_devices" ? " t-card--active" : ""}`} style={{ cursor: "pointer" }}>
              <input type="radio" name="access-mode" className="sr-only" checked={accessMode === "student_devices"} onChange={() => setAccessMode("student_devices")} />
              <span className="t-card-title" style={{ fontSize: 18 }}>Students’ own devices</span>
              <span className="t-card-sub">You start the session, show the code, and each group joins from a phone or tablet with their group credential. Best for BYOD classrooms.</span>
            </label>
          </div>
          <p className="t-help" style={{ marginTop: 10 }}>
            You can rotate group roles (Experimenter, Recorder, Observer, Explainer) any time after creation from the Groups screen.
          </p>
        </section>
      )}

      {/* STEP 5 — review */}
      {step === 4 && (
        <section aria-labelledby="step-review">
          <h2 id="step-review" className="t-section-title">Check everything</h2>
          <div className="t-card" style={{ marginTop: 12 }}>
            <dl style={{ display: "grid", gridTemplateColumns: "minmax(140px, 200px) 1fr", rowGap: 10, columnGap: 18, margin: 0, fontSize: 14 }}>
              <dt className="t-label" style={{ margin: 0 }}>Classroom</dt>
              <dd style={{ margin: 0, fontWeight: 700 }}>{classroom ? `${classroom.name} (Grade ${classroom.grade_level}, ${classroom.academic_year})` : "—"}</dd>
              <dt className="t-label" style={{ margin: 0 }}>Experiment</dt>
              <dd style={{ margin: 0 }}>{experiment.title} · v{experiment.version}</dd>
              <dt className="t-label" style={{ margin: 0 }}>Groups</dt>
              <dd style={{ margin: 0 }}>
                {groupMode === "reuse"
                  ? latestGroupCount === null
                    ? "Fresh named groups will be created (first run)"
                    : `Reused from the latest investigation (${latestGroupCount} groups)`
                  : groupMode === "none"
                    ? "None yet — you will add them after creating the session"
                    : resolvedGroups?.join(", ")}
              </dd>
              <dt className="t-label" style={{ margin: 0 }}>Title</dt>
              <dd style={{ margin: 0 }}>{title}</dd>
              <dt className="t-label" style={{ margin: 0 }}>Access mode</dt>
              <dd style={{ margin: 0 }}>{accessMode === "shared_device" ? "Shared classroom device" : "Student-owned devices"}</dd>
              <dt className="t-label" style={{ margin: 0 }}>Materials</dt>
              <dd style={{ margin: 0 }}>{experiment.materials.slice(0, 3).join(", ")}…</dd>
              <dt className="t-label" style={{ margin: 0 }}>Safety</dt>
              <dd style={{ margin: 0 }}>{experiment.safety[0]}</dd>
            </dl>
          </div>
          <p className="t-help" style={{ marginTop: 10 }}>
            The investigation is created in <strong>DRAFT</strong> — you can add or rename groups before students start.
          </p>
        </section>
      )}

      {/* STEP 6 — create */}
      {step === 5 && (
        <section aria-labelledby="step-create" style={{ textAlign: "center", padding: "28px 0" }}>
          <h2 id="step-create" className="t-section-title">Ready when you are</h2>
          <p className="t-help" style={{ maxWidth: "52ch", margin: "10px auto 18px" }}>
            Creating “{title}” in {classroom?.name ?? "your classroom"}. You’ll land on the session screen where you can
            add students, start the investigation, and unlock each group’s workspace.
          </p>
          {error ? (
            <div className="t-error" role="alert" style={{ marginBottom: 12 }}>
              <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
            </div>
          ) : null}
          <button type="button" className="t-btn" style={{ fontSize: 17, padding: "14px 30px" }} disabled={busy} onClick={handleCreate}>
            {busy ? "Creating…" : "Create investigation"}
          </button>
        </section>
      )}

      {/* Nav buttons */}
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 22, gap: 12 }}>
        {step > 0 ? (
          <button type="button" className="t-btn t-btn--ghost" onClick={() => setStep((value) => Math.max(0, value - 1))}>← Back</button>
        ) : <span />}
        {step < STEPS.length - 1 ? (
          <button type="button" className="t-btn" disabled={!canAdvance} onClick={() => setStep((value) => Math.min(STEPS.length - 1, value + 1))}>
            Continue →
          </button>
        ) : null}
      </div>
    </div>
  );
}

export default function NewInvestigationPage() {
  return (
    <Suspense fallback={<div className="t-content"><LoadingState label="Loading wizard…" /></div>}>
      <InvestigationWizard />
    </Suspense>
  );
}
