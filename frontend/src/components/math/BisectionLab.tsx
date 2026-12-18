"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";

/**
 * PRITHVI LAB — Bisection Method & Convergence laboratory.
 *
 * Independent implementation guided by the forensic notes on
 * https://www.openstemlab.org/mathematics/bisection-method-root-convergence/
 * Data model (exact): f(x) = x³ − x − 2 on [1, 2]; after k halved brackets
 * Δx_k = 1/2ᵏ, so log₂(Δx_k) = −k and the least-squares fit recovers
 * gradient m = −1.00000 with asymptotic error constant C = 2^m = 0.500.
 */

type Tab = "bisection" | "compare" | "bolzano";

interface Observation {
  id: string;
  k: number;
  width: number;
  log2Width: number;
}

const STORAGE_KEY = "prithvix-bisection-notebook-v1";

const steps = [
  { num: "01", title: "Verification of Bolzano's Intermediate Value Theorem", body: "Verify that f(x) = x³ − x − 2 is continuous on [a₀, b₀] = [1.000, 2.000]. Evaluate endpoints: f(1.0) = (1)³ − 1 − 2 = −2.000 < 0 and f(2.0) = (2)³ − 2 − 2 = +4.000 > 0. Because f(a₀) · f(b₀) = −8.000 < 0, Bolzano's Theorem guarantees at least one real root x* in (1.0, 2.0).", why: "Bolzano is the licence to proceed — without a sign change, bisection is guessing." },
  { num: "02", title: "First Midpoint Evaluation and Sign Determination (k = 1)", body: "Compute initial midpoint c₁ = (a₀ + b₀)/2 = (1.0 + 2.0)/2 = 1.5000. Evaluate f(c₁) = (1.5)³ − 1.5 − 2 = 3.375 − 3.500 = −0.1250 < 0. Because sign(f(c₁)) matches sign(f(a₀)), the root lies in [c₁, b₀]. Update new interval [a₁, b₁] = [1.5000, 2.0000] with span Δx₁ = 0.5000.", why: "The sign test tells you which half to keep; the other half goes, forever." },
  { num: "03", title: "Iterative Bisection across Steps k = 2 to k = 6", body: "Execute subsequent bisection cycles: at k = 2, c₂ = 1.7500, f(c₂) = +1.6094 > 0, yielding [a₂, b₂] = [1.5000, 1.7500], Δx₂ = 0.2500; at k = 3, c₃ = 1.6250, f(c₃) = +0.6660 > 0, yielding [1.5000, 1.6250], Δx₃ = 0.1250; at k = 4, c₄ = 1.5625, f(c₄) = +0.2522 > 0, yielding [1.5000, 1.5625], Δx₄ = 0.0625; at k = 5, c₅ = 1.53125, f(c₅) = +0.0591 > 0, yielding [1.5000, 1.53125], Δx₅ = 0.03125; at k = 6, c₆ = 1.515625, f(c₆) = −0.0340 < 0, yielding [1.515625, 1.53125], Δx₆ = 0.015625.", why: "Each halved bracket doubles your confidence — one bit per iteration, guaranteed." },
  { num: "04", title: "Tabulation of Bracketing Intervals and Error Bounds", body: "Record the iteration step k, left bound a_k, right bound b_k, root estimate c_k, function value f(c_k), bracket width Δx_k = (b₀ − a₀)/2ᵏ, and maximum possible absolute error ε_max = Δx_k / 2 in the observation register.", why: "Tables are the contract: each row is a certified bound, not an estimate." },
  { num: "05", title: "Logarithmic Linearization of Interval Widths", body: "Compute the base-2 logarithm of the bracket width y = log₂(Δx_k) for each step k = 1 to 6. For Δx = [0.5000, 0.2500, 0.1250, 0.0625, 0.03125, 0.015625], the coordinates are y = [−1.000, −2.000, −3.000, −4.000, −5.000, −6.000].", why: "Linearity in log₂ is what makes the convergence constant readable straight off the gradient." },
  { num: "06", title: "Ordinary Least-Squares Regression and Convergence Rate Extraction", body: "Perform ordinary least-squares regression of y = log₂(Δx_k) against x = k. Extract the empirical slope m and intercept b. Verify that m = −1.00000 identically, proving linear convergence with asymptotic error constant C = 2^m = 0.5000 (gain of 1 binary bit of precision per iteration).", why: "The −1.00000 slope is not optional; it is what bisection is, proven in numbers." },
];

const quizItems = [
  { q: "Given an initial bracketing interval [a₀, b₀] = [0.0, 4.0], how many bisection iterations are required to guarantee that the root error is less than 0.001?", options: ["12 iterations", "8 iterations", "16 iterations", "4 iterations"], answer: 0, feedback: "Correct. Need Δxₖ < 0.002, i.e. 4/2ᵏ < 0.002 → k ≥ log₂(2000) ≈ 10.97 → 12 iterations." },
  { q: "What is the order of convergence α and asymptotic error constant C of the standard bisection method?", options: ["α = 1.0 (linear convergence) and C = 0.500", "α = 2.0 (quadratic convergence) and C = 1.000", "α = 1.618 (superlinear convergence) and C = 0.618", "α = 0.5 (sublinear convergence) and C = 2.000"], answer: 0, feedback: "Correct. Δxₖ₊₁ = Δxₖ/2 — exactly one binary bit per iteration, C = 2⁻¹ = 0.5." },
  { q: "Why will the bisection method fail to find the root of f(x) = (x − 3)² on the interval [1.0, 5.0]?", options: ["The function f(x) ≥ 0 for all real x, so f(1.0)·f(5.0) > 0 and no sign change exists across the root", "The derivative f'(3) = 0 is undefined", "The polynomial degree is too low for bisection", "Floating-point round-off causes an arithmetic overflow"], answer: 0, feedback: "Correct. Without a sign change across the root, bisection's core test never fires." },
  { q: "In floating-point arithmetic, why is the formula c = a + (b − a) / 2 preferred over c = (a + b) / 2 for computing the midpoint?", options: ["It avoids potential floating-point overflow when a and b are large positive numbers", "It executes twice as fast on modern CPU pipelines", "It guarantees that f(c) = 0 in a single step", "It converts the method from linear to quadratic convergence"], answer: 0, feedback: "Correct. a + b overflows to Inf for large magnitudes; (b − a)/2 does not." },
];

const f = (x: number) => x * x * x - x - 2;
const TRUE_ROOT = 1.5213797068;

// Exact bisection brackets for f(x) = x³ − x − 2 on [1, 2]
function bisectBracket(k: number): { a: number; b: number; c: number; fc: number; width: number } {
  let a = 1, b = 2;
  for (let i = 1; i <= k; i++) {
    const c = a + (b - a) / 2;
    const fc = f(c);
    if (fc < 0) a = c; else b = c;
  }
  return { a, b, c: a + (b - a) / 2, fc: f(a + (b - a) / 2), width: b - a };
}

const fitLine = (points: Observation[]) => {
  if (points.length < 3) return null;
  const n = points.length;
  const sx = points.reduce((a, p) => a + p.k, 0);
  const sy = points.reduce((a, p) => a + p.log2Width, 0);
  const sxy = points.reduce((a, p) => a + p.k * p.log2Width, 0);
  const sxx = points.reduce((a, p) => a + p.k * p.k, 0);
  const denom = n * sxx - sx * sx;
  if (Math.abs(denom) < 1e-12) return null;
  const m = (n * sxy - sx * sy) / denom;
  const b = (sy - m * sx) / n;
  const meanY = sy / n;
  const ssTot = points.reduce((a, p) => a + (p.log2Width - meanY) ** 2, 0);
  const ssRes = points.reduce((a, p) => a + (p.log2Width - (m * p.k + b)) ** 2, 0);
  const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 0;
  return { m, b, r2, c: Math.pow(2, m) };
};

export default function BisectionLab() {
  const [tab, setTab] = useState<Tab>("bisection");
  const [k, setK] = useState(1);
  const [observations, setObservations] = useState<Observation[]>([]);
  const [computed, setComputed] = useState(false);
  const [width, setWidth] = useState<number | null>(null);
  const [status, setStatus] = useState("Ready to execute k = 1.");
  const [cGuess, setCGuess] = useState("");
  const [cVerdict, setCVerdict] = useState<"idle" | "ok" | "bad">("idle");
  const [quizState, setQuizState] = useState<Record<number, number>>({});

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) setObservations(JSON.parse(raw) as Observation[]);
    } catch { /* ignore */ }
  }, []);
  useEffect(() => {
    try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(observations)); } catch { /* quota */ }
  }, [observations]);

  const compute = useCallback(() => {
    const { width: w } = bisectBracket(k);
    setWidth(w);
    setComputed(true);
    setStatus(`Step k = ${k} computed. Bracket width Δx = ${w.toFixed(6)}.`);
  }, [k]);

  const recordObservation = useCallback(() => {
    if (width === null) return;
    setObservations((prev) => [...prev, { id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, k, width, log2Width: Math.log2(width) }]);
    setComputed(false);
    setWidth(null);
    setStatus(`Observation k = ${k} recorded. Set k for the next step.`);
  }, [width, k]);

  const resetParameters = useCallback(() => {
    setK(1);
    setComputed(false);
    setWidth(null);
    setStatus("Ready to execute k = 1.");
  }, []);

  const removeObservation = useCallback((id: string) => setObservations((prev) => prev.filter((o) => o.id !== id)), []);
  const clearNotebook = useCallback(() => { setObservations([]); setStatus("Notebook cleared."); }, []);

  const exportCsv = useCallback(() => {
    const header = "Iteration Step k (steps),Interval Bracket Width Δx (unitless),Iteration Step k,Base-2 Logarithm of Interval Width log2(Δx)";
    const rows = observations.map((o) => [o.k, o.width.toFixed(6), o.k, o.log2Width.toFixed(6)].join(","));
    const blob = new Blob([[header, ...rows].join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "prithvi-bisection-notebook.csv";
    a.click();
    URL.revokeObjectURL(url);
  }, [observations]);

  const checkCEstimate = () => {
    const guess = Number(cGuess);
    if (!Number.isFinite(guess) || guess <= 0) { setCVerdict("bad"); return; }
    const target = fit ? fit.c : 0.5;
    setCVerdict(Math.abs(guess - target) < 0.02 ? "ok" : "bad");
  };

  const bracket = useMemo(() => bisectBracket(k), [k]);
  const fit = useMemo(() => fitLine(observations), [observations]);

  const mapping = useMemo(() => {
    const xMin = 0.8, xMax = 2.1, yMin = -2.6, yMax = 5.2;
    const W = 720, H = 330;
    return {
      xMin, xMax, yMin, yMax, W, H,
      sx: (x: number) => 40 + ((x - xMin) / (xMax - xMin)) * (W - 80),
      sy: (y: number) => H - 36 - ((y - yMin) / (yMax - yMin)) * (H - 76),
    };
  }, []);

  const curvePath = useMemo(() => {
    const samples = 160;
    let d = "";
    for (let i = 0; i <= samples; i++) {
      const x = mapping.xMin + (i / samples) * (mapping.xMax - mapping.xMin);
      const y = f(x);
      const px = mapping.sx(x), py = mapping.sy(Math.max(mapping.yMin, Math.min(mapping.yMax, y)));
      d += (i === 0 ? "M" : " L") + `${px.toFixed(1)} ${py.toFixed(1)}`;
    }
    return d;
  }, [mapping]);

  return (
    <div className="math-lab pendulum-lab">
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap" />

      <header className="pl-topbar">
        <Link className="pl-back" href="/labzones">← Lab Zones</Link>
        <Wordmark />
        <span className="pl-kicker">Mathematics · Laboratory 01</span>
      </header>

      <section className="pl-hero">
        <p className="pl-kicker" style={{ marginBottom: 8 }}>Laboratory 01 · Mathematics</p>
        <h1>Root-finding and linear error convergence via the bisection method</h1>
        <p>
          Determine the real root of f(x) = x³ − x − 2 = 0 on the initial
          bracketing interval [1.0, 2.0], evaluate interval halving across
          consecutive iterations, and extract the asymptotic error constant
          C = 0.500 through ordinary least-squares regression.
        </p>
        <div className="pl-chips">
          <a className="pl-chip" href="#workbench">Workbench</a>
          <a className="pl-chip" href="#tools">Tools</a>
          <a className="pl-chip" href="#method">Method</a>
          <a className="pl-chip" href="#notebook">Notebook</a>
          <a className="pl-chip" href="#quiz">Check yourself</a>
        </div>
      </section>

      <section className="pl-workbench" id="workbench" aria-label="Interactive workbench">
        <div className="pl-workbench-head">
          <div>
            <div className="pl-workbench-eyebrow">Compute · Converge · Analyse</div>
            <h2>Your virtual mathematics laboratory.</h2>
          </div>
          <button className="pl-reset" onClick={resetParameters}>Reset parameters</button>
        </div>

        <div className="pl-tablist" role="tablist" aria-label="Simulation views">
          <button role="tab" aria-selected={tab === "bisection"} className="pl-tab" onClick={() => setTab("bisection")}>📐 Bisection Iteration & Reduction</button>
          <button role="tab" aria-selected={tab === "compare"} className="pl-tab" onClick={() => setTab("compare")}>📊 Method Comparison</button>
          <button role="tab" aria-selected={tab === "bolzano"} className="pl-tab" onClick={() => setTab("bolzano")}>⚡ Bolzano & Stability</button>
        </div>

        <div className="pl-workbench-body">
          <div className="pl-stage">
            {tab === "bisection" && (
              <div className="pl-plot-container">
                <svg viewBox={`0 0 ${mapping.W} ${mapping.H}`} role="img" aria-label="Function plot with bracketing interval narrowing">
                  <rect className="pl-plot-bg" x="0" y="0" width={mapping.W} height={mapping.H} rx="8" />
                  {/* gridlines */}
                  {[-2, -1, 0, 1, 2, 3, 4, 5].map((y) => (
                    <line key={`gy${y}`} className="pl-plot-grid" x1={40} x2={mapping.W - 40} y1={mapping.sy(y)} y2={mapping.sy(y)} />
                  ))}
                  {[1, 1.25, 1.5, 1.75, 2].map((x) => (
                    <line key={`gx${x}`} className="pl-plot-grid" x1={mapping.sx(x)} x2={mapping.sx(x)} y1={mapping.sy(mapping.yMin)} y2={mapping.sy(mapping.yMax)} />
                  ))}
                  {/* axes */}
                  <line className="pl-plot-axis" x1={40} x2={mapping.W - 40} y1={mapping.sy(0)} y2={mapping.sy(0)} />
                  <line className="pl-plot-axis" x1={mapping.sx(1)} x2={mapping.sx(1)} y1={30} y2={mapping.H - 36} />
                  {/* x-axis labels */}
                  {[1, 1.25, 1.5, 1.75, 2].map((x) => (
                    <text key={`tx${x}`} className="pl-plot-text" x={mapping.sx(x)} y={mapping.H - 20} textAnchor="middle">{x.toFixed(2)}</text>
                  ))}
                  <text className="pl-plot-text" x={mapping.sx(1.55)} y={mapping.H - 6} textAnchor="middle" style={{ fill: "#cbd5e1", fontWeight: 700 }}>x</text>
                  <text className="pl-plot-text" x={14} y={mapping.sy(4.75)} style={{ fill: "#cbd5e1", fontWeight: 700 }}>f(x)</text>
                  {/* true root */}
                  <line className="pl-plot-root" x1={mapping.sx(TRUE_ROOT)} x2={mapping.sx(TRUE_ROOT)} y1={30} y2={mapping.H - 36} />
                  <circle className="pl-plot-root-dot" cx={mapping.sx(TRUE_ROOT)} cy={mapping.sy(0)} r="4" />
                  <text className="pl-plot-text-bright" x={mapping.sx(TRUE_ROOT) + 6} y={44}>Root x*</text>
                  {/* bracket region for step k */}
                  <rect className="pl-plot-bracket" x={mapping.sx(bracket.a)} y={30} width={Math.max(2, mapping.sx(bracket.b) - mapping.sx(bracket.a))} height={mapping.H - 66} />
                  <line className="pl-plot-bracket-line" x1={mapping.sx(bracket.a)} x2={mapping.sx(bracket.a)} y1={30} y2={mapping.H - 36} />
                  <line className="pl-plot-bracket-line" x1={mapping.sx(bracket.b)} x2={mapping.sx(bracket.b)} y1={30} y2={mapping.H - 36} />
                  <line className="pl-plot-bracket-line" x1={mapping.sx(bracket.c)} x2={mapping.sx(bracket.c)} y1={30} y2={mapping.H - 36} strokeDasharray="3 3" stroke="#f2deb3" />
                  <circle className="pl-plot-mid" cx={mapping.sx(bracket.c)} cy={mapping.sy(f(bracket.c))} r="5" />
                  {/* curve */}
                  <path className="pl-plot-curve" d={curvePath} />
                  {/* bracket labels */}
                  <text className="pl-plot-text" x={mapping.sx(bracket.a)} y={mapping.H - 40} textAnchor="middle" style={{ fill: "#a5b4fc" }}>a_{k}</text>
                  <text className="pl-plot-text" x={mapping.sx(bracket.b)} y={mapping.H - 40} textAnchor="middle" style={{ fill: "#a5b4fc" }}>b_{k}</text>
                  <text className="pl-plot-text" x={mapping.sx(bracket.c)} y={mapping.sy(f(bracket.c)) - 8} textAnchor="middle" style={{ fill: "#fbbf24" }}>c_{k}</text>
                </svg>
                <div className="pl-telemetry" style={{ margin: "10px 12px 0" }}>
                  <div className="pl-telemetry-title">Computation Telemetry</div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">Step k</span><span className="pl-telemetry-val">{k}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">aₖ</span><span className="pl-telemetry-val">{bracket.a.toFixed(6)}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">bₖ</span><span className="pl-telemetry-val">{bracket.b.toFixed(6)}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">cₖ = (aₖ + bₖ)/2</span><span className="pl-telemetry-val accent">{bracket.c.toFixed(6)}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">f(cₖ)</span><span className="pl-telemetry-val">{bracket.fc >= 0 ? "+" : ""}{bracket.fc.toFixed(6)}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">Δxₖ = bₖ − aₖ</span><span className="pl-telemetry-val accent">{bracket.width.toFixed(6)}</span></div>
                  <div className="pl-telemetry-row"><span className="pl-telemetry-key">log₂(Δxₖ)</span><span className="pl-telemetry-val">{Math.log2(bracket.width).toFixed(6)}</span></div>
                </div>
              </div>
            )}

            {tab === "compare" && (
              <div className="pl-method-cmp">
                {[
                  { family: "Halley / Cubic Acceleration", name: "Halley's method, extr. acceleration", a: "3.000", sub: "(Cubic)", tp: "5× throughput", sel: false },
                  { family: "Newton-Raphson", name: "Newton-Raphson / Bairstow / Steffensen", a: "2.000", sub: "(Quadratic)", tp: "4× throughput", sel: false },
                  { family: "Secant Family", name: "Bisection / Brent-Dekker / Muller / Secant √φ", a: "1.618 – 1.839", sub: "(Superlinear)", tp: "3× throughput", sel: false },
                  { family: "Bisection & Banach", name: "Bisection & Banach contraction mapping", a: "1.000", sub: "(Linear, C = 0.5)", tp: "1× throughput", sel: true },
                ].map((m, i) => (
                  <div key={i} className={`pl-method-card${m.sel ? " selected" : ""}`}>
                    <div className="pl-method-family">{m.family}</div>
                    <div className="pl-method-name">{m.name}</div>
                    <div className="pl-method-alpha">α = {m.a} <small>{m.sub}</small></div>
                    <div className="pl-method-throughput">{m.tp}</div>
                    {m.sel && <div className="pl-method-throughput" style={{ color: "#c7d2fe" }}>Selected method · C = 0.500</div>}
                  </div>
                ))}
                <p className="pl-rail-note" style={{ gridColumn: "1 / -1", textAlign: "center" }}>Bisection never overshoots and always halves the bracket — one binary bit per iteration, guaranteed, unlike Newton near a double root.</p>
              </div>
            )}

            {tab === "bolzano" && (
              <div className="pl-bolzano">
                <div style={{ padding: "4px 4px 0" }}>
                  <p style={{ textAlign: "center", color: "#e0e7ff", fontFamily: "Manrope", fontSize: 12, letterSpacing: "0.18em", margin: "0 0 10px" }}>BOLZANO'S THEOREM — SIGN CHECK ON [1, 2]</p>
                  <div className="pl-bolzano-sign">
                    <div className="pl-sign-chip neg"><div className="pl-sign-label">f(1.0)</div><div className="pl-sign-val">−2.000</div></div>
                    <div className="pl-sign-chip pos"><div className="pl-sign-label">f(2.0)</div><div className="pl-sign-val">+4.000</div></div>
                  </div>
                  <div className="pl-ivt-banner">
                    f(1.0) · f(2.0) = −8.000 &lt; 0 → Bolzano's Intermediate Value Theorem guarantees ≥ one real root x* in (1.0, 2.0). x* ≈ 1.5214.
                  </div>
                  <div className="pl-rail-note" style={{ marginTop: 10 }}>
                    The function is continuous and monotonically increasing on [1, 2] (f′(x) = 3x² − 1 &gt; 0), so the root is unique. Bisection finds it with certainty — Newton may oscillate, regula falsi may stall.
                  </div>
                </div>
                <div className="pl-rail" style={{ justifyContent: "center" }}>
                  <div className="pl-rail-label" style={{ fontSize: 10 }}>Numerical Stability & Conditioning</div>
                  {[
                    ["Machine epsilon ε_mach", "2.220446 × 10⁻¹⁶ (IEEE 754 64-bit)", "Every comparison is made at this floor"],
                    ["Lipschitz bound L ≤ 0.167", "f′ max on [1,2] is 11", "Stability: convergent, no escape"],
                    ["Target parameter", "0.500 (Asymptotic error constant C)", "Two divisions per bit of gain"],
                    ["Error propagation", "Halved deterministically each step", "No quadratic blow-up possible"],
                  ].map(([title, note, tag], i) => (
                    <div key={i} className="pl-stability-item">
                      <div className="pl-stability-title">{title}</div>
                      <div className="pl-stability-note">{note}</div>
                      <div className="pl-stability-tag">{tag}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
            <p className="pl-stage-caption">Mathematical operations are computed deterministically using 64-bit IEEE 754 precision.</p>
          </div>

          <div className="pl-rail">
            <div className="pl-rail-label">Iteration step k <strong>{k} steps</strong></div>
            <input className="pl-slider" type="range" min={1} max={6} step={1} value={k} onChange={(e) => { setK(Number(e.target.value)); setComputed(false); setWidth(null); setStatus(`Ready to execute k = ${e.target.value}.`); }} aria-label="Iteration step k" />
            <div className="pl-field">
              <label className="pl-rail-label" htmlFor="bisection-k-input" style={{ justifyContent: "start" }}>Set k (steps)</label>
              <input id="bisection-k-input" className="pl-field-input" type="number" min={1} max={6} step={1} value={k} onChange={(e) => { const v = Number(e.target.value); if (Number.isFinite(v)) setK(Math.min(6, Math.max(1, Math.round(v)))); setComputed(false); setWidth(null); }} />
            </div>
            <p className="pl-rail-note">Test function: continuous cubic polynomial f(x) = x³ − x − 2 on the initial bracket [1.0, 2.0]. Every bracketed step halves Δx.</p>
            <button className="pl-btn-primary" onClick={compute} disabled={computed}>Interval Bracket Width Δxₖ</button>
            <button className="pl-btn-secondary" onClick={recordObservation} disabled={!computed}>＋ Record observation</button>
            <p className="pl-rail-note" style={{ minHeight: 18 }}>
              {computed && width !== null ? `Δx = ${width.toFixed(6)} (log₂ Δx = ${Math.log2(width).toFixed(4)})` : status}
            </p>
          </div>
        </div>

        <div className="pl-status">
          <div>
            <div className="pl-status-label">Interval bracket width Δxₖ</div>
            <div className="pl-status-value">{width === null ? "—" : width.toFixed(6)}<small> </small></div>
          </div>
          <div>
            <div className="pl-status-label">Computation status</div>
            <p className="pl-status-text">{status}</p>
          </div>
        </div>
      </section>
      <div className="pl-assumptions"><details><summary>Numerical assumptions and limits</summary><p style={{ margin: "8px 0 0" }}>ε_mach ≈ 2.22 × 10⁻¹⁶ (IEEE 754 double). Bisection requires a sign change across [a₀, b₀]; it is not defined for tangential roots. Δxₖ = (b₀ − a₀)/2ᵏ exactly in exact arithmetic; the observed log₂(Δxₖ) = −k up to rounding. Root x* = 1.5213797… (Cardano closed form).</p></details></div>

      <section className="pl-section" id="tools" aria-labelledby="bisection-tools">
        <p className="pl-section-kicker">Computational tools & numerical modules</p>
        <h2 id="bisection-tools" className="pl-section-title">The six things that make this exact.</h2>
        <div className="pl-cards">
          <article className="pl-card"><h3>High-Precision IEEE 754 Double-Precision Arithmetic Unit</h3><p>Executes 64-bit floating-point interval arithmetic with 53 bits of mantissa precision (machine epsilon ε_mach ≈ 2.22 × 10⁻¹⁶) to prevent round-off accumulation during repeated interval division.</p></article>
          <article className="pl-card"><h3>Dynamic Continuous Function Evaluator and Sign Detector</h3><p>Computes polynomial values f(c) = c³ − c − 2 and evaluates the Bolzano condition sign(f(a)) · sign(f(c)) &lt; 0 to direct interval updates.</p></article>
          <article className="pl-card"><h3>Bisection Interval Halving Coordinate Register</h3><p>Tracks the active left bound a_k, right bound b_k, midpoint c_k = (a_k + b_k)/2, and interval span Δx_k = b_k − a_k across iteration sequences.</p></article>
          <article className="pl-card"><h3>Asymptotic Convergence Rate and Error Log Analyzer</h3><p>Computes consecutive error ratios e_{k+1}/e_k and linearizes logarithmic interval widths log₂(Δx_k) to extract empirical convergence constants.</p></article>
          <article className="pl-card"><h3>Interactive Function Plotter and Root Bracketing Canvas</h3><p>Renders high-resolution SVG curves of f(x) alongside animated vertical bracketing bounds [a_k, b_k] and midpoint markers c_k.</p></article>
          <article className="pl-card"><h3>Verification Matrix and Cardano Analytical Reference Benchmark</h3><p>Supplies the closed-form algebraic root x* = (1 + √19/27)^(1/3) + (1 − √19/27)^(1/3) ≈ 1.5213797 to evaluate absolute true error.</p></article>
        </div>
      </section>

      <section className="pl-section" id="method" aria-labelledby="bisection-method">
        <p className="pl-section-kicker">Follow the method</p>
        <h2 id="bisection-method" className="pl-section-title">A reason behind every step.</h2>
        <p className="pl-section-sub">Determine the real root of f(x) = x³ − x − 2 = 0 on [1.0, 2.0] using the bisection method. Standardized input settings: 1.0, 2.0, 3.0, 4.0, 5.0, 6.0 steps.</p>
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

      <section className="pl-section" id="notebook" aria-labelledby="bisection-notebook-title">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", gap: 16, flexWrap: "wrap" }}>
          <div>
            <p className="pl-section-kicker">Your notebook · {observations.length} observation{observations.length === 1 ? "" : "s"}</p>
            <h2 id="bisection-notebook-title" className="pl-section-title">Turn computation into insight.</h2>
          </div>
          <span className="pl-rail-note" style={{ color: "var(--muted)" }}>Virtual workbench · observations saved locally in this browser</span>
        </div>

        <div className="pl-notebook-grid">
          <div className="pl-chart-card">
            <div className="pl-chart-title">Measured observations and fitted asymptotic graph</div>
            <Log2WidthChart observations={observations} />
            <p style={{ color: "var(--muted)", fontSize: 11, margin: "10px 0 0" }}>Points are your recorded observations. The solid regression line validates Bisection Method & Convergence mathematical scaling.</p>
          </div>
          <div className="pl-fit-card">
            <div className="pl-chart-title">Linear asymptotic fit · y = mx + b</div>
            {fit ? (
              <>
                <div className="pl-fit-formula">log₂(Δxₖ) = m·k + b ⇒ C = 2ᵐ</div>
                <dl className="pl-fit-readout">
                  <div><dt>Gradient m</dt><dd>{fit.m.toFixed(4)}</dd></div>
                  <div><dt>Intercept b</dt><dd>{fit.b.toFixed(4)}</dd></div>
                  <div><dt>R²</dt><dd>{fit.r2.toFixed(6)}</dd></div>
                  <div><dt>Asymptotic error constant C</dt><dd>{fit.c.toFixed(4)}</dd></div>
                </dl>
                <p className="pl-fit-empty">Reference C = 0.5000 (linear convergence, one binary bit per step). Intercept ≈ 0 confirms exact halving.</p>
              </>
            ) : (
              <p className="pl-fit-empty">Record at least three distinct observations to fit an asymptotic line and calculate the asymptotic error constant C.<br /><br /><strong>log₂(Δxₖ) = −1.000 · k + 0.000 ⟹ C = 2⁻¹ = 0.500</strong></p>
            )}
          </div>
        </div>

        <div className="pl-table-wrap">
          <table className="pl-table">
            <thead>
              <tr><th>#</th><th>Iteration step k (steps)</th><th>Interval bracket width Δx (unitless)</th><th>Iteration step k</th><th>log₂(Δx)</th><th>Remove</th></tr>
            </thead>
            <tbody>
              {observations.length === 0 ? (
                <tr><td colSpan={6} className="pl-empty-row">No readings yet. Execute a computation and record it.</td></tr>
              ) : observations.map((o, index) => (
                <tr key={o.id}>
                  <td>{index + 1}</td>
                  <td>{o.k}</td>
                  <td>{o.width.toFixed(6)}</td>
                  <td>{o.k}</td>
                  <td>{o.log2Width.toFixed(4)}</td>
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
            <label className="pl-rail-label" htmlFor="c-estimate" style={{ color: "var(--muted)" }}>Your estimate of asymptotic error constant C</label>
            <input id="c-estimate" className="pl-field-input" style={{ width: 160, marginTop: 6, background: "#fff" }} type="number" inputMode="decimal" step={0.001} placeholder="e.g. 0.5" value={cGuess} onChange={(e) => { setCGuess(e.target.value); setCVerdict("idle"); }} />
            <div className={`pl-gcheck-status ${cVerdict === "ok" ? "ok" : cVerdict === "bad" ? "bad" : ""}`}>
              {cVerdict === "ok" ? "Within tolerance — bisection's 0.500, exactly as derived." : cVerdict === "bad" ? "Not quite. Check your slope or your log base." : ""}
            </div>
          </div>
          <button className="pl-btn-primary" onClick={checkCEstimate} disabled={!cGuess.trim()}>Check calculation</button>
        </div>
      </section>

      <section className="pl-section" id="quiz" aria-labelledby="bisection-quiz-title">
        <p className="pl-section-kicker">Check your understanding</p>
        <h2 id="bisection-quiz-title" className="pl-section-title">Explain what the metrics mean.</h2>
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
                  {answered ? (correct ? item.feedback : "Not quite — revisit the theory and retry.") : ""}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      <footer className="pl-footer">
        <div><strong>prithvi&nbsp;lab.</strong><br /><span>Deterministic numerical model · original build informed by the forensic notes</span></div>
        <Link href="/labzones/math">All maths explorers →</Link>
      </footer>
    </div>
  );
}

function Log2WidthChart({ observations }: { observations: Observation[] }) {
  const width = 640, height = 300;
  const pad = { top: 16, right: 20, bottom: 34, left: 50 };

  const { xMin, xMax, yMin, yMax } = useMemo(() => {
    if (observations.length === 0) return { xMin: 0.6, xMax: 6.4, yMin: -6.5, yMax: 0 };
    const xs = observations.map((o) => o.k);
    const ys = observations.map((o) => o.log2Width);
    return { xMin: Math.max(0.6, Math.min(...xs) - 0.4), xMax: Math.min(6.4, Math.max(...xs) + 0.4), yMin: Math.max(-7, Math.min(...ys) - 0.6), yMax: Math.min(0.3, Math.max(...ys) + 0.6) };
  }, [observations]);

  const sx = (x: number) => pad.left + ((x - xMin) / (xMax - xMin)) * (width - pad.left - pad.right);
  const sy = (y: number) => height - pad.bottom - ((y - yMin) / (yMax - yMin)) * (height - pad.top - pad.bottom);
  const fit = fitLine(observations);
  const ticks = 6;

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Scatter plot of log2 bracket width versus iteration step">
      {Array.from({ length: ticks + 1 }, (_, i) => {
        const y = yMin + ((yMax - yMin) / ticks) * i;
        return (
          <g key={`y${i}`}>
            <line x1={pad.left} x2={width - pad.right} y1={sy(y)} y2={sy(y)} stroke="#e6e4d5" strokeWidth="1" />
            <text x={pad.left - 8} y={sy(y) + 4} textAnchor="end" fontSize="9.5" fill="#748078">{y.toFixed(1)}</text>
          </g>
        );
      })}
      {Array.from({ length: ticks + 1 }, (_, i) => {
        const x = xMin + ((xMax - xMin) / ticks) * i;
        return (
          <g key={`x${i}`}>
            <line x1={sx(x)} x2={sx(x)} y1={pad.top} y2={height - pad.bottom} stroke="#eceade" strokeWidth="1" />
            <text x={sx(x)} y={height - pad.bottom + 16} textAnchor="middle" fontSize="9.5" fill="#748078">{Math.round(x)}</text>
          </g>
        );
      })}
      <text x={width / 2} y={height - 2} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope">Iteration step k</text>
      <text x={16} y={height / 2} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope" transform={`rotate(-90 16 ${height / 2})`}>log₂(Δx_k)</text>

      {fit && (
        <line x1={sx(xMin)} x2={sx(xMax)} y1={sy(fit.m * xMin + fit.b)} y2={sy(fit.m * xMax + fit.b)} stroke="#bc4d2d" strokeWidth="2" strokeDasharray="6 5" opacity="0.9" />
      )}
      {observations.map((o) => (
        <circle key={o.id} cx={sx(o.k)} cy={sy(o.log2Width)} r="6" fill="#bc4d2d" stroke="#f7f6f0" strokeWidth="1.5" />
      ))}
      {observations.length === 0 && (
        <text x={width / 2} y={height / 2} textAnchor="middle" fontSize="12" fill="#748078">Your observations will appear here.</text>
      )}
    </svg>
  );
}
