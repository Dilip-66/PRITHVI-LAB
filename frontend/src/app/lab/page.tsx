"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

const PendulumViewer = dynamic(
  () => import("@/components/PendulumViewer"),
  {
    ssr: false,
    loading: () => (
      <div className="lab__threed" style={{ display: "grid", placeItems: "center" }}>
        <span style={{ color: "#94a3b8", fontSize: 13 }}>Loading 3D lab…</span>
      </div>
    ),
  },
);

type Comparison = {
  source: string;
  available: boolean;
  period_s: number | null;
  absolute_difference_s: number | null;
  percentage_error_percent: number | null;
};

type Experiment = {
  trial_periods_s: number[];
  average_period_s: number;
  frequency_hz: number;
  number_of_trials: number;
  standard_deviation_s: number | null;
  standard_error_s: number | null;
  relative_uncertainty_percent: number | null;
};

type Payload = {
  inputs: {
    length_m: number;
    gravity_m_s2: number;
    amplitude_deg: number;
    oscillations_per_trial: number;
  };
  theory: { period_s: number; frequency_hz: number; model: string };
  simulation: { period_s: number; amplitude_deg: number; step_seconds: number };
  experiment: Experiment | null;
  comparison: {
    reference: { source: string; period_s: number };
    comparisons: { simulation: Comparison; experiment: Comparison };
  };
};

const GRAVITY_PRESETS = [
  { label: "Earth", value: 9.81 },
  { label: "Mars", value: 3.71 },
  { label: "Moon", value: 1.62 },
] as const;

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

const DEG = Math.PI / 180;

function periodFromSeries(length: number, gravity: number, amplitudeDeg: number) {
  const theta = amplitudeDeg * DEG;
  const t0 = 2 * Math.PI * Math.sqrt(length / gravity);
  const correction =
    1 +
    (theta * theta) / 16 +
    (11 * theta ** 4) / 3072 +
    (173 * theta ** 6) / 737280;
  return t0 * correction;
}

function computeLocally(
  length: number,
  gravity: number,
  amplitudeDeg: number,
  trialTimes: number[],
  oscillations: number,
): Payload {
  const theory = 2 * Math.PI * Math.sqrt(length / gravity);
  const simulated = periodFromSeries(length, gravity, amplitudeDeg);

  const periods = trialTimes
    .filter((value) => Number.isFinite(value) && value > 0)
    .map((value) => value / oscillations);

  const average = periods.reduce((sum, value) => sum + value, 0) / periods.length;
  const variance =
    periods.length > 1
      ? periods.reduce((sum, value) => sum + (value - average) ** 2, 0) /
        (periods.length - 1)
      : 0;
  const standardDeviation = periods.length > 1 ? Math.sqrt(variance) : null;
  const standardError =
    standardDeviation === null
      ? null
      : standardDeviation / Math.sqrt(periods.length);

  const experiment: Experiment = {
    trial_periods_s: periods,
    average_period_s: average,
    frequency_hz: 1 / average,
    number_of_trials: periods.length,
    standard_deviation_s: standardDeviation,
    standard_error_s: standardError,
    relative_uncertainty_percent:
      standardError === null ? null : (standardError / average) * 100,
  };

  const compare = (
    source: string,
    period: number | null,
  ): Comparison => {
    if (period === null) {
      return {
        source,
        available: false,
        period_s: null,
        absolute_difference_s: null,
        percentage_error_percent: null,
      };
    }
    const difference = Math.abs(period - theory);
    return {
      source,
      available: true,
      period_s: period,
      absolute_difference_s: difference,
      percentage_error_percent: (difference / theory) * 100,
    };
  };

  return {
    inputs: {
      length_m: length,
      gravity_m_s2: gravity,
      amplitude_deg: amplitudeDeg,
      oscillations_per_trial: oscillations,
    },
    theory: { period_s: theory, frequency_hz: 1 / theory, model: "T = 2π√(L/g)" },
    simulation: {
      period_s: simulated,
      amplitude_deg: amplitudeDeg,
      step_seconds: 0,
    },
    experiment,
    comparison: {
      reference: { source: "theoretical", period_s: theory },
      comparisons: {
        simulation: compare("simulation", simulated),
        experiment: compare("experiment", average),
      },
    },
  };
}

export default function LabPage() {
  const [length, setLength] = useState(1);
  const [gravity, setGravity] = useState<number>(9.81);
  const [amplitude, setAmplitude] = useState(15);
  const [oscillations] = useState(10);
  const [trials, setTrials] = useState<string[]>([]);
  const [result, setResult] = useState<Payload | null>(null);
  const [status, setStatus] = useState<"checking" | "live" | "local">("checking");
  const [view, setView] = useState<"sim" | "3d">("sim");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [theta, setTheta] = useState(amplitude * DEG);

  const startedAt = useRef<number>(0);
  const frame = useRef<number>(0);

  const period = result?.simulation.period_s ?? 2 * Math.PI * Math.sqrt(length / gravity);

  useEffect(() => {
    startedAt.current = performance.now();
    const loop = (now: number) => {
      const elapsed = (now - startedAt.current) / 1000;
      setTheta(amplitude * DEG * Math.cos((2 * Math.PI * elapsed) / period));
      frame.current = requestAnimationFrame(loop);
    };
    frame.current = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(frame.current);
  }, [period, amplitude]);

  const run = useCallback(async (override?: number[]) => {
    setPending(true);
    setError(null);

    const numbers =
      override ?? trials.map((value) => Number.parseFloat(value));
    const oscillationCount = oscillations;

    const fallback = () =>
      setResult(
        computeLocally(length, gravity, amplitude, numbers, oscillationCount),
      );

    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 1800);

      const response = await fetch(`${API_BASE}/api/v1/pendulum/simulate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          length_m: length,
          gravity_m_s2: gravity,
          amplitude_deg: amplitude,
          trial_times_s: numbers,
          oscillations_per_trial: oscillationCount,
        }),
        signal: controller.signal,
      });
      clearTimeout(timer);

      if (!response.ok) {
        throw new Error(`API responded ${response.status}`);
      }

      setResult((await response.json()) as Payload);
      setStatus("live");
    } catch {
      fallback();
      setStatus("local");
    } finally {
      setPending(false);
    }
  }, [amplitude, gravity, length, oscillations, trials]);


  const scaled = Math.min(90 + 150 * length, 380);
  const pivot = { x: 320, y: 70 };
  const bob = {
    x: pivot.x + Math.sin(theta) * scaled,
    y: pivot.y + Math.cos(theta) * scaled,
  };

  const metrics = useMemo(() => {
    if (!result) return [];
    const experiment = result.experiment;
    const rows = [
      {
        label: "Theoretical period",
        value: result.theory.period_s.toFixed(4),
        unit: "s",
        hint: result.theory.model,
      },
      {
        label: "Simulated period (large angle)",
        value: result.simulation.period_s.toFixed(4),
        unit: "s",
        hint: `${result.simulation.amplitude_deg.toFixed(0)}° release, RK4`,
      },
      {
        label: "Frequency",
        value: result.theory.frequency_hz.toFixed(4),
        unit: "Hz",
        hint: "f = 1 / T",
      },
    ];

    if (experiment) {
      rows.push(
        {
          label: "Measured average period",
          value: experiment.average_period_s.toFixed(4),
          unit: "s",
          hint: `${experiment.number_of_trials} trials × ${result.inputs.oscillations_per_trial} oscillations`,
        },
        {
          label: "Repeatability (std dev)",
          value: experiment.standard_deviation_s?.toFixed(4) ?? "—",
          unit: "s",
          hint:
            experiment.relative_uncertainty_percent === null
              ? "needs 2+ trials"
              : `${experiment.relative_uncertainty_percent.toFixed(2)}% relative uncertainty`,
        },
      );
    }

    return rows;
  }, [result]);

  return (
    <main className="lab">
      <div className="lab__bar">
        <div className="lab__brand">
          <strong>PRITHVI LAB</strong>
          <span>Virtual Pendulum Experiment</span>
        </div>
        <div className="lab__spacer" />
        <span
          className={`lab__chip ${
            status === "live"
              ? "lab__chip--live"
              : status === "local"
                ? "lab__chip--offline"
                : ""
          }`}
        >
          <i />
          {status === "live"
            ? "FastAPI engine connected"
            : status === "local"
              ? "Local engine (API offline)"
              : "Connecting…"}
        </span>
        <Link className="lab__back" href="/">
          ← Back to site
        </Link>
      </div>

      <div className="lab__grid">
        <section className="lab__panel">
          <h2>Experiment setup</h2>

          <div className="lab__field">
            <label htmlFor="length">
              Pendulum length <b>{length.toFixed(2)} m</b>
            </label>
            <input
              id="length"
              type="range"
              min={0.2}
              max={2}
              step={0.05}
              value={length}
              onChange={(event) => setLength(Number(event.target.value))}
            />
          </div>

          <div className="lab__field">
            <label htmlFor="amplitude">
              Release angle <b>{amplitude.toFixed(0)}°</b>
            </label>
            <input
              id="amplitude"
              type="range"
              min={2}
              max={60}
              step={1}
              value={amplitude}
              onChange={(event) => setAmplitude(Number(event.target.value))}
            />
          </div>

          <div className="lab__field">
            <label>
              Gravity <b>{gravity.toFixed(2)} m/s²</b>
            </label>
            <div className="lab__presets">
              {GRAVITY_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  data-active={gravity === preset.value}
                  onClick={() => setGravity(preset.value)}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="lab__field">
            <label>
              Stopwatch trials <b>× {oscillations} swings</b>
            </label>
            <div className="lab__trials">
              {trials.map((value, index) => (
                <input
                  key={index}
                  aria-label={`Trial ${index + 1} time in seconds`}
                  inputMode="decimal"
                  value={value}
                  onChange={(event) => {
                    const next = [...trials];
                    next[index] = event.target.value;
                    setTrials(next);
                  }}
                />
              ))}
            </div>
            <p className="lab__hint">
              Time 10 oscillations, divide by 10, then compare with the theory.
            </p>
          </div>

          <button className="lab__run" onClick={() => void run()} disabled={pending}>
            {pending ? "Running…" : "Run experiment"}
          </button>

          {error ? <p className="lab__error">{error}</p> : null}
          <p className="lab__formula">
            Theory: <code>T = 2π√(L/g)</code>
            <br />
            Simulation integrates <code>θ″ = −(g/L)·sin θ</code> (RK4).
          </p>
        </section>

        <section className="lab__stage">
          <div className="lab__stagebar">
            <button
              type="button"
              className="lab__tab"
              data-active={view === "sim"}
              onClick={() => setView("sim")}
            >
              2D simulation
            </button>
            <button
              type="button"
              className="lab__tab"
              data-active={view === "3d"}
              onClick={() => setView("3d")}
            >
              3D lab model
            </button>
            <span className="lab__stagehint">
              angle θ = {(theta / DEG).toFixed(1)}°
            </span>
          </div>

          {view === "sim" ? (
            <div className="lab__canvas">
              <svg viewBox="0 0 640 560" role="img" aria-label="Animated simple pendulum">
                <defs>
                  <linearGradient id="rod" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#dbeafe" />
                    <stop offset="100%" stopColor="#64748b" />
                  </linearGradient>
                  <radialGradient id="bob" cx="35%" cy="30%" r="70%">
                    <stop offset="0%" stopColor="#a5f3fc" />
                    <stop offset="55%" stopColor="#22d3ee" />
                    <stop offset="100%" stopColor="#0e7490" />
                  </radialGradient>
                </defs>

                <line
                  x1={pivot.x - 150}
                  y1={pivot.y}
                  x2={pivot.x + 150}
                  y2={pivot.y}
                  stroke="#334155"
                  strokeWidth={8}
                  strokeLinecap="round"
                />
                <circle cx={pivot.x} cy={pivot.y} r={7} fill="#94a3b8" />

                <line
                  x1={pivot.x}
                  y1={pivot.y}
                  x2={pivot.x}
                  y2={pivot.y + scaled + 30}
                  stroke="#1e293b"
                  strokeDasharray="5 7"
                />

                <path
                  d={`M ${pivot.x} ${pivot.y + 70} A 70 70 0 0 1 ${
                    pivot.x + Math.sin(theta) * 70
                  } ${pivot.y + Math.cos(theta) * 70}`}
                  fill="none"
                  stroke="rgba(34,211,238,0.45)"
                  strokeWidth={2}
                />

                <line
                  x1={pivot.x}
                  y1={pivot.y}
                  x2={bob.x}
                  y2={bob.y}
                  stroke="url(#rod)"
                  strokeWidth={3}
                />

                <circle cx={bob.x} cy={bob.y} r={26} fill="rgba(34,211,238,0.16)" />
                <circle cx={bob.x} cy={bob.y} r={17} fill="url(#bob)" />
                <circle cx={bob.x - 5} cy={bob.y - 6} r={4} fill="rgba(255,255,255,0.65)" />

                <text x={pivot.x + 14} y={pivot.y + scaled * 0.55} fill="#64748b" fontSize={13}>
                  L = {length.toFixed(2)} m
                </text>
                <text x={pivot.x} y={pivot.y + scaled + 60} fill="#94a3b8" fontSize={13} textAnchor="middle">
                  g = {gravity.toFixed(2)} m/s²
                </text>
              </svg>

              <div className="lab__readout">
                <span>Period T</span>
                <b>{period.toFixed(3)} s</b>
              </div>
            </div>
          ) : (
            <div className="lab__threed">
              <PendulumViewer />
            </div>
          )}
        </section>

        <section className="lab__panel lab__results">
          <h2>Live results</h2>

          {result ? (
            <>
              <div className="lab__metric lab__metric--hl">
                <span>Error vs theory (measured)</span>
                <b>
                  {result.comparison.comparisons.experiment.percentage_error_percent?.toFixed(3) ??
                    "—"}
                  <small>%</small>
                </b>
              </div>

              {metrics.map((row) => (
                <div className="lab__metric" key={row.label}>
                  <span>{row.label}</span>
                  <b>
                    {row.value}
                    <small>{row.unit}</small>
                  </b>
                  <p className="lab__hint" style={{ marginTop: 4 }}>
                    {row.hint}
                  </p>
                </div>
              ))}
            </>
          ) : (
            <p className="lab__hint">Running the experiment…</p>
          )}
        </section>
      </div>
    </main>
  );
}
