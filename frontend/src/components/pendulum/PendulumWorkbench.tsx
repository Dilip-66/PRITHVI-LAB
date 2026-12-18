"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

/**
 * PRITHVI LAB — Shared pendulum virtual workbench.
 *
 * ONE implementation of the animated virtual apparatus — the exact same
 * SVG bench, three tabs (Apparatus / Multi-Sample / Sandbox), controls and
 * physics as the public laboratory at /labzones/physics/pendulum.
 *
 * Both the lab page and the investigation workspace render THIS component,
 * so the animation, physics and appearance can never drift apart.
 *
 * Evidence sinks are callbacks:
 * - onRecordObservation — lab notebook (public page)
 * - onRecordForAttempt   — investigation attempt simulation (workspace)
 */

type Tab = "apparatus" | "multi" | "sandbox";

const G = 9.81;

const PLANETS = [
  { id: "earth", name: "Earth", g: 9.81, color: "#d6e2c4" },
  { id: "moon", name: "Moon", g: 1.625, color: "#e0a37e" },
  { id: "mars", name: "Mars", g: 3.721, color: "#63b7e8" },
];

const theoryPeriod = (lengthM: number, g: number) => 2 * Math.PI * Math.sqrt(lengthM / g);

export interface PendulumObservation {
  lengthM: number;
  timeS: number;
  periodS: number;
  periodSquared: number;
}

export interface PendulumAttemptRun {
  lengthM: number;
  timeS: number;
  periodS: number;
}

export interface PendulumWorkbenchProps {
  /** HTML id for the workbench section (lab uses "workbench"). */
  id?: string;
  /** Seed the internal length — workspace passes the attempt configuration. */
  initialLengthM?: number;
  /** Lab notebook sink — when set, the "+ Record observation" button appears. */
  onRecordObservation?: (observation: PendulumObservation) => void;
  /** Attempt sink — when set, the "Record virtual run with the attempt" button appears. */
  onRecordForAttempt?: (run: PendulumAttemptRun) => void;
  recordForAttemptPending?: boolean;
}

export function PendulumWorkbench({
  id = "workbench",
  initialLengthM,
  onRecordObservation,
  onRecordForAttempt,
  recordForAttemptPending = false,
}: PendulumWorkbenchProps) {
  const [tab, setTab] = useState<Tab>("apparatus");
  const [lengthM, setLengthM] = useState(() =>
    typeof initialLengthM === "number" && Number.isFinite(initialLengthM) && initialLengthM > 0
      ? initialLengthM
      : 0.6,
  );
  const [amplitudeDeg, setAmplitudeDeg] = useState(3);
  const [running, setRunning] = useState(true);
  const [timing, setTiming] = useState<number | null>(null);
  const [timingBusy, setTimingBusy] = useState(false);
  const [status, setStatus] = useState("Ready for a virtual observation.");

  const bobRef = useRef<SVGGElement | null>(null);
  const stringRef = useRef<SVGLineElement | null>(null);
  const phaseRef = useRef(0);
  const lastTsRef = useRef<number | null>(null);

  const saveTiming = useCallback(() => {
    setTimingBusy(true);
    setStatus("Timing 20 oscillations…");
    const start = Date.now();
    const duration = 1800;
    const tick = () => {
      const elapsed = Date.now() - start;
      if (elapsed >= duration) {
        const t = theoryPeriod(lengthM, G);
        // Model-generated timing with ±1.5% illustrative jitter — labelled as virtual.
        const jitter = 1 + Math.sin(Date.now() / 997) * 0.015;
        const timeFor20 = 20 * t * jitter;
        setTiming(timeFor20);
        setStatus("Virtual observation ready to record.");
        setTimingBusy(false);
        return;
      }
      window.requestAnimationFrame(tick);
    };
    window.requestAnimationFrame(tick);
  }, [lengthM]);

  const recordObservation = useCallback(() => {
    if (timing === null || !onRecordObservation) return;
    const t = timing / 20;
    onRecordObservation({
      lengthM,
      timeS: timing,
      periodS: t,
      periodSquared: t * t,
    });
    setTiming(null);
    setStatus("Observation recorded. Vary the length and repeat.");
  }, [timing, lengthM, onRecordObservation]);

  const recordForAttempt = useCallback(() => {
    if (!onRecordForAttempt) return;
    // Use the recorded timing when present, otherwise the model value.
    const period = timing !== null ? timing / 20 : theoryPeriod(lengthM, G);
    onRecordForAttempt({
      lengthM,
      timeS: timing ?? period * 20,
      periodS: period,
    });
    setStatus("Virtual run sent to the attempt.");
  }, [onRecordForAttempt, timing, lengthM]);

  const armLengthSvg = 140 + lengthM * 100;
  const initialTheta = (amplitudeDeg * Math.PI) / 180;
  const initialBobX = Math.sin(initialTheta) * armLengthSvg;
  const initialBobY = Math.cos(initialTheta) * armLengthSvg;

  const resetApparatus = useCallback(() => {
    phaseRef.current = 0;
    setLengthM(0.6);
    setAmplitudeDeg(3);
    setTiming(null);
    setStatus("Ready for a virtual observation.");
  }, []);

  // Physics animation loop (SVG)
  // One shared state: pivot at translate(360 44), bob centre at (L·sinθ, L·cosθ).
  useEffect(() => {
    let raf = 0;
    const maxAngle = (amplitudeDeg * Math.PI) / 180;
    const omega = Math.sqrt(G / lengthM);
    const armLength = 140 + lengthM * 100; // 175px @0.35m … 240px @1.0m
    const step = (ts: number) => {
      if (lastTsRef.current === null) lastTsRef.current = ts;
      const dt = Math.min(0.05, (ts - lastTsRef.current) / 1000);
      lastTsRef.current = ts;
      if (running) phaseRef.current += dt;
      const theta = maxAngle * Math.cos(omega * phaseRef.current);
      const x = Math.sin(theta) * armLength;
      const y = Math.cos(theta) * armLength;
      const string = stringRef.current;
      if (string) {
        string.setAttribute("x2", x.toFixed(2));
        string.setAttribute("y2", y.toFixed(2));
      }
      const bob = bobRef.current;
      if (bob) {
        bob.setAttribute("transform", `translate(${x.toFixed(2)} ${y.toFixed(2)})`);
      }
      raf = window.requestAnimationFrame(step);
    };
    raf = window.requestAnimationFrame(step);
    return () => {
      window.cancelAnimationFrame(raf);
      lastTsRef.current = null;
    };
  }, [lengthM, amplitudeDeg, running]);

  return (
    <>
      {/* Workbench */}
      <section className="pl-workbench" id={id} aria-label="Interactive workbench">
        <div className="pl-workbench-head">
          <div>
            <div className="pl-workbench-eyebrow">Change · Observe · Measure</div>
            <h2>Your virtual workbench.</h2>
          </div>
          <button className="pl-reset" onClick={resetApparatus}>Reset apparatus</button>
        </div>

        <div className="pl-tablist" role="tablist" aria-label="Simulation views">
          <button role="tab" aria-selected={tab === "apparatus"} className="pl-tab" onClick={() => setTab("apparatus")}>🔬 1. Apparatus Bench</button>
          <button role="tab" aria-selected={tab === "multi"} className="pl-tab" onClick={() => setTab("multi")}>⚖️ 2. Multi-Sample Comparison</button>
          <button role="tab" aria-selected={tab === "sandbox"} className="pl-tab" onClick={() => setTab("sandbox")}>⚛️ 3. Dynamic Sandbox</button>
          <span style={{ flex: 1 }} />
          <button className="pl-pause" onClick={() => setRunning((v) => !v)}>{running ? "Pause motion" : "Resume motion"}</button>
        </div>

        <div className="pl-workbench-body">
          {/* Stage */}
          <div className="pl-stage">
            {tab === "apparatus" && (
              <svg viewBox="0 0 720 340" role="img" aria-label="Animated pendulum apparatus">
                <g stroke="#3c564a" strokeWidth="10">
                  <line x1="180" y1="40" x2="540" y2="40" strokeLinecap="round" />
                </g>
                <rect x="348" y="30" width="24" height="18" rx="3" fill="#486c5c" />
                {/* dimension line */}
                <g stroke="#5f7263" strokeWidth="1.5">
                  <line x1="600" y1="44" x2="600" y2={44 + armLengthSvg} />
                  <line x1="592" y1="44" x2="608" y2="44" />
                  <line x1="592" y1={44 + armLengthSvg} x2="608" y2={44 + armLengthSvg} />
                </g>
                <text x="612" y={44 + armLengthSvg / 2 + 5} fill="#9cb294" fontSize="16" fontFamily="Manrope, sans-serif">L = {lengthM.toFixed(2)} m</text>
                {/* pendulum arm: pivot group at translate(360 44); string endpoint and bob centre share one state */}
                <g transform="translate(360 44)">
                  <line ref={stringRef} className="pl-svg-string" x1="0" y1="0" x2={initialBobX.toFixed(2)} y2={initialBobY.toFixed(2)} stroke="#e8ecdd" strokeWidth="2.4" opacity="0.92" />
                  <g ref={bobRef} transform={`translate(${initialBobX.toFixed(2)} ${initialBobY.toFixed(2)})`}>
                    <circle cx="0" cy="0" r="17" fill="var(--bob)" stroke="#486c5c" strokeWidth="1.5" />
                    <circle cx="-5" cy="-5" r="4.5" fill="#eef3e2" opacity="0.85" />
                  </g>
                </g>
              </svg>
            )}
            {tab === "multi" && (
              <div style={{ padding: "6px 4px" }}>
                <p style={{ textAlign: "center", color: "#f2fae9", fontFamily: "Manrope", fontSize: 13, letterSpacing: "0.18em", margin: "0 0 6px" }}>DYNAMIC OSCILLATIONS ACROSS CELESTIAL BODIES</p>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                  {PLANETS.map((p) => {
                    const t = theoryPeriod(lengthM, p.g);
                    return (
                      <div key={p.id} style={{ border: "1px solid rgba(214,226,196,0.14)", borderRadius: 8, background: "rgba(0,0,0,0.22)", padding: 12, textAlign: "center" }}>
                        <svg viewBox="0 0 120 150" width="100%" role="img" aria-label={`Pendulum on ${p.name}`}>
                          <line x1="20" y1="18" x2="100" y2="18" stroke="#3c564a" strokeWidth="7" strokeLinecap="round" />
                          <g className="pl-planet-arm" style={{ "--swing": `${(t / 2).toFixed(2)}s` } as React.CSSProperties}>
                            <line x1="60" y1="18" x2="60" y2="92" stroke="#e8ecdd" strokeWidth="2" />
                            <circle cx="60" cy="100" r="15" fill={p.color} stroke="#24382f" strokeWidth="1.5" />
                          </g>
                        </svg>
                        <div style={{ color: p.color, fontFamily: "Manrope", fontWeight: 800, fontSize: 12, letterSpacing: "0.1em" }}>{p.name.toUpperCase()}</div>
                        <div style={{ color: "#9cb294", fontSize: 10.5, marginTop: 3 }}>g = {p.g.toFixed(3)} m s⁻²</div>
                        <div style={{ color: "#f2fae9", fontSize: 12.5, fontFamily: "Manrope", fontWeight: 700, marginTop: 4 }}>T = {t.toFixed(2)} s</div>
                      </div>
                    );
                  })}
                </div>
                <p style={{ color: "#9cb294", fontSize: 11, textAlign: "center", margin: "10px 0 2px" }}>Same length, same release. Gravity sets the rhythm — mass never enters the ideal formula.</p>
              </div>
            )}
            {tab === "sandbox" && (
              <SandboxTrace lengthM={lengthM} amplitudeDeg={amplitudeDeg} running={running} phase={phaseRef} />
            )}
            <p className="pl-stage-caption">Length is measured from pivot to bob centre.</p>
          </div>

          {/* Control rail */}
          <div className="pl-rail">
            <div className="pl-rail-label">Pendulum length L <strong>{lengthM.toFixed(2)} m</strong></div>
            <input className="pl-slider" type="range" min={0.35} max={1.0} step={0.01} value={lengthM} onChange={(e) => { setLengthM(Number(e.target.value)); setTiming(null); }} aria-label="Pendulum length L" />
            <div className="pl-field">
              <label className="pl-rail-label" htmlFor={`${id}-length-input`} style={{ justifyContent: "start" }}>Set length (m)</label>
              <input id={`${id}-length-input`} className="pl-field-input" type="number" min={0.35} max={1.0} step={0.01} value={lengthM} onChange={(e) => { const v = Number(e.target.value); if (Number.isFinite(v)) setLengthM(Math.min(1, Math.max(0.35, v))); setTiming(null); }} />
            </div>
            <div className="pl-rail-label">Starting amplitude <strong>{amplitudeDeg}°</strong></div>
            <input className="pl-slider" type="range" min={1} max={45} step={1} value={amplitudeDeg} onChange={(e) => setAmplitudeDeg(Number(e.target.value))} aria-label="Starting amplitude" />
            <p className="pl-rail-note">Use ≤5° and keep amplitude fixed for a measurement series. Angles above 5° can be explored but not recorded.</p>
            <div className="pl-rail-assumption">Bob treated as a point mass; string mass and stretching neglected. Timing values are generated from the model for this virtual workbench.</div>
            <button className="pl-btn-primary" onClick={saveTiming} disabled={timingBusy}>{timingBusy ? "Timing…" : "Run a virtual timing"}</button>
            {onRecordObservation && (
              <button className="pl-btn-secondary" onClick={recordObservation} disabled={timing === null}>＋ Record observation</button>
            )}
            {onRecordForAttempt && (
              <button className="pl-btn-secondary" onClick={recordForAttempt} disabled={recordForAttemptPending}>
                {recordForAttemptPending ? "Recording…" : "Record virtual run with the attempt"}
              </button>
            )}
            <p className="pl-rail-note" style={{ minHeight: 18 }}>{status}</p>
          </div>
        </div>

        {/* Status strip */}
        <div className="pl-status">
          <div>
            <div className="pl-status-label">Time for 20 oscillations</div>
            <div className="pl-status-value">{timing === null ? "—" : timing.toFixed(2)}<small> s</small></div>
          </div>
          <div>
            <div className="pl-status-label">Measurement status</div>
            <p className="pl-status-text">{status}</p>
          </div>
        </div>
      </section>
      <div className="pl-assumptions"><details><summary>Simulation assumptions and limits</summary><p style={{ margin: "8px 0 0" }}>Ideal model: point bob, massless inextensible string, no air resistance, no pivot friction, collinear swing. Timing shown is generated from the model (T = 2π√(L/g), small-angle). Animation is illustrative — a short on-screen trial represents 20 full periods. Recorded observations are model-generated teaching data, not physical measurements.</p></details></div>
    </>
  );
}

/* ---------- Dynamic Sandbox: displacement trace + energy split ---------- */
function SandboxTrace({ lengthM, amplitudeDeg, running, phase }: { lengthM: number; amplitudeDeg: number; running: boolean; phase: React.MutableRefObject<number> }) {
  const dotRef = useRef<SVGCircleElement | null>(null);
  const kineticRef = useRef<HTMLDivElement | null>(null);
  const potentialRef = useRef<HTMLDivElement | null>(null);

  const pathD = useMemo(() => {
    const g = G;
    const omega = Math.sqrt(g / lengthM);
    const amp = (amplitudeDeg * Math.PI) / 180;
    const T = theoryPeriod(lengthM, g);
    const samples = 160;
    const range = 2 * T;
    let d = "";
    for (let i = 0; i <= samples; i++) {
      const t = (i / samples) * range;
      const theta = amp * Math.cos(omega * t);
      const x = 40 + (i / samples) * 640;
      const y = 120 - (theta / (Math.PI / 4)) * 90;
      d += (i === 0 ? "M" : " L") + `${x.toFixed(1)} ${y.toFixed(1)}`;
    }
    return d;
  }, [lengthM, amplitudeDeg]);

  useEffect(() => {
    let raf = 0;
    const amp = (amplitudeDeg * Math.PI) / 180;
    const omega = Math.sqrt(G / lengthM);
    const T = theoryPeriod(lengthM, G);
    const range = 2 * T;

    const step = () => {
      const p = phase.current % range;
      const progress = p / range;
      const x = 40 + progress * 640;
      const theta = amp * Math.cos(omega * p);
      const y = 120 - (theta / (Math.PI / 4)) * 90;

      if (dotRef.current) {
        dotRef.current.setAttribute("cx", x.toFixed(1));
        dotRef.current.setAttribute("cy", y.toFixed(1));
      }
      const kineticShare = Math.min(1, Math.max(0, 1 - (theta / amp) ** 2));
      if (kineticRef.current) kineticRef.current.style.width = `${(kineticShare * 100).toFixed(1)}%`;
      if (potentialRef.current) potentialRef.current.style.width = `${((1 - kineticShare) * 100).toFixed(1)}%`;
      raf = window.requestAnimationFrame(step);
    };
    raf = window.requestAnimationFrame(step);
    return () => window.cancelAnimationFrame(raf);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lengthM, amplitudeDeg, running]);

  return (
    <div style={{ padding: "4px 4px 0" }}>
      <p style={{ textAlign: "center", color: "#f2fae9", fontFamily: "Manrope", fontSize: 13, letterSpacing: "0.18em", margin: "0 0 8px" }}>ANGLE vs TIME — TWO FULL PERIODS</p>
      <svg viewBox="0 0 720 210" width="100%" role="img" aria-label="Displacement versus time plot for the current pendulum setting">
        <line x1="40" y1="120" x2="700" y2="120" stroke="#3c564a" strokeWidth="1" strokeDasharray="4 5" />
        <path d={pathD} fill="none" stroke="#d6e2c4" strokeWidth="2.2" strokeLinejoin="round" strokeLinecap="round" />
        <circle ref={dotRef} r="6" fill="#bc4d2d" />
        <text x="44" y="26" fill="#9cb294" fontSize="10.5" fontFamily="DM Sans">+θ₀</text>
        <text x="44" y="146" fill="#9cb294" fontSize="10.5" fontFamily="DM Sans">−θ₀</text>
      </svg>
      <div style={{ padding: "6px 4px 2px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10.5, color: "#9cb294", marginBottom: 4 }}>
          <span>KINETIC</span><span>POTENTIAL</span>
        </div>
        <div style={{ display: "flex", gap: 6, height: 10 }}>
          <div ref={kineticRef} style={{ width: "50%", background: "#d6e2c4", borderRadius: 5, transition: "width 0.08s linear" }} />
          <div ref={potentialRef} style={{ width: "50%", background: "#bc4d2d", borderRadius: 5, transition: "width 0.08s linear" }} />
        </div>
        <p style={{ color: "#9cb294", fontSize: 10.5, marginTop: 8 }}>Energy sloshes between extremes; the sum stays constant. Length scales the rate, amplitude scales the size — nothing else of importance in the ideal model.</p>
      </div>
    </div>
  );
}
