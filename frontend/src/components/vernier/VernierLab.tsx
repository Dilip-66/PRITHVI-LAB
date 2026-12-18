"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";

/**
 * PRITHVI LAB — Vernier & Micrometer Metrology laboratory.
 *
 * Independent implementation guided by the forensic notes on
 * https://www.openstemlab.org/physics/vernier-micrometer/ (same design
 * family as the pendulum lab). Original SVG apparatus, original physics.
 * Readings are generated from the ideal model and labelled as such.
 */

type Tab = "bench" | "compare" | "zero";

interface Observation {
  id: string;
  diameterMm: number;
  circumferenceMm: number;
  diameterM: number;
  circumferenceM: number;
}

const STORAGE_KEY = "prithvix-vernier-notebook-v1";

const steps = [
  { num: 1, title: "Determine the least count and zero error of the calipers", body: "Close the caliper jaws gently and observe whether the zero mark of the sliding vernier coincides with the zero mark of the main scale; record any positive or negative zero error.", why: "Without the zero correction every downstream measurement carries the same constant offset — the fit cannot hide it." },
  { num: 2, title: "Inspect the micrometer screw gauge zero error", body: "Clean the anvil and spindle faces with lens paper, rotate the ratchet thimble until it clicks three times against the anvil, and record any baseline circular-division offset.", why: "The ratchet sets a repeatable closing force; the zero offset is subtracted from every thimble reading." },
  { num: 3, title: "Measure cylinder diameter at orthogonal orientations", body: "Position the cylinder between the external caliper jaws perpendicular to the main beam, tighten the slide clamp gently, and read the main scale and matching vernier division.", why: "Diameter must be read at two perpendicular orientations to confirm the cylinder is round — one reading can be fooled by ovality." },
  { num: 4, title: "Wrap the precision ribbon around the cylinder perimeter", body: "Wrap the flexible steel ribbon snugly around the cylinder circumference without twisting or stretching, ensuring the ribbon edges align flat against the metal surface.", why: "A twisted or stretched ribbon reads long every single time; the wrap quality is the entire error budget." },
  { num: 5, title: "Read circumference at the alignment index", body: "Read the main scale on the ribbon and the coincidence index with a magnifying loupe to record the boundary circumference C to the nearest 0.02 mm.", why: "The vernier coincidence gives sub-mm resolution; a loupe removes parallax between eye and scale." },
  { num: 6, title: "Repeat for the complete series of diameters", body: "Execute the diameter and circumference measurements for all five test cylinders spanning 15.0 mm to 35.0 mm to assemble the regression dataset.", why: "A spread of five diameters turns five readings into a straight-line estimate of π with a real residual check." },
];

const quizItems = [
  { q: "On a standard metric Vernier caliper, 50 vernier divisions coincide exactly with 49 mm on the main scale. What is the least count of this instrument?", options: ["0.10 mm", "0.05 mm", "0.02 mm", "0.01 mm"], answer: 2, feedback: "Correct. Least count = 1 main-scale division − 1 vernier division = 1 − 0.98 = 0.02 mm." },
  { q: "A micrometer screw gauge has a pitch of 0.50 mm and 50 circular divisions on its thimble. What is its least count?", options: ["0.01 mm", "0.02 mm", "0.05 mm", "0.001 mm"], answer: 0, feedback: "Correct. Least count = pitch ÷ divisions = 0.50 ÷ 50 = 0.01 mm." },
  { q: "A caliper has a negative zero error of −0.04 mm. How should a raw diameter reading of 24.86 mm be corrected?", options: ["24.82 mm", "24.90 mm", "24.86 mm", "24.00 mm"], answer: 1, feedback: "Correct. Corrected = raw − zero error = 24.86 − (−0.04) = 24.90 mm." },
  { q: "Why is Abbe’s comparator principle important in precision length measurement?", options: ["It determines the pitch of the screw.", "It proves offset measuring jaws introduce error if the slide tilts.", "It calculates the thermal expansion coefficient.", "It defines the value of π."], answer: 1, feedback: "Correct. Alignment of the work with the measuring axis avoids cosine and tilt errors — offset jaws lie about length." },
];

const fitLine = (points: Observation[]) => {
  if (points.length < 3) return null;
  const n = points.length;
  const sx = points.reduce((a, p) => a + p.diameterM, 0);
  const sy = points.reduce((a, p) => a + p.circumferenceM, 0);
  const sxy = points.reduce((a, p) => a + p.diameterM * p.circumferenceM, 0);
  const sxx = points.reduce((a, p) => a + p.diameterM * p.diameterM, 0);
  const denom = n * sxx - sx * sx;
  if (Math.abs(denom) < 1e-12) return null;
  const m = (n * sxy - sx * sy) / denom;
  const b = (sy - m * sx) / n;
  const meanY = sy / n;
  const ssTot = points.reduce((a, p) => a + (p.circumferenceM - meanY) ** 2, 0);
  const ssRes = points.reduce((a, p) => a + (p.circumferenceM - (m * p.diameterM + b)) ** 2, 0);
  const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 0;
  return { m, b, r2, pi: m };
};

const round2 = (v: number) => Math.round(v * 100) / 100;

export default function VernierLab() {
  const [tab, setTab] = useState<Tab>("bench");
  const [diameterMm, setDiameterMm] = useState(20.0);
  const [observations, setObservations] = useState<Observation[]>([]);
  const [measureState, setMeasureState] = useState<"idle" | "measuring" | "ready">("idle");
  const [circumferenceMm, setCircumferenceMm] = useState<number | null>(null);
  const [status, setStatus] = useState("Ready for a virtual observation.");
  const [piGuess, setPiGuess] = useState("");
  const [piVerdict, setPiVerdict] = useState<"idle" | "ok" | "bad">("idle");
  const [zeroErrorMm, setZeroErrorMm] = useState(-0.04);
  const [quizState, setQuizState] = useState<Record<number, number>>({});
  const timeoutRef = useRef<number | null>(null);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) setObservations(JSON.parse(raw) as Observation[]);
    } catch { /* ignore */ }
  }, []);

  useEffect(() => () => { if (timeoutRef.current) window.clearTimeout(timeoutRef.current); }, []);

  useEffect(() => {
    try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(observations)); } catch { /* quota */ }
  }, [observations]);

  const measure = useCallback(() => {
    setMeasureState("measuring");
    setStatus("Closing the jaws on the cylinder…");
    timeoutRef.current = window.setTimeout(() => {
      // Ideal model + tiny deterministic instrument-like rounding to 0.02 mm.
      const raw = Math.PI * diameterMm;
      const rounded = Math.round(raw * 50) / 50;
      setCircumferenceMm(round2(rounded));
      setMeasureState("ready");
      setStatus("Virtual observation ready to record.");
    }, 1200);
  }, [diameterMm]);

  const recordObservation = useCallback(() => {
    if (circumferenceMm === null) return;
    setObservations((prev) => [
      ...prev,
      {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        diameterMm,
        circumferenceMm,
        diameterM: diameterMm / 1000,
        circumferenceM: circumferenceMm / 1000,
      },
    ]);
    setCircumferenceMm(null);
    setMeasureState("idle");
    setStatus("Observation recorded. Vary the diameter and repeat.");
  }, [circumferenceMm, diameterMm]);

  const resetApparatus = useCallback(() => {
    setDiameterMm(20.0);
    setCircumferenceMm(null);
    setMeasureState("idle");
    setStatus("Ready for a virtual observation.");
  }, []);

  const removeObservation = useCallback((id: string) => {
    setObservations((prev) => prev.filter((o) => o.id !== id));
  }, []);

  const clearNotebook = useCallback(() => {
    setObservations([]);
    setStatus("Notebook cleared.");
  }, []);

  const exportCsv = useCallback(() => {
    const header = "Cylinder diameter d (mm),Measured circumference C (mm),Diameter d (m),Circumference C (m)";
    const rows = observations.map((o) => [o.diameterMm.toFixed(2), o.circumferenceMm.toFixed(2), o.diameterM.toFixed(6), o.circumferenceM.toFixed(6)].join(","));
    const blob = new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "prithvi-vernier-notebook.csv";
    a.click();
    URL.revokeObjectURL(url);
  }, [observations]);

  const checkPiEstimate = () => {
    const guess = Number(piGuess);
    if (!Number.isFinite(guess) || guess <= 0) { setPiVerdict("bad"); return; }
    setPiVerdict(Math.abs(guess - Math.PI) < 0.02 || (fit !== null && Math.abs(guess - fit.pi) < 0.02) ? "ok" : "bad");
  };

  const fit = useMemo(() => fitLine(observations), [observations]);

  const sliderX = 60 + (diameterMm / 120) * 120 * 5; // 0–120 mm mapped across beam
  const jawX = 60 + diameterMm * 5;                    // 0–600 px
  void sliderX;

  // Main-scale ticks: every 2 mm minor, 10 mm major with labels
  const mainTicks = useMemo(() => {
    const ticks: Array<{ x: number; major: boolean; label: string | null }> = [];
    for (let mm = 0; mm <= 120; mm += 2) {
      const major = mm % 10 === 0;
      ticks.push({ x: 60 + mm * 5, major, label: major ? String(mm) : null });
    }
    return ticks;
  }, []);

  // Vernier ticks: 11 marks spanning 50 px (49 mm scaled), zero in orange
  const vernierTicks = useMemo(() => {
    const ticks: Array<{ x: number; major: boolean; zero: boolean }> = [];
    for (let i = 0; i <= 10; i++) {
      ticks.push({ x: jawX + 6 + i * 4.9, major: i % 5 === 0, zero: i === 0 });
    }
    return ticks;
  }, [jawX]);

  const cylinderR = Math.max(16, diameterMm * 1.15);

  return (
    <div className="vernier-lab pendulum-lab">
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap" />

      <header className="pl-topbar">
        <Link className="pl-back" href="/labzones">← Lab Zones</Link>
        <Wordmark />
        <span className="pl-kicker">Physics · Experiment 14</span>
      </header>

      <section className="pl-hero">
        <p className="pl-kicker" style={{ marginBottom: 8 }}>Experiment 14 · Physics laboratory</p>
        <h1>Precision measurement with Vernier calipers and micrometer gauges</h1>
        <p>
          Determine the constant π and investigate instrument least counts and zero
          errors by precision measurement of cylinder diameters and circumferences.
          Explore a virtual apparatus, collect readings and analyse a graph.
        </p>
        <div className="pl-chips">
          <a className="pl-chip" href="#workbench">Workbench</a>
          <a className="pl-chip" href="#apparatus">Apparatus</a>
          <a className="pl-chip" href="#method">Method</a>
          <a className="pl-chip" href="#notebook">Notebook</a>
          <a className="pl-chip" href="#quiz">Check yourself</a>
        </div>
      </section>

      <section className="pl-workbench" id="workbench" aria-label="Interactive workbench">
        <div className="pl-workbench-head">
          <div>
            <div className="pl-workbench-eyebrow">Change · Observe · Measure</div>
            <h2>Your virtual workbench.</h2>
          </div>
          <button className="pl-reset" onClick={resetApparatus}>Reset apparatus</button>
        </div>

        <div className="pl-tablist" role="tablist" aria-label="Simulation views">
          <button role="tab" aria-selected={tab === "bench"} className="pl-tab" onClick={() => setTab("bench")}>🔬 1. Apparatus Bench</button>
          <button role="tab" aria-selected={tab === "compare"} className="pl-tab" onClick={() => setTab("compare")}>⚖️ 2. Vernier vs Micrometer</button>
          <button role="tab" aria-selected={tab === "zero"} className="pl-tab" onClick={() => setTab("zero")}>⚛️ 3. Zero-Error Lab</button>
        </div>

        <div className="pl-workbench-body">
          <div className="pl-stage">
            {tab === "bench" && (
              <svg viewBox="0 0 720 300" role="img" aria-label="Vernier caliper reading a cylindrical specimen">
                <defs>
                  <radialGradient id="vernier-metal" cx="38%" cy="36%" r="75%">
                    <stop offset="0%" stopColor="#8d9c90" />
                    <stop offset="45%" stopColor="#5d6c62" />
                    <stop offset="100%" stopColor="#2c3a33" />
                  </radialGradient>
                  <linearGradient id="vernier-jaw" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#2e4a3e" />
                    <stop offset="50%" stopColor="#486c5c" />
                    <stop offset="100%" stopColor="#24382f" />
                  </linearGradient>
                </defs>

                {/* Beam */}
                <rect className="pl-caliper-beam" x="40" y="110" width="640" height="62" rx="8" />
                {/* Fixed jaw */}
                <path className="pl-caliper-jaw" d="M60 172 L60 118 L110 118 L110 172 L96 172 L96 205 L60 205 Z" fill="url(#vernier-jaw)" />
                {/* Moving jaw tied to diameter */}
                <path className="pl-caliper-jaw" d={`M${jawX} 172 L${jawX} 118 L${jawX + 34} 118 L${jawX + 34} 172 L${jawX + 22} 172 L${jawX + 22} 205 L${jawX} 205 Z`} fill="url(#vernier-jaw)" />
                {/* Cylinder between jaws */}
                <g>
                  <circle className="pl-caliper-cylinder" cx={(60 + jawX) / 2} cy="200" r={cylinderR} />
                  <ellipse cx={(60 + jawX) / 2 - cylinderR * 0.35} cy={200 - cylinderR * 0.35} rx={cylinderR * 0.28} ry={cylinderR * 0.18} fill="#a8b5a8" opacity="0.55" />
                </g>

                {/* Main scale */}
                {mainTicks.map((t, i) => (
                  <g key={i}>
                    <line className={t.major ? "pl-caliper-tick-major" : "pl-caliper-tick"} x1={t.x} x2={t.x} y1={150} y2={t.major ? 128 : 138} />
                    {t.label !== null && <text className="pl-caliper-label" x={t.x} y="122" textAnchor="middle">{t.label}</text>}
                  </g>
                ))}

                {/* Sliding vernier carriage + window */}
                <rect className="pl-caliper-vernier-window" x={jawX + 4} y={142} width="66" height="30" rx="4" />
                {vernierTicks.map((t, i) => (
                  <line key={i} className={`${t.zero ? "pl-caliper-vernier-zero" : t.major ? "pl-caliper-vernier-tick-major" : "pl-caliper-vernier-tick"}`} x1={t.x} x2={t.x} y1="148" y2={t.major ? 168 : 162} />
                ))}

                <text className="pl-caliper-label" x="360" y="58" textAnchor="middle" style={{ fontSize: 12, letterSpacing: "0.16em", fill: "#f2fae9" }}>PRECISION VERNIER CALIPER · LEAST COUNT 0.02 mm</text>
                <text className="pl-caliper-value" x="360" y="286" textAnchor="middle">Cylinder Diameter d = {diameterMm.toFixed(1)} mm</text>
                <text className="pl-caliper-label" x="360" y="76" textAnchor="middle">Sliding vernier coincidence · External measurement jaws</text>
              </svg>
            )}

            {tab === "compare" && (
              <div className="pl-compare">
                <div className="pl-compare-card">
                  <div className="pl-compare-title">Vernier calipers</div>
                  <svg viewBox="0 0 200 120" width="150" role="img" aria-label="Vernier caliper miniature">
                    <rect x="10" y="45" width="180" height="28" rx="5" fill="#24382f" stroke="#3c564a" strokeWidth="1.5" />
                    <path d="M10 73 L10 30 L40 30 L40 73 L30 73 L30 108 L10 108 Z" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                    <path d="M150 73 L150 30 L180 30 L180 73 L168 73 L168 108 L150 108 Z" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                    <line x1="22" y1="59" x2="138" y2="59" stroke="#d6e2c4" strokeWidth="1.4" />
                  </svg>
                  <div className="pl-compare-readout">{diameterMm.toFixed(2)} mm</div>
                  <p className="pl-compare-note">50 vernier divisions = 49 mm → least count 0.02 mm. Resolution R = 1 − 49/50 = 0.02 mm.</p>
                </div>
                <div className="pl-compare-card">
                  <div className="pl-compare-title">Micrometer gauge</div>
                  <svg viewBox="0 0 200 120" width="150" role="img" aria-label="Micrometer screw gauge miniature">
                    <rect x="10" y="52" width="180" height="22" rx="5" fill="#24382f" stroke="#3c564a" strokeWidth="1.5" />
                    <path d="M34 74 L34 96 L58 96 L58 74 Z" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                    <path d="M122 74 L122 96 L146 96 L146 74 Z" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                    <rect x="96" y="38" width="52" height="50" rx="4" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                    <line x1="128" y1="38" x2="128" y2="88" stroke="#f2deb3" strokeWidth="2" />
                  </svg>
                  <div className="pl-compare-readout">{diameterMm.toFixed(2)} mm</div>
                  <p className="pl-compare-note">Pitch 0.50 mm, 50 circular divisions → least count 0.01 mm. Ratchet ensures repeatable closing force.</p>
                </div>
                <p className="pl-compare-hint" style={{ gridColumn: "1 / -1" }}>Same cylinder on both instruments. Sub-division sizing decides which tool wins for the job — Vernier for broad range, micrometer for the finest truth.</p>
              </div>
            )}

            {tab === "zero" && (
              <div className="pl-zero-lab">
                <svg viewBox="0 0 520 260" role="img" aria-label="Zero error demonstration">
                  <rect x="30" y="96" width="460" height="58" rx="7" fill="#24382f" stroke="#3c564a" strokeWidth="1.5" />
                  <path d="M30 154 L30 116 L78 116 L78 154 L64 154 L64 208 L30 208 Z" fill="#2e4a3e" stroke="#486c5c" strokeWidth="1.5" />
                  {/* Closed jaws representation */}
                  <path d="M150 154 L150 116 L158 116 L158 158 L150 158 Z" fill="#486c5c" />
                  {/* Fixed reference zero and vernier zero */}
                  <line x1="120" y1="96" x2="120" y2="70" stroke="#d6e2c4" strokeWidth="1.6" strokeDasharray="3 3" />
                  <text x="120" y="62" textAnchor="middle" className="pl-caliper-label">Main scale 0</text>
                  <line x1={120 + zeroErrorMm * 500} y1="96" x2={120 + zeroErrorMm * 500} y2="70" stroke="#bc4d2d" strokeWidth="2.4" strokeDasharray="3 3" />
                  <text x={120 + zeroErrorMm * 500} y="40" textAnchor="middle" className="pl-caliper-label" style={{ fill: "#e2784f" }}>Vernier 0</text>
                  <text x="260" y="230" textAnchor="middle" className="pl-caliper-label" style={{ fontSize: 12 }}>Jaws closed — check where the two zeros land</text>
                </svg>
                <div className="pl-rail" style={{ justifyContent: "center" }}>
                  <div className="pl-rail-label">Zero error offset <strong>{zeroErrorMm >= 0 ? "+" : ""}{zeroErrorMm.toFixed(2)} mm</strong></div>
                  <input className="pl-slider" type="range" min={-0.1} max={0.1} step={0.01} value={zeroErrorMm} onChange={(e) => setZeroErrorMm(Number(e.target.value))} aria-label="Zero error offset" />
                  <p className="pl-rail-note">Drag the slider to simulate a manufacturing offset. Positive = vernier zero ahead of main-scale zero; negative = behind.</p>
                  <div className="pl-zero-readout">{(24.86 - zeroErrorMm).toFixed(2)} mm</div>
                  <p className="pl-zero-sub">Raw reading 24.86 mm, corrected = raw − zero error</p>
                  <div className={`pl-zero-verdict ${zeroErrorMm === 0 ? "ok" : "bad"}`}>
                    {zeroErrorMm === 0 ? "Zero error: none. Readings need no correction." : "Correct every reading on this instrument first."}
                  </div>
                </div>
              </div>
            )}
            <p className="pl-stage-caption">Readings are generated by an ideal model. The diagram is schematic and is not to scale.</p>
          </div>

          <div className="pl-rail">
            <div className="pl-rail-label">Cylinder diameter d <strong>{diameterMm.toFixed(1)} mm</strong></div>
            <input className="pl-slider" type="range" min={10} max={50} step={0.5} value={diameterMm} onChange={(e) => { setDiameterMm(Number(e.target.value)); setCircumferenceMm(null); setMeasureState("idle"); }} aria-label="Cylinder diameter d" />
            <div className="pl-field">
              <label className="pl-rail-label" htmlFor="vernier-diameter-input" style={{ justifyContent: "start" }}>Set diameter (mm)</label>
              <input id="vernier-diameter-input" className="pl-field-input" type="number" min={10} max={50} step={0.5} value={diameterMm} onChange={(e) => { const v = Number(e.target.value); if (Number.isFinite(v)) setDiameterMm(Math.min(50, Math.max(10, v))); setCircumferenceMm(null); setMeasureState("idle"); }} />
            </div>
            <p className="pl-rail-note">Caliper least count: 0.02 mm (50-division vernier scale spanning 49 mm on the main scale).</p>
            <button className="pl-btn-primary" onClick={measure} disabled={measureState === "measuring"}>
              {measureState === "measuring" ? "Closing the jaws…" : "Measure circumference with precision ribbon gauge"}
            </button>
            <button className="pl-btn-secondary" onClick={recordObservation} disabled={measureState !== "ready"}>＋ Record observation</button>
            <p className="pl-rail-note" style={{ minHeight: 18 }}>
              {measureState === "ready" && circumferenceMm !== null ? `Ribbon reads ${circumferenceMm.toFixed(2)} mm.` : status}
            </p>
          </div>
        </div>

        <div className="pl-status">
          <div>
            <div className="pl-status-label">Measured circumference C</div>
            <div className="pl-status-value">{circumferenceMm === null ? "—" : circumferenceMm.toFixed(2)}<small> mm</small></div>
          </div>
          <div>
            <div className="pl-status-label">Measurement status</div>
            <p className="pl-status-text">{status}</p>
          </div>
        </div>
      </section>
      <div className="pl-assumptions"><details><summary>Simulation assumptions and limits</summary><p style={{ margin: "8px 0 0" }}>Readings are generated by an ideal teaching model (C = πd, rounded to 0.02 mm). The apparatus drawing is schematic and not to scale. Recorded observations are model-generated teaching data — they are not a substitute for bench calibration with a real instrument.</p></details></div>

      <section className="pl-section" id="apparatus" aria-labelledby="vernier-apparatus">
        <p className="pl-section-kicker">Know your apparatus</p>
        <h2 id="vernier-apparatus" className="pl-section-title">The four things on your bench.</h2>
        <div className="pl-cards">
          <article className="pl-card"><h3>Vernier calipers</h3><p>Measures external cylinder diameters with 0.02 mm resolution using main scale and sliding vernier coincidence.</p></article>
          <article className="pl-card"><h3>Micrometer screw gauge</h3><p>Calibrates small specimen diameters and sheet thickness with 0.01 mm resolution and friction ratchet.</p></article>
          <article className="pl-card"><h3>Precision steel circumference ribbon rule</h3><p>Wraps securely around the cylinder circumference to determine boundary perimeter C with anti-overlap vernier.</p></article>
          <article className="pl-card"><h3>Set of calibrated cylindrical artifacts</h3><p>Provides high-precision ground cylinders of diameters spanning 10.0 mm to 50.0 mm.</p></article>
        </div>
      </section>

      <section className="pl-section" id="method" aria-labelledby="vernier-method">
        <p className="pl-section-kicker">Follow the method</p>
        <h2 id="vernier-method" className="pl-section-title">A reason behind every step.</h2>
        <p className="pl-section-sub">Determine the constant π and investigate instrument zero errors and least count by precision measurement of cylinder diameters and circumferences. Suggested independent settings: 15.0, 20.0, 25.0, 30.0, 35.0 mm.</p>
        <div className="pl-steps">
          {steps.map((s) => (
            <article key={s.num} className="pl-step">
              <div className="pl-step-num">{s.num}</div>
              <div>
                <h3>{s.title}</h3>
                <p>{s.body}</p>
                <details className="pl-why"><summary>Why this step matters</summary><p>{s.why}</p></details>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="pl-section" id="notebook" aria-labelledby="vernier-notebook-title">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", gap: 16, flexWrap: "wrap" }}>
          <div>
            <p className="pl-section-kicker">Your notebook · {observations.length} observation{observations.length === 1 ? "" : "s"}</p>
            <h2 id="vernier-notebook-title" className="pl-section-title">Turn measurements into a result.</h2>
          </div>
          <span className="pl-rail-note" style={{ color: "var(--muted)" }}>Virtual workbench · observations saved locally in this browser</span>
        </div>

        <div className="pl-notebook-grid">
          <div className="pl-chart-card">
            <div className="pl-chart-title">Measured observations and fitted graph</div>
            <D2CChart observations={observations} />
            <p style={{ color: "var(--muted)", fontSize: 11, margin: "10px 0 0" }}>Points are your observations. The fit uses SI x and y values before display scaling.</p>
          </div>
          <div className="pl-fit-card">
            <div className="pl-chart-title">Linear fit · y = mx + b</div>
            {fit ? (
              <>
                <div className="pl-fit-formula">C = πd + b</div>
                <dl className="pl-fit-readout">
                  <div><dt>Gradient m (π)</dt><dd>{fit.m.toFixed(5)}</dd></div>
                  <div><dt>Intercept b</dt><dd>{fit.b.toFixed(6)} m</dd></div>
                  <div><dt>R²</dt><dd>{fit.r2.toFixed(5)}</dd></div>
                  <div><dt>Difference from π</dt><dd>{Math.abs(fit.pi - Math.PI).toExponential(2)}</dd></div>
                </dl>
                <p className="pl-fit-empty">Fit uses SI units (m), so the gradient is a direct estimate of π. Reference π = 3.14159…</p>
              </>
            ) : (
              <p className="pl-fit-empty">Record at least three distinct diameter values to fit a line and calculate π.<br /><br /><strong>C = πd + b</strong></p>
            )}
          </div>
        </div>

        <div className="pl-table-wrap">
          <table className="pl-table">
            <thead>
              <tr><th>#</th><th>Cylinder diameter d (mm)</th><th>Measured circumference C (mm)</th><th>Diameter d (m)</th><th>Circumference C (m)</th><th>Remove</th></tr>
            </thead>
            <tbody>
              {observations.length === 0 ? (
                <tr><td colSpan={6} className="pl-empty-row">No readings yet. Measure a circumference and record it.</td></tr>
              ) : observations.map((o, index) => (
                <tr key={o.id}>
                  <td>{index + 1}</td>
                  <td>{o.diameterMm.toFixed(2)}</td>
                  <td>{o.circumferenceMm.toFixed(2)}</td>
                  <td>{o.diameterM.toFixed(6)}</td>
                  <td>{o.circumferenceM.toFixed(6)}</td>
                  <td><button className="pl-link-trash" onClick={() => removeObservation(o.id)} aria-label="Remove observation">Remove</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="pl-notebook-actions">
          <button className="pl-btn-outline" onClick={exportCsv} disabled={observations.length === 0}>↓ Export CSV</button>
          <button className="pl-btn-outline" onClick={clearNotebook} disabled={observations.length === 0}>Clear notebook</button>
        </div>

        <div className="pl-gcheck">
          <div>
            <h3>Calculate it yourself.</h3>
            <label className="pl-rail-label" htmlFor="pi-estimate" style={{ color: "var(--muted)" }}>Your estimate of π</label>
            <input id="pi-estimate" className="pl-field-input" style={{ width: 160, marginTop: 6, background: "#fff" }} type="number" inputMode="decimal" step={0.001} placeholder="e.g. 3.14" value={piGuess} onChange={(e) => { setPiGuess(e.target.value); setPiVerdict("idle"); }} />
            <div className={`pl-gcheck-status ${piVerdict === "ok" ? "ok" : piVerdict === "bad" ? "bad" : ""}`}>
              {piVerdict === "ok" ? "Within tolerance of the true π — excellent technique." : piVerdict === "bad" ? "Not quite. Check your fit or your unit conversions." : ""}
            </div>
          </div>
          <button className="pl-btn-primary" onClick={checkPiEstimate} disabled={!piGuess.trim()}>Check calculation</button>
        </div>
      </section>

      <section className="pl-section" id="quiz" aria-labelledby="vernier-quiz-title">
        <p className="pl-section-kicker">Check your understanding</p>
        <h2 id="vernier-quiz-title" className="pl-section-title">Explain what the measurements mean.</h2>
        <div className="pl-quiz">
          {quizItems.map((item, qi) => {
            const pick = quizState[qi];
            const answered = pick !== undefined;
            const correct = answered && pick === item.answer;
            return (
              <article key={qi} className="pl-quiz-item">
                <h3>{item.q}</h3>
                <div className="pl-quiz-options">
                  {item.options.map((opt, oi) => {
                    const cls = answered ? (oi === item.answer ? "pl-quiz-option correct" : pick === oi ? "pl-quiz-option wrong" : "pl-quiz-option") : "pl-quiz-option";
                    return <button key={oi} className={cls} onClick={() => setQuizState((prev) => ({ ...prev, [qi]: oi }))}>{opt}</button>;
                  })}
                </div>
                <p className={`pl-quiz-feedback ${answered ? (correct ? "ok" : "bad") : ""}`}>
                  {answered ? (correct ? item.feedback : "Not quite — revisit the least-count derivations.") : ""}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      <footer className="pl-footer">
        <div><strong>prithvi&nbsp;lab.</strong><br /><span>Ideal teaching model · original build informed by the forensic notes</span></div>
        <Link href="/labzones/physics">All physics experiments →</Link>
      </footer>
    </div>
  );
}

function D2CChart({ observations }: { observations: Observation[] }) {
  const width = 640, height = 300;
  const pad = { top: 16, right: 20, bottom: 34, left: 56 };

  const { xMin, xMax, yMin, yMax } = useMemo(() => {
    if (observations.length === 0) return { xMin: 0.01, xMax: 0.05, yMin: 0.03, yMax: 0.16 };
    const xs = observations.map((o) => o.diameterM);
    const ys = observations.map((o) => o.circumferenceM);
    const padX = Math.max(0.002, (Math.max(...xs) - Math.min(...xs)) * 0.15);
    const padY = Math.max(0.004, (Math.max(...ys) - Math.min(...ys)) * 0.15);
    return {
      xMin: Math.max(0.005, Math.min(...xs) - padX),
      xMax: Math.min(0.06, Math.max(...xs) + padX),
      yMin: Math.max(0, Math.min(...ys) - padY),
      yMax: Math.max(...ys) + padY,
    };
  }, [observations]);

  const sx = (x: number) => pad.left + ((x - xMin) / (xMax - xMin)) * (width - pad.left - pad.right);
  const sy = (y: number) => height - pad.bottom - ((y - yMin) / (yMax - yMin)) * (height - pad.top - pad.bottom);
  const fit = fitLine(observations);
  const ticks = 4;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Scatter plot of circumference versus diameter with fitted line">
      {Array.from({ length: ticks + 1 }, (_, i) => {
        const y = yMin + ((yMax - yMin) / ticks) * i;
        return (
          <g key={`y${i}`}>
            <line x1={pad.left} x2={width - pad.right} y1={sy(y)} y2={sy(y)} stroke="#e6e4d5" strokeWidth="1" />
            <text x={pad.left - 8} y={sy(y) + 4} textAnchor="end" fontSize="9.5" fill="#748078">{(y * 1000).toFixed(1)}</text>
          </g>
        );
      })}
      {Array.from({ length: ticks + 1 }, (_, i) => {
        const x = xMin + ((xMax - xMin) / ticks) * i;
        return (
          <g key={`x${i}`}>
            <line x1={sx(x)} x2={sx(x)} y1={pad.top} y2={height - pad.bottom} stroke="#eceade" strokeWidth="1" />
            <text x={sx(x)} y={height - pad.bottom + 16} textAnchor="middle" fontSize="9.5" fill="#748078">{(x * 1000).toFixed(1)}</text>
          </g>
        );
      })}
      <text x={width / 2} y={height - 2} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope">Diameter d (10⁻³ m)</text>
      <text x={16} y={height / 2} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope" transform={`rotate(-90 16 ${height / 2})`}>Circumference C (10⁻³ m)</text>

      {fit && (
        <line x1={sx(xMin)} x2={sx(xMax)} y1={sy(fit.m * xMin + fit.b)} y2={sy(fit.m * xMax + fit.b)} stroke="#bc4d2d" strokeWidth="2" strokeDasharray="6 5" opacity="0.9" />
      )}
      {observations.map((o) => (
        <circle key={o.id} cx={sx(o.diameterM)} cy={sy(o.circumferenceM)} r="6" fill="#bc4d2d" stroke="#f7f6f0" strokeWidth="1.5" />
      ))}
      {observations.length === 0 && (
        <text x={width / 2} y={height / 2} textAnchor="middle" fontSize="12" fill="#748078">Your observations will appear here.</text>
      )}
    </svg>
  );
}
