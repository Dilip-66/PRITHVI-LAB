import { Kicker } from "./ui";

function AtomIcon() {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="16" cy="16" r="2.6" stroke="#F7F6F0" strokeWidth="1.8" />
      <ellipse cx="16" cy="16" rx="12" ry="5" stroke="#F7F6F0" strokeWidth="1.6" />
      <ellipse cx="16" cy="16" rx="12" ry="5" stroke="#F7F6F0" strokeWidth="1.6" transform="rotate(60 16 16)" />
      <ellipse cx="16" cy="16" rx="12" ry="5" stroke="#F7F6F0" strokeWidth="1.6" transform="rotate(120 16 16)" />
    </svg>
  );
}

function ClassIcon() {
  return (
    <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <circle cx="11" cy="12" r="4" stroke="#F7F6F0" strokeWidth="1.8" />
      <path d="M4.5 26c.8-4.6 3.6-7 6.5-7s5.7 2.4 6.5 7" stroke="#F7F6F0" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="22.5" cy="13.5" r="3.2" stroke="#F7F6F0" strokeWidth="1.6" />
      <path d="M19.5 19.4c3.2.4 5.9 2.7 6.6 6.6" stroke="#F7F6F0" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

const STATS = [
  { value: "51", label: "curated CC0 3D lab assets — license- and checksum-verified" },
  { value: "2", label: "immersive labs shipped: the realistic research hall and the cozy teaching lab" },
  { value: "3", label: "evidence layers kept strictly separate — theory, simulation, measured trials" },
  { value: "0", label: "measurements ever overwritten — corrections are immutable revisions" },
];

export function InsidePrithvix() {
  return (
    <section className="features texture" id="built">
      <div className="container">
        <div className="features-head">
          <Kicker rotate="-3deg">BUILT AND WORKING</Kicker>
          <h2 className="section-title">
            PROOF, NOT <span className="script">promises</span>
          </h2>
          <p className="built-sub">what actually shipped in v1</p>
        </div>

        <div className="sales-cards" style={{ marginTop: 0 }}>
          <article className="sales-card sales-card-1">
            <span className="sales-card-icon">
              <AtomIcon />
            </span>
            <h3>
              THE <span className="script">pendulum</span>
              <br />
              LAB, END TO END
            </h3>
            <p>
              The flagship experiment is complete — not a mock-up — from the first prediction to
              teacher-reviewed evidence.
            </p>
            <ul className="feature-list" style={{ marginBottom: 0 }}>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Prediction evidence captured before the first swing — period, explanation, confidence
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Theory layer — the small-angle T = 2π√(L/g) model with documented assumptions and model version
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Simulation provenance — simulated periods and observations, never mixed with physical data
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Physical trials preserved exactly as entered — length, time, oscillation count, units and all
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Trial status — valid, failed or excluded — with issue notes kept on the record
              </li>
            </ul>
          </article>

          <article className="sales-card sales-card-2">
            <span className="sales-card-icon">
              <ClassIcon />
            </span>
            <h3>
              BUILT FOR <span className="script">classrooms</span>
            </h3>
            <p>
              Not a demo — a working classroom platform underneath the lab, engineered for real
              school days.
            </p>
            <ul className="feature-list" style={{ marginBottom: 0 }}>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Teacher-owned sessions with short-lived join codes — stored as keyed digests, never raw
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Session membership with owner and participant roles
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Groups with leaders — every experiment is owned by a group
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Explicit teacher-review grants — scoped per session or experiment, revocable any time
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Experiment lifecycle — draft, in progress, submitted, reviewed — plus immutable revision history
              </li>
              <li>
                <span className="feature-check" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <path d="M4 10.5 8 14.5 16 5.5" stroke="#F7F6F0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                </span>
                Idempotent write APIs and a FastAPI + PostgreSQL (Supabase) backend with an automated test suite
              </li>
            </ul>
          </article>
        </div>

        <div className="built-stats" style={{ marginTop: 30 }}>
          {STATS.map((stat) => (
            <div key={stat.value} className="stat-card">
              <strong>{stat.value}</strong>
              <span>{stat.label}</span>
              <i aria-hidden="true" />
            </div>
          ))}
        </div>

        <p style={{ textAlign: "center", marginTop: 26, opacity: 0.75 }}>
          More experiments are in active development — the pendulum is the proof, not the limit.
        </p>
      </div>
    </section>
  );
}
