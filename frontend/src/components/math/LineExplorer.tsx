"use client";

import { useMemo, useState } from "react";

const WIDTH = 660;
const HEIGHT = 400;
const X_MIN = -6;
const X_MAX = 6;
const Y_MIN = -10;
const Y_MAX = 18;

const toSvgX = (x: number) => ((x - X_MIN) / (X_MAX - X_MIN)) * WIDTH;
const toSvgY = (y: number) => HEIGHT - ((y - Y_MIN) / (Y_MAX - Y_MIN)) * HEIGHT;

export default function LineExplorer() {
  const [m, setM] = useState(1.5);
  const [b, setB] = useState(2);

  const line = useMemo(() => {
    // Clip y = m·x + b to the visible box at x = X_MIN and X_MAX.
    return { x1: toSvgX(X_MIN), y1: toSvgY(m * X_MIN + b), x2: toSvgX(X_MAX), y2: toSvgY(m * X_MAX + b) };
  }, [m, b]);

  const xIntercept = m !== 0 ? -b / m : null;
  const slopePercent = Math.round(Math.tan(Math.atan(m)) * 100);

  const gridX = [];
  for (let x = X_MIN; x <= X_MAX; x += 1) gridX.push(x);
  const gridY = [];
  for (let y = Y_MIN; y <= Y_MAX; y += 2) gridY.push(y);

  return (
    <div className="lab-panel" style={{ borderColor: "rgba(192,132,252,0.35)" }}>
      <h3 className="lab-panel-title" style={{ color: "var(--subject)" }}>
        Line Explorer — y = mx + b
      </h3>
      <p style={{ margin: "0 0 12px", color: "rgba(22,22,22,0.75)", fontSize: 14 }}>
        Drag m and b. Watch how slope and intercept reshape the line — and
        where it crosses the axes.
      </p>
      <div
        style={{
          borderRadius: 14,
          overflow: "hidden",
          border: "1px solid rgba(22,22,22,0.12)",
          background: "#f6f4ee",
        }}
      >
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} width="100%" role="img" aria-label={`Graph of y equals ${m}x plus ${b}`}>
          {gridX.map((x) => (
            <line key={`gx-${x}`} x1={toSvgX(x)} y1={0} x2={toSvgX(x)} y2={HEIGHT} stroke="rgba(22,22,22,0.08)" strokeWidth={x === 0 ? 0 : 1} />
          ))}
          {gridY.map((y) => (
            <line key={`gy-${y}`} x1={0} y1={toSvgY(y)} x2={WIDTH} y2={toSvgY(y)} stroke="rgba(22,22,22,0.08)" strokeWidth={y === 0 ? 0 : 1} />
          ))}
          {/* axes */}
          <line x1={0} y1={toSvgY(0)} x2={WIDTH} y2={toSvgY(0)} stroke="rgba(22,22,22,0.45)" strokeWidth={1.6} />
          <line x1={toSvgX(0)} y1={0} x2={toSvgX(0)} y2={HEIGHT} stroke="rgba(22,22,22,0.45)" strokeWidth={1.6} />
          {/* axis labels */}
          <text x={WIDTH - 16} y={toSvgY(0) - 8} fill="rgba(22,22,22,0.6)" fontSize="13">x</text>
          <text x={toSvgX(0) + 8} y={14} fill="rgba(22,22,22,0.6)" fontSize="13">y</text>
          {/* the line */}
          <line x1={line.x1} y1={line.y1} x2={line.x2} y2={line.y2} stroke="var(--subject)" strokeWidth={3.4} strokeLinecap="round" />
          {/* y-intercept marker */}
          <circle cx={toSvgX(0)} cy={toSvgY(b)} r={5.5} fill="#16a34a" />
          <text x={toSvgX(0) + 10} y={toSvgY(b) - 10} fill="#16a34a" fontSize="12">b = {b}</text>
        </svg>
      </div>

      <label className="lab-label" htmlFor="slope">
        Slope m: {m.toFixed(2)}
      </label>
      <input id="slope" className="slider" type="range" min={-3} max={3} step={0.1} value={m} onChange={(e) => setM(Number(e.target.value))} />
      <label className="lab-label" htmlFor="intercept">
        Intercept b: {b.toFixed(2)}
      </label>
      <input id="intercept" className="slider" type="range" min={-6} max={6} step={0.25} value={b} onChange={(e) => setB(Number(e.target.value))} />

      <div className="stat-grid" style={{ marginTop: 14 }}>
        <div className="stat-tile">
          <strong>{m >= 0 ? "+" : ""}{m.toFixed(2)}</strong>
          <span>slope (rise / run)</span>
        </div>
        <div className="stat-tile">
          <strong>{b.toFixed(2)}</strong>
          <span>y-intercept</span>
        </div>
        <div className="stat-tile">
          <strong>{xIntercept === null ? "—" : xIntercept.toFixed(2)}</strong>
          <span>x-intercept</span>
        </div>
        <div className="stat-tile">
          <strong>{slopePercent}%</strong>
          <span>angle of incline ≈ tan θ</span>
        </div>
      </div>
      <p style={{ margin: "12px 0 0", fontSize: 14, color: "rgba(22,22,22,0.75)" }}>
        The line is <strong>y = {m.toFixed(2)}x {b >= 0 ? "+" : "−"} {Math.abs(b).toFixed(2)}</strong>.
        {m === 0 && " Zero slope — the line is perfectly flat."}
        {m !== 0 && xIntercept !== null && Math.abs(xIntercept) <= X_MAX && ` It crosses the x-axis at ${xIntercept.toFixed(2)}.`}
      </p>
    </div>
  );
}
