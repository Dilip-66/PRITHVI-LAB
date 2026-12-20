"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";
import { PendulumWorkbench, type PendulumObservation } from "@/components/pendulum/PendulumWorkbench";
import {
  addTrialAuthed,
  getStudentToken,
  getStudentActorId,
  setStudentActorId,
  ApiError,
} from "@/lib/api";
import { syncStudentProfile } from "@/lib/student/student-api";
import {
  enqueueOp,
  listPendingOps,
  type TrialPayload,
} from "@/features/offline/offline";
import { flushPendingOps } from "@/features/offline/sync";

/**
 * PRITHVI LAB — Simple Pendulum laboratory.
 *
 * Experience rebuilt from the forensic notes in
 * docs/openstemlab-simple-pendulum-forensic.md (independently implemented:
 * original code, original SVG apparatus, original physics loop).
 *
 * The virtual workbench (SVG bench, three tabs, physics animation) lives in
 * the shared <PendulumWorkbench /> component so the lab page and the
 * investigation workspace always render the same apparatus.
 *
 * Evidence flows into the local notebook. When a student is signed in and has
 * associated the notebook with a backend experiment, each observation is also
 * submitted to the real backend (POST /api/v1/experiments/{id}/trials).
 * Observations that cannot reach the server are queued in IndexedDB and
 * synchronised when connectivity returns; they are never presented as
 * server-saved until the backend acknowledges them.
 */

interface Observation extends PendulumObservation {
  id: string;
  saveStatus: "local" | "pending" | "saved" | "failed";
  trialNumber?: number;
  lastError?: string;
}

const STORAGE_KEY = "prithvix-pendulum-notebook-v2";

const steps = [
  {
    num: 1,
    title: "Define the length",
    body: "Set a pivot-to-bob-centre length and record L in metres. Begin near the middle of the available range.",
    why: "Length is the independent variable. A consistent measurement point — pivot to centre of mass — is what makes the fit work later.",
  },
  {
    num: 2,
    title: "Set a small release",
    body: "Displace the bob by no more than 5°. Release it without a push and keep motion in a single vertical plane.",
    why: "The model T = 2π√(L/g) assumes small oscillations. Larger angles introduce a correction term that shifts the period.",
  },
  {
    num: 3,
    title: "Time 20 cycles",
    body: "Choose one direction of crossing at the centre. Start at crossing zero and finish at crossing 20 in the same direction.",
    why: "Twenty oscillations accumulate enough time to measure with a stopwatch — a single cycle is too fast to time reliably.",
  },
  {
    num: 4,
    title: "Repeat and vary length",
    body: "Repeat timings if available, then use at least five lengths across the permitted range. Keep the angle small for every run.",
    why: "A spread of lengths turns one measurement into a trend — the gradient is what reveals g.",
  },
  {
    num: 5,
    title: "Process observations",
    body: "For each length calculate T = mean time / 20, and T squared. Keep unrounded values for the fit; round only display values.",
    why: "T² against L is linear. Squaring before fitting is the whole trick behind the straight-line method.",
  },
  {
    num: 6,
    title: "Fit and interpret",
    body: "Fit T² against L with an intercept. Calculate g = 4π²/gradient, state units, inspect residuals and discuss uncertainties before comparing with the model reference.",
    why: "A straight line fit exposes systematic error through its intercept — a perfect experiment passes near the origin.",
  },
];

const quizItems = [
  {
    q: "If length is multiplied by four, what happens to the ideal period?",
    options: ["It doubles", "It quadruples", "It stays unchanged"],
    answer: 0,
    feedback: "Correct. The period is proportional to the square root of length.",
  },
  {
    q: "Which graph gives g directly from a straight-line gradient m through g = 4π²/m?",
    options: ["T against L", "T squared against L", "L against elapsed time"],
    answer: 1,
    feedback: "Correct. T² = mL + b; g = 4π²/m.",
  },
  {
    q: "What is the correct effective pendulum length?",
    options: ["Exposed string only", "Pivot to bottom of bob", "Pivot to centre of mass of bob"],
    answer: 2,
    feedback: "Correct. Effective length runs from pivot to centre of mass.",
  },
];

function fitLine(points: Observation[]) {
  if (points.length < 3) return null;
  const n = points.length;
  const sx = points.reduce((a, p) => a + p.lengthM, 0);
  const sy = points.reduce((a, p) => a + p.periodSquared, 0);
  const sxy = points.reduce((a, p) => a + p.lengthM * p.periodSquared, 0);
  const sxx = points.reduce((a, p) => a + p.lengthM * p.lengthM, 0);
  const denom = n * sxx - sx * sx;
  if (Math.abs(denom) < 1e-9) return null;
  const m = (n * sxy - sx * sy) / denom;
  const b = (sy - m * sx) / n;
  const meanY = sy / n;
  const ssTot = points.reduce((a, p) => a + (p.periodSquared - meanY) ** 2, 0);
  const ssRes = points.reduce((a, p) => a + (p.periodSquared - (m * p.lengthM + b)) ** 2, 0);
  const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 0;
  const g = (4 * Math.PI * Math.PI) / m;
  return { m, b, r2, g };
}

/* ------------------------------------------------------------------ */
/* Local notebook persistence                                         */
/* ------------------------------------------------------------------ */

function loadObservations(): Observation[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Observation[];
    return parsed.map((o) => ({
      ...o,
      saveStatus: o.saveStatus ?? "local",
      trialNumber: o.trialNumber ?? undefined,
      lastError: o.lastError ?? undefined,
    }));
  } catch {
    return [];
  }
}

function saveObservations(observations: Observation[]): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(observations));
  } catch {
    // Quota exceeded or storage unavailable. Observations remain in React
    // state but will be lost on refresh. Surface this so the user knows.
    // eslint-disable-next-line no-console
    console.warn(
      "PRITHVI LAB: localStorage write failed (quota exceeded). Unsaved observations may be lost on refresh."
    );
  }
}

function trialCounterKey(experimentId: string) {
  return `prithvix-pendulum-trial-next-${experimentId}`;
}

function getAndIncrementTrialNumber(experimentId: string): number {
  if (typeof window === "undefined") return 1;
  const key = trialCounterKey(experimentId);
  try {
    const raw = window.localStorage.getItem(key);
    const current = raw ? Number.parseInt(raw, 10) : 1;
    const next = Number.isFinite(current) ? current : 1;
    window.localStorage.setItem(key, String(next + 1));
    return next;
  } catch {
    return 1;
  }
}

/* ------------------------------------------------------------------ */
/* Online / offline                                                   */
/* ------------------------------------------------------------------ */

function readOnline(): boolean {
  return typeof navigator !== "undefined" ? navigator.onLine : true;
}

export default function PendulumLab() {
  const [observations, setObservationsRaw] = useState<Observation[]>(() =>
    loadObservations()
  );
  const [gGuess, setGGuess] = useState("");
  const [gVerdict, setGVerdict] = useState<"idle" | "ok" | "bad">("idle");
  const [quizState, setQuizState] = useState<Record<number, { pick: number }>>({});
  const [syncNote, setSyncNote] = useState(
    "Virtual workbench · observations saved locally in this browser"
  );

  // Backend persistence state
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authChecked, setAuthChecked] = useState(false);
  const [experimentId, setExperimentId] = useState("");
  const [studentActorId, setStudentActorIdState] = useState<string | null>(
    () => getStudentActorId(),
  );
  const [online, setOnline] = useState<boolean>(() => readOnline());
  const [syncing, setSyncing] = useState(false);

  const setObservations = useCallback(
    (updater: (prev: Observation[]) => Observation[]) => {
      setObservationsRaw((prev) => {
        const next = updater(prev);
        saveObservations(next);
        return next;
      });
    },
    []
  );

  /* ------------------------------------------------------------------ */
  /* Backend trial submission                                           */
  /* ------------------------------------------------------------------ */

  const shouldSyncToBackend = isAuthenticated && experimentId.trim().length > 0;

  const queueTrial = useCallback(
    async (entry: Observation) => {
      if (!experimentId.trim() || entry.trialNumber == null) return;
      const payload: TrialPayload = {
        trial_number: entry.trialNumber,
        oscillations_count: 20,
        measured_time_s: entry.timeS,
        observation_note: "PendulumLab virtual observation.",
      };
      try {
        await enqueueOp({
          entity_type: "trial",
          attempt_id: experimentId,
          actor_id: studentActorId ?? null,
          payload,
        });
        setObservations((prev) =>
          prev.map((o) =>
            o.id === entry.id ? { ...o, saveStatus: "pending" } : o
          )
        );
      } catch {
        // IndexedDB write failed (quota exceeded or unavailable). Mark as
        // failed so the user knows the observation was not safely queued.
        setObservations((prev) =>
          prev.map((o) =>
            o.id === entry.id
              ? { ...o, saveStatus: "failed", lastError: "Storage unavailable" }
              : o
          )
        );
      }
    },
    [experimentId, studentActorId, setObservations]
  );

  const submitTrial = useCallback(
    async (entry: Observation) => {
      if (!experimentId.trim() || entry.trialNumber == null) return;
      const token = getStudentToken();
      if (!token) return;

      setObservations((prev) =>
        prev.map((o) =>
          o.id === entry.id ? { ...o, saveStatus: "pending" } : o
        )
      );

      try {
        await addTrialAuthed(
          experimentId,
          {
            oscillations_count: 20,
            measured_time_s: entry.timeS,
            trial_number: entry.trialNumber,
            observation_note: "PendulumLab virtual observation.",
          },
          token
        );
        setObservations((prev) =>
          prev.map((o) =>
            o.id === entry.id
              ? { ...o, saveStatus: "saved", lastError: undefined }
              : o
          )
        );
      } catch (error) {
        if (error instanceof ApiError && error.status === 409) {
          // Duplicate trial number: a previous submission already recorded it.
          setObservations((prev) =>
            prev.map((o) =>
              o.id === entry.id ? { ...o, saveStatus: "saved" } : o
            )
          );
          return;
        }
        const message =
          error instanceof Error ? error.message : "Submission failed.";
        setObservations((prev) =>
          prev.map((o) =>
            o.id === entry.id
              ? { ...o, saveStatus: "failed", lastError: message }
              : o
          )
        );
        // Preserve for retry: queue in IndexedDB.
        await queueTrial(entry);
      }
    },
    [experimentId, queueTrial, setObservations]
  );

  const reconcilePendingStatuses = useCallback(async () => {
    if (!experimentId.trim()) return;
    const actorId = studentActorId ?? getStudentActorId();
    const pending = await listPendingOps(experimentId, actorId ?? undefined);
    const pendingTrialNumbers = new Set(
      pending
        .filter(
          (op) =>
            op.entity_type === "trial" && op.sync_status !== "synced"
        )
        .map((op) => (op.payload as TrialPayload).trial_number)
    );
    setObservations((prev) =>
      prev.map((o) => {
        if (o.trialNumber == null) return o;
        if (o.saveStatus === "saved" || o.saveStatus === "local") return o;
        if (pendingTrialNumbers.has(o.trialNumber)) {
          const op = pending.find(
            (p) => (p.payload as TrialPayload).trial_number === o.trialNumber
          );
          return {
            ...o,
            saveStatus: op?.sync_status === "failed" ? "failed" : "pending",
            lastError: op?.last_error ?? undefined,
          };
        }
        return { ...o, saveStatus: "saved" };
      })
    );
  }, [experimentId, studentActorId, setObservations]);

  const syncPending = useCallback(async () => {
    if (!isAuthenticated || !experimentId.trim()) return;
    const token = getStudentToken();
    if (!token) return;
    const actorId = studentActorId ?? getStudentActorId();
    if (!actorId) return;
    setSyncing(true);
    try {
      await flushPendingOps(experimentId, token, actorId);
      await reconcilePendingStatuses();
    } catch {
      // Failures are preserved in IndexedDB; statuses refresh on next attempt.
    } finally {
      setSyncing(false);
    }
  }, [isAuthenticated, experimentId, studentActorId, reconcilePendingStatuses]);

  /* ------------------------------------------------------------------ */
  /* Authentication                                                     */
  /* ------------------------------------------------------------------ */

  // Student authentication: link the verified Supabase identity to a local
  // actor record via POST /api/v1/student/auth/sync.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const token = getStudentToken();
      if (!token) {
        setIsAuthenticated(false);
        setAuthChecked(true);
        setStudentActorIdState(null);
        return;
      }
      try {
        const profile = await syncStudentProfile();
        if (!cancelled) {
          setIsAuthenticated(true);
          setStudentActorId(profile.actor_id);
          setStudentActorIdState(profile.actor_id);
          // Resume any pending observations for this student after auth
          // restoration, without waiting for an online event.
          void syncPending();
        }
      } catch {
        // Sync failed (e.g. token not accepted). Fall back to local-only.
        if (!cancelled) {
          setIsAuthenticated(false);
          setStudentActorIdState(null);
        }
      } finally {
        if (!cancelled) setAuthChecked(true);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  /* ------------------------------------------------------------------ */
  /* Online / offline                                                   */
  /* ------------------------------------------------------------------ */

  // Subscribes to connectivity changes and re-syncs pending observations
  // when the browser comes back online.
  useEffect(() => {
    const onOnline = () => {
      setOnline(true);
      void syncPending();
    };
    const onOffline = () => setOnline(false);
    if (typeof window !== "undefined") {
      window.addEventListener("online", onOnline);
      window.addEventListener("offline", onOffline);
    }
    return () => {
      if (typeof window !== "undefined") {
        window.removeEventListener("online", onOnline);
        window.removeEventListener("offline", onOffline);
      }
    };
  }, [syncPending]);

  const recordObservation = useCallback(
    (observation: PendulumObservation) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      let trialNumber: number | undefined;
      if (shouldSyncToBackend) {
        trialNumber = getAndIncrementTrialNumber(experimentId);
      }
      const entry: Observation = {
        id,
        ...observation,
        saveStatus: shouldSyncToBackend ? "pending" : "local",
        trialNumber,
      };
      setObservations((prev) => [...prev, entry]);

      if (shouldSyncToBackend) {
        if (online === true) {
          void submitTrial(entry);
        } else {
          void queueTrial(entry);
        }
      }
    },
    [shouldSyncToBackend, experimentId, online, submitTrial, queueTrial, setObservations]
  );

  const removeObservation = useCallback((id: string) => {
    setObservations((prev) => prev.filter((o) => o.id !== id));
  }, [setObservations]);

  const clearNotebook = useCallback(async () => {
    if (!experimentId.trim()) {
      setObservations(() => []);
      return;
    }
    const actorId = studentActorId ?? getStudentActorId();
    const pending = await listPendingOps(experimentId, actorId ?? undefined);
    const unsynced = pending.filter(
      (op) => op.sync_status !== "synced"
    );
    if (unsynced.length > 0) {
      // eslint-disable-next-line no-alert
      if (
        !window.confirm(
          `You have ${unsynced.length} unsynchronized observation(s). Clearing the notebook will discard them. Continue?`
        )
      ) {
        return;
      }
    }
    setObservations(() => []);
  }, [experimentId, studentActorId]);

  const exportCsv = useCallback(() => {
    const header =
      "Pendulum length L (m),Time for 20 oscillations (s),Period T (s),Period squared T^2 (s^2),Save status";
    const rows = observations.map((o) =>
      [o.lengthM.toFixed(4), o.timeS.toFixed(4), o.periodS.toFixed(6), o.periodSquared.toFixed(6), o.saveStatus].join(",")
    );
    const blob = new Blob([[header, ...rows].join("\n")], {
      type: "text/csv;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "prithvi-pendulum-notebook.csv";
    a.click();
    URL.revokeObjectURL(url);
  }, [observations]);

  const fit = useMemo(() => fitLine(observations), [observations]);

  const checkGEstimate = () => {
    const guess = Number(gGuess);
    if (!Number.isFinite(guess) || guess <= 0) {
      setGVerdict("bad");
      return;
    }
    setGVerdict(
      Math.abs(guess - 9.81) < 1.5 || (fit !== null && Math.abs(guess - fit.g) < 2)
        ? "ok"
        : "bad"
    );
  };

  const statusLabel = useMemo(() => {
    if (!authChecked) return "Checking identity…";
    if (!isAuthenticated) return "Local notebook — sign in to save to the backend.";
    if (!experimentId.trim()) return "Signed in — enter an experiment ID to sync observations.";
    if (online === false) return "Offline — observations queued for sync.";
    return "Connected to backend.";
  }, [authChecked, isAuthenticated, experimentId, online]);

  return (
    <div className="pendulum-lab">
      <link rel="preconnect" href="https://fonts.googleapis.com" />
      <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      <link
        rel="stylesheet"
        href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap"
      />

      {/* Top bar */}
      <header className="pl-topbar">
        <Link className="pl-back" href="/labzones">← Lab Zones</Link>
        <Wordmark />
        <span className="pl-kicker">Physics · Experiment 02</span>
      </header>

      {/* Hero */}
      <section className="pl-hero">
        <p className="pl-kicker" style={{ marginBottom: 8 }}>
          Experiment 02 · Physics laboratory
        </p>
        <h1>Acceleration due to gravity with a simple pendulum</h1>
        <p>
          Determine gravitational acceleration from the gradient of a graph of
          period squared against pendulum length. Explore a virtual apparatus,
          collect readings and analyse a graph — the physics engine here is real,
          and every number you see is computed, not stored.
        </p>
        <div className="pl-chips">
          <a className="pl-chip" href="#workbench">Workbench</a>
          <a className="pl-chip" href="#apparatus">Apparatus</a>
          <a className="pl-chip" href="#method">Method</a>
          <a className="pl-chip" href="#notebook">Notebook</a>
          <a className="pl-chip" href="#quiz">Check yourself</a>
        </div>
      </section>

      <PendulumWorkbench id="workbench" onRecordObservation={recordObservation} />

      {/* Apparatus */}
      <section className="pl-section" id="apparatus" aria-labelledby="pl-apparatus">
        <p className="pl-section-kicker">Know your apparatus</p>
        <h2 id="pl-apparatus" className="pl-section-title">The four things on your bench.</h2>
        <div className="pl-cards">
          <article className="pl-card"><h3>Bob and light string</h3><p>Concentrate the moving mass in a small bob suspended from a string whose mass and extension can be neglected.</p></article>
          <article className="pl-card"><h3>Rigid support and clamp</h3><p>Provide a fixed pivot and allow the effective pendulum length to be changed.</p></article>
          <article className="pl-card"><h3>Metre rule and angle guide</h3><p>Measure pivot-to-bob-centre length in metres and set an initial angle no larger than 5°.</p></article>
          <article className="pl-card"><h3>Timer and reference marker</h3><p>Measure elapsed time for 20 complete oscillations using a consistent crossing and direction.</p></article>
        </div>
      </section>

      {/* Method */}
      <section className="pl-section" id="method" aria-labelledby="pl-method">
        <p className="pl-section-kicker">Follow the method</p>
        <h2 id="pl-method" className="pl-section-title">A reason behind every step.</h2>
        <p className="pl-section-sub">Determine gravitational acceleration from the gradient of a graph of period squared against pendulum length. Suggested independent settings: 0.35, 0.5, 0.65, 0.8, 1.0 m.</p>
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

      {/* Notebook */}
      <section className="pl-section" id="notebook" aria-labelledby="pl-notebook-title">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", gap: 16, flexWrap: "wrap" }}>
          <div>
            <p className="pl-section-kicker">
              Your notebook · {observations.length} observation{observations.length === 1 ? "" : "s"}
            </p>
            <h2 id="pl-notebook-title" className="pl-section-title">Turn measurements into a result.</h2>
          </div>
          <span className="pl-rail-note" style={{ color: "var(--muted)" }}>
            {syncNote}
          </span>
        </div>

        {isAuthenticated ? (
          <div className="pl-experiment-link" style={{ margin: "8px 0 10px 0", padding: "10px 14px", borderRadius: 8, background: "#f4f7f5", border: "1px solid #e3ead7", fontSize: 12.5 }}>
            <label style={{ display: "block", marginBottom: 4, color: "var(--muted)", fontWeight: 600, fontSize: 11, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              Backend experiment
            </label>
            <input
              id="experiment-id"
              className="pl-field-input"
              style={{ width: 260, padding: "6px 10px", fontSize: 13, borderRadius: 6, border: "1px solid #c9d4c0" }}
              placeholder="e.g. 550e8400-e29b-41d4-a716-446655440000"
              value={experimentId}
              onChange={(event) => setExperimentId(event.target.value.trim())}
            />
            <button
              className="pl-btn-primary"
              style={{ marginTop: 6, fontSize: 12.5, padding: "6px 14px" }}
              onClick={() => {
                void reconcilePendingStatuses();
                setSyncNote("Experiment linked · new observations sync to the backend.");
              }}
              disabled={!experimentId.trim()}
            >
              Link experiment
            </button>
            {syncing && <span style={{ marginLeft: 8, fontSize: 11, color: "var(--muted)" }}>synchronising…</span>}
          </div>
        ) : (
          <div className="pl-experiment-link" style={{ margin: "8px 0 10px 0", padding: "10px 14px", borderRadius: 8, background: "#fdf6f0", border: "1px solid #eadfc8", fontSize: 12.5 }}>
            <span style={{ color: "var(--muted)", fontWeight: 600, fontSize: 11, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              Local-only notebook
            </span>
            <p style={{ margin: "4px 0 0", fontSize: 12.5 }}>
              Sign in to your student account to link this notebook to a backend
              experiment and persist observations to the database. Until then,
              readings live only in this browser.
            </p>
          </div>
        )}

        <div className="pl-rail-note" style={{ margin: "6px 0 2px 0", fontSize: 11, color: "var(--muted)" }}>
          {statusLabel}{syncing ? " · syncing pending observations…" : ""}
        </div>

        <button
          className="pl-btn-outline"
          style={{ margin: "4px 0 8px 0", fontSize: 12, padding: "6px 14px" }}
          onClick={() => void syncPending()}
          disabled={!isAuthenticated || !experimentId.trim() || syncing || online === false}
        >
          {syncing ? "Syncing…" : "Sync pending observations"}
        </button>

        <div className="pl-notebook-grid">
          <div className="pl-chart-card">
            <div className="pl-chart-title">Measured observations and fitted graph</div>
            <T2Chart observations={observations} />
            <p style={{ color: "var(--muted)", fontSize: 11, margin: "10px 0 0" }}>
              Points are your observations. The fit uses SI x and y values before display scaling.
              {isAuthenticated && experimentId.trim().length > 0
                ? "Observations marked saved are persisted to the backend database."
                : "Observations live in this browser until linked to a backend experiment."}
            </p>
          </div>
          <div className="pl-fit-card">
            <div className="pl-chart-title">Linear fit · y = mx + b</div>
            {fit ? (
              <>
                <div className="pl-fit-formula">T² = mL + b;&nbsp; g = 4π²/m</div>
                <dl className="pl-fit-readout">
                  <div><dt>Gradient m</dt><dd>{fit.m.toFixed(4)} s² m⁻¹</dd></div>
                  <div><dt>Intercept b</dt><dd>{fit.b.toFixed(4)} s²</dd></div>
                  <div><dt>R²</dt><dd>{fit.r2.toFixed(4)}</dd></div>
                  <div><dt>g estimate</dt><dd>{fit.g.toFixed(3)} m s⁻²</dd></div>
                </dl>
                <p className="pl-fit-empty">Reference g = 9.81 m s⁻². Compare, then reflect on your error budget.</p>
              </>
            ) : (
              <p className="pl-fit-empty">Record at least three distinct length values to fit a line and calculate g.<br /><br /><strong>T² = mL + b; g = 4π²/m</strong></p>
            )}
          </div>
        </div>

        <div className="pl-table-wrap">
          <table className="pl-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Pendulum length L (m)</th>
                <th>Time for 20 oscillations (s)</th>
                <th>Length L (m)</th>
                <th>Period squared T² (s²)</th>
                <th>Backend</th>
                <th>Remove</th>
              </tr>
            </thead>
            <tbody>
              {observations.length === 0 ? (
                <tr><td colSpan={7} className="pl-empty-row">No readings yet. Run a virtual timing and record it.</td></tr>
              ) : observations.map((o, index) => (
                <tr key={o.id}>
                  <td>{index + 1}</td>
                  <td>{o.lengthM.toFixed(2)}</td>
                  <td>{o.timeS.toFixed(2)}</td>
                  <td>{o.lengthM.toFixed(4)}</td>
                  <td>{o.periodSquared.toFixed(4)}</td>
                  <td>
                    <span
                      style={{
                        fontSize: 10.5,
                        padding: "1px 6px",
                        borderRadius: 6,
                        border: "1px solid",
                        color:
                          o.saveStatus === "saved"
                            ? "#1f6f3b"
                            : o.saveStatus === "pending"
                            ? "#8a6d00"
                            : o.saveStatus === "failed"
                            ? "#a33a3a"
                            : "#6b7280",
                        borderColor:
                          o.saveStatus === "saved"
                            ? "#b7e4c7"
                            : o.saveStatus === "pending"
                            ? "#e9d99a"
                            : o.saveStatus === "failed"
                            ? "#e3b7b7"
                            : "#cbd2c9",
                        backgroundColor:
                          o.saveStatus === "saved"
                            ? "#eef7e9"
                            : o.saveStatus === "pending"
                            ? "#fdf3d9"
                            : o.saveStatus === "failed"
                            ? "#fbeaea"
                            : "#f2f4f1",
                        textTransform: "capitalize",
                      }}
                      title={o.saveStatus === "failed" ? o.lastError : o.saveStatus}
                    >
                      {o.saveStatus}
                    </span>
                  </td>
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
            <label className="pl-rail-label" htmlFor="g-estimate" style={{ color: "var(--muted)" }}>Your estimate of g (m s⁻²)</label>
            <input id="g-estimate" className="pl-field-input" style={{ width: 160, marginTop: 6, background: "#fff" }} type="number" inputMode="decimal" step={0.01} placeholder="e.g. 9.8" value={gGuess} onChange={(e) => { setGGuess(e.target.value); setGVerdict("idle"); }} />
            <div className={`pl-gcheck-status ${gVerdict === "ok" ? "ok" : gVerdict === "bad" ? "bad" : ""}`}>
              {gVerdict === "ok" ? "Within tolerance of the reference value — nice work." : gVerdict === "bad" ? "Not quite. Check your fit or your units." : ""}
            </div>
          </div>
          <button className="pl-btn-primary" onClick={checkGEstimate} disabled={!gGuess.trim()}>Check calculation</button>
        </div>
      </section>

      {/* Quiz */}
      <section className="pl-section" id="quiz" aria-labelledby="pl-quiz-title">
        <p className="pl-section-kicker">Check your understanding</p>
        <h2 id="pl-quiz-title" className="pl-section-title">Explain what the measurements mean.</h2>
        <div className="pl-quiz">
          {quizItems.map((item, qi) => {
            const state = quizState[qi];
            const answered = state !== undefined;
            const correct = answered && state.pick === item.answer;
            return (
              <article key={qi} className="pl-quiz-item">
                <h3>{item.q}</h3>
                <div className="pl-quiz-options">
                  {item.options.map((opt, oi) => {
                    const cls = answered ? (oi === item.answer ? "pl-quiz-option correct" : state.pick === oi ? "pl-quiz-option wrong" : "pl-quiz-option") : "pl-quiz-option";
                    return <button key={oi} className={cls} onClick={() => setQuizState((prev) => ({ ...prev, [qi]: { pick: oi } }))}>{opt}</button>;
                  })}
                </div>
                <p className={`pl-quiz-feedback ${answered ? (correct ? "ok" : "bad") : ""}`}>
                  {answered ? (correct ? item.feedback : "Not quite — revisit the method or theory and retry.") : ""}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="pl-footer">
        <div><strong>prithvi&nbsp;lab.</strong><br /><span>Ideal teaching model · original build informed by the forensic notes</span></div>
        <Link href="/labzones/physics">All physics experiments →</Link>
      </footer>
    </div>
  );
}

/* ---------- T² vs L scatter with least-squares fit ---------- */
function T2Chart({ observations }: { observations: Observation[] }) {
  const { xMin, xMax, yMin, yMax } = useMemo(() => {
    if (observations.length === 0) return { xMin: 0.4, xMax: 1.1, yMin: 2.2, yMax: 2.7 };
    const xs = observations.map((o) => o.lengthM);
    const ys = observations.map((o) => o.periodSquared);
    const padX = Math.max(0.03, (Math.max(...xs) - Math.min(...xs)) * 0.12);
    const padY = Math.max(0.05, (Math.max(...ys) - Math.min(...ys)) * 0.15);
    return {
      xMin: Math.max(0.1, Math.min(...xs) - padX),
      xMax: Math.min(1.05, Math.max(...xs) + padX),
      yMin: Math.max(0, Math.min(...ys) - padY),
      yMax: Math.max(...ys) + padY,
    };
  }, [observations]);
  const x = (v: number) => 52 + ((v - xMin) / (xMax - xMin)) * 568;
  const y = (v: number) => 266 - ((v - yMin) / (yMax - yMin)) * 250;
  const fit = fitLine(observations);

  return (
    <svg viewBox="0 0 640 300" width="100%" role="img" aria-label="Scatter plot of period squared versus length with fitted line">
      {Array.from({ length: 5 }, (_, i) => {
        const v = yMin + ((yMax - yMin) / 4) * i;
        return (
          <g key={`y${i}`}>
            <line x1={52} x2={620} y1={y(v)} y2={y(v)} stroke="#e6e4d5" strokeWidth="1" />
            <text x={44} y={y(v) + 4} textAnchor="end" fontSize="10" fill="#748078">{v.toFixed(2)}</text>
          </g>
        );
      })}
      {Array.from({ length: 5 }, (_, i) => {
        const v = xMin + ((xMax - xMin) / 4) * i;
        return (
          <g key={`x${i}`}>
            <line x1={x(v)} x2={x(v)} y1={16} y2={266} stroke="#eceade" strokeWidth="1" />
            <text x={x(v)} y={282} textAnchor="middle" fontSize="10" fill="#748078">{v.toFixed(2)}</text>
          </g>
        );
      })}
      <text x={320} y={298} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope">Length L (m)</text>
      <text x={14} y={150} textAnchor="middle" fontSize="11" fontWeight="700" fill="#23392f" fontFamily="Manrope" transform="rotate(-90 14 150)">Period squared T² (s²)</text>
      {fit && <line x1={x(xMin)} x2={x(xMax)} y1={y(fit.m * xMin + fit.b)} y2={y(fit.m * xMax + fit.b)} stroke="#bc4d2d" strokeWidth="2" strokeDasharray="6 5" opacity="0.9" />}
      {observations.map((o) => (
        <circle key={o.id} cx={x(o.lengthM)} cy={y(o.periodSquared)} r="6" fill="#bc4d2d" stroke="#f7f6f0" strokeWidth="1.5" />
      ))}
      {observations.length === 0 && <text x={320} y={150} textAnchor="middle" fontSize="12" fill="#748078">Your observations will appear here.</text>}
    </svg>
  );
}
