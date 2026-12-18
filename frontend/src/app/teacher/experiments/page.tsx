import Link from "next/link";

const EXPERIMENTS = [
  {
    key: "simple-pendulum",
    title: "Simple Pendulum",
    subject: "Physics",
    grade: "Classes 8–10",
    duration: "35–45 min",
    version: "1.0.0",
    description:
      "Predict the period, run the virtual pendulum, then time 20 oscillations for real trials. Theory, simulation and physical evidence stay separate — always.",
    materials: ["Retort stand & clamp", "String (1 m)", "Metal bob / stone in a cloth", "Stopwatch", "Metre scale"],
    objectives: ["Measure the period of a pendulum", "Compare theory, simulation and measurement", "Draw an evidence-based conclusion"],
    status: "live" as const,
  },
  {
    key: "vernier-micrometer",
    title: "Vernier & Micrometer Metrology",
    subject: "Physics",
    grade: "Classes 8–10",
    duration: "40 min",
    version: "1.0.0",
    description:
      "Determine π from C = πd with virtual precision instruments: vernier calipers, micrometer gauge and a zero-error explorer. Least counts, orthologous diameter readings, ribbon circumference and a regression notebook.",
    objectives: [
      "Read a vernier caliper and micrometer screw gauge correctly",
      "Determine least count and zero error",
      "Derive π from a diameter–circumference fit",
    ],
    status: "live" as const,
  },
  {
    key: "solution-calorimetry-neutralization",
    title: "Enthalpy of Neutralization",
    subject: "Chemistry",
    grade: "Classes 9–12",
    duration: "45 min",
    version: "1.0.0",
    description:
      "Determine the molar enthalpy of acid–base neutralization in a constant-pressure solution calorimeter. Virtual Dewar apparatus, thermal equilibration, Regnault-Pfaundler extrapolation and OLS regression from your own data.",
    objectives: [
      "Calibrate a solution calorimeter and determine C_eff",
      "Apply the Regnault-Pfaundler heat-loss extrapolation",
      "Extract ΔH_neut from a least-squares regression of ΔT vs n",
    ],
    status: "live" as const,
  },
  {
    key: "bisection-method-root-convergence",
    title: "Bisection Method & Convergence",
    subject: "Mathematics",
    grade: "Classes 9–12",
    duration: "40 min",
    version: "1.0.0",
    description:
      "Find the root of x³ − x − 2 by deterministic interval halving. Compute Δxₖ step by step, regress log₂Δx against k and verify the asymptotic error constant C = 0.500 — exact IEEE 754 arithmetic, no hand-waving.",
    objectives: [
      "Verify Bolzano's condition for a bracketing interval",
      "Apply interval halving and tab bracket widths",
      "Extract asymptotic error constant C via OLS regression",
    ],
    status: "live" as const,
  },
  {
    key: "acid-base",
    title: "Acid–Base Titration",
    subject: "Chemistry",
    grade: "Classes 9–10",
    duration: "45 min",
    version: "planned",
    description: "Neutralize a known base with an unknown acid and find the equivalence point.",
    materials: [],
    objectives: [],
    status: "planned" as const,
  },
  {
    key: "ohms-law",
    title: "Ohm's Law",
    subject: "Physics",
    grade: "Classes 8–10",
    duration: "30 min",
    version: "planned",
    description: "Measure voltage and current to discover the resistance relationship.",
    materials: [],
    objectives: [],
    status: "planned" as const,
  },
];

export default function ExperimentsPage() {
  return (
    <div className="t-content">
      <span className="subject-pill">Experiment Library</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
        PICK AN <span className="accent">EXPERIMENT</span>
      </h1>
      <p className="t-help" style={{ marginTop: 8, maxWidth: "62ch" }}>
        Every experiment ships with its scientific engine and content version pinned.
        Your group’s evidence is always comparable to the exact version the class ran.
      </p>

      <div className="catalogue-grid" style={{ marginTop: 20 }}>
        {EXPERIMENTS.map((experiment) => (
          <article key={experiment.key} className={`exp-card ${experiment.status === "live" ? "exp-card--live" : "exp-card--soon"}`} aria-label={experiment.title}>
            <div className="exp-card-top">
              <div className="exp-icon" aria-hidden="true">
                {experiment.key === "simple-pendulum" ? (
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round">
                    <path d="M12 3v3" />
                    <path d="M6 3h12" />
                    <path d="M12 6 6.5 17.5" />
                    <circle cx="6.5" cy="18.5" r="2.4" />
                  </svg>
                ) : experiment.key === "vernier-micrometer" ? (
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 5h16v3H4z" />
                    <path d="M6 8v6a2 2 0 0 0 2 2h3" />
                    <path d="M18 8v6a2 2 0 0 1-2 2h-3" />
                    <path d="M9 11h6" />
                    <circle cx="12" cy="18.5" r="1.4" />
                  </svg>
                ) : experiment.key === "solution-calorimetry-neutralization" ? (
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M9 3h6M10 3v5l-3 5a6 6 0 0 0 4 10h2a6 6 0 0 0 4-10l-3-5V3" />
                    <path d="M8.5 13h7" />
                    <path d="M12.5 10h.01M13.5 16h.01" />
                  </svg>
                ) : experiment.key === "bisection-method-root-convergence" ? (
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M4 4v16h16" />
                    <path d="M7 15l4-5 4 3 5-7" />
                    <circle cx="7" cy="15" r="1.1" />
                    <circle cx="11" cy="10" r="1.1" />
                    <circle cx="15" cy="13" r="1.1" />
                    <circle cx="20" cy="6" r="1.1" />
                  </svg>
                ) : (
                  <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M9.5 3h5" />
                    <path d="M10 3v6.3L4.8 17a2.3 2.3 0 0 0 2.1 3h10.2a2.3 2.3 0 0 0 2.1-3L14 9.3V3" />
                  </svg>
                )}
              </div>
              <span className={`exp-badge ${experiment.status === "live" ? "exp-badge--live" : "exp-badge--soon"}`}>
                {experiment.status === "live" ? "Live" : "Planned"}
              </span>
            </div>

            <h2 className="exp-name">{experiment.title}</h2>
            <p className="exp-desc">{experiment.description}</p>

            {experiment.status === "live" ? (
              <>
                <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: "rgba(22,22,22,0.7)", lineHeight: 1.5 }}>
                  {experiment.objectives.map((objective) => (
                    <li key={objective}>{objective}</li>
                  ))}
                </ul>
                <div className="exp-foot">
                  <span>{experiment.subject} · {experiment.grade} · {experiment.duration} · v{experiment.version}</span>
                </div>
                {experiment.key === "simple-pendulum" ? (
                  <Link className="t-btn" href="/teacher/investigations/new" style={{ alignSelf: "flex-start" }}>
                    Use in an investigation →
                  </Link>
                ) : experiment.key === "bisection-method-root-convergence" ? (
                  <Link className="t-btn" href="/labzones/mathematics/bisection" style={{ alignSelf: "flex-start" }}>
                    Open laboratory →
                  </Link>
                ) : experiment.key === "solution-calorimetry-neutralization" ? (
                  <Link className="t-btn" href="/labzones/chemistry/calorimetry" style={{ alignSelf: "flex-start" }}>
                    Open laboratory →
                  </Link>
                ) : (
                  <Link className="t-btn" href="/labzones/physics/vernier" style={{ alignSelf: "flex-start" }}>
                    Open laboratory →
                  </Link>
                )}
              </>
            ) : (
              <div className="exp-foot"><span>{experiment.subject} · {experiment.grade} · {experiment.duration}</span></div>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
