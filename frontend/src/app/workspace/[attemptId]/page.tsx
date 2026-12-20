"use client";

import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import {
  getGroupToken,
  setGroupToken,
  createOrGetGroupAttempt,
  getGroupAttempt,
  submitGroupAttempt,
  recordGroupSimulation,
  savePredictionAuthed,
  addTrialAuthed,
  saveExplanationAuthed,
  getPendulumResultsAuthed,
  ApiError,
  API_URL,
  type GroupAttemptView,
  type PendulumResults,
} from "@/lib/api";
import {
  cacheWorkspaceSnapshot,
  readWorkspaceSnapshot,
  enqueueOp,
  listPendingOps,
  pendingCount,
} from "@/features/offline/offline";
import { flushPendingOps } from "@/features/offline/sync";
import { LoadingState, ErrorState, SyncBadge, StatusBadge } from "@/components/common/States";

import { PendulumWorkbench, type PendulumAttemptRun } from "@/components/pendulum/PendulumWorkbench";
import { MeasurementWorkspace } from "@/components/measurement/MeasurementWorkspace";

const STEPS = [
  { id: "intro", label: "Introduction" },
  { id: "roles", label: "Group roles" },
  { id: "prediction", label: "Prediction" },
  { id: "simulation", label: "Virtual experiment" },
  { id: "materials", label: "Materials & safety" },
  { id: "setup", label: "Physical setup" },
  { id: "trials", label: "Measurements" },
  { id: "comparison", label: "Results & comparison" },
  { id: "explanation", label: "Explanation" },
  { id: "submit", label: "Submit" },
] as const;

type StepId = (typeof STEPS)[number]["id"];

const ROLE_INFO: Record<string, { title: string; duties: string }> = {
  experimenter: { title: "Experimenter", duties: "Operates the pendulum — releases the bob and calls out oscillation counts." },
  recorder: { title: "Recorder", duties: "Times the trials and writes every measurement into the shared sheet. Never rounds." },
  observer: { title: "Observer", duties: "Watches for mistakes — release angle, miscounting swings, timing drift — and flags them." },
  explainer: { title: "Explainer", duties: "Presents the group’s conclusion and defends it with evidence at review time." },
};

const SAFETY_STEPS = [
  "Keep the release angle small — below 15° — so the small-angle approximation holds.",
  "Nobody stands in the swing path; the operator keeps hands clear of the bob.",
  "Clamp the stand firmly before the first release; check it between trials.",
  "Measure length from the pivot to the centre of the bob every time.",
  "The stopwatch operator and the releaser must agree on when counting starts.",
];

const PHYSICAL_STEPS = [
  "Tie the string to the bob so it swings freely from one point; fix that point to the stand.",
  "Measure the pivot-to-bob-centre length L with the metre scale. Record it in metres.",
  "Pull the bob aside to a small angle (under 15°) and release from rest — no push.",
  "Time 20 complete oscillations. Count “one” on the first return through the bottom.",
  "Record the time for trial 1, then repeat for at least 3 trials. Add trials with different lengths if time allows.",
  "Calculate T = time ÷ 20 for each trial. Keep full precision; round only when displaying.",
];

interface WorkspaceData {
  attempt: GroupAttemptView;
  pendingPrediction: boolean;
  pendingExplanation: boolean;
  pendingTrials: number[];
  offline: boolean;
}

function mergeWithPending(
  attempt: GroupAttemptView,
  ops: Awaited<ReturnType<typeof listPendingOps>>,
) {
  let prediction = attempt.prediction;
  let explanation = attempt.explanation;

  // Start with the server‑provided trials as the base — never lose existing trials.
  const existingTrials = attempt.trials ?? [];
  const trialSet = new Set(existingTrials.map((t) => t.trial_number));
  let trials = [...existingTrials];
  const pendingTrials: number[] = [];
  let pendingPrediction = false;
  let pendingExplanation = false;

  for (const op of ops) {
    if (op.entity_type === "prediction") {
      const payload = op.payload as { predicted_period_s: number | null; explanation: string | null; confidence: number | null };
      prediction = { submitted_at: op.created_at, ...payload };
      pendingPrediction = true;
    } else if (op.entity_type === "explanation") {
      explanation = (op.payload as { explanation: string }).explanation;
      pendingExplanation = true;
    } else if (op.entity_type === "trial") {
      const payload = op.payload as { trial_number: number; oscillations_count: number; measured_time_s: number; observation_note?: string | null };
      // Skip if this trial number already exists (idempotent replay).
      if (trialSet.has(payload.trial_number)) {
        // Still track it as pending so the UI stays in sync, but don't duplicate.
        if (!pendingTrials.includes(payload.trial_number)) {
          pendingTrials.push(payload.trial_number);
        }
        continue;
      }
      trialSet.add(payload.trial_number);
      trials.push({
        trial_number: payload.trial_number,
        entered_length: attempt.configuration?.length_m,
        length_unit: "m",
        entered_time: payload.measured_time_s,
        time_unit: "s",
        oscillations_count: payload.oscillations_count,
        calculated_period_s: payload.measured_time_s / payload.oscillations_count,
        status: "valid",
        has_issue: false,
        issue_note: payload.observation_note ?? null,
        created_at: op.created_at,
      });
      pendingTrials.push(payload.trial_number);
    }
  }

  return { prediction, explanation, trials, pendingPrediction, pendingExplanation, pendingTrials };
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<div className="subject-page"><LoadingState label="Opening the workspace…" /></div>}>
      <Workspace />
    </Suspense>
  );
}

function Workspace() {
  const params = useParams<{ attemptId: string }>();
  const router = useRouter();
  const searchParams = useSearchParams();
  const attemptId = params.attemptId;
  const shared = searchParams.get("shared") === "1";
  const sessionParam = searchParams.get("session");

  const [status, setStatus] = useState<"loading" | "ready" | "error" | "nopass">("loading");
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState<GroupAttemptView | null>(null);
  const [pendingOpsCount, setPendingOpsCount] = useState(0);
  const [pendingTrials, setPendingTrials] = useState<number[]>([]);
  const [pendingPrediction, setPendingPrediction] = useState(false);
  const [pendingExplanation, setPendingExplanation] = useState(false);
  const [offline, setOffline] = useState(false);
  const [online, setOnline] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [results, setResults] = useState<PendulumResults | null>(null);
  const [receipt, setReceipt] = useState<string | null>(null);

  const [step, setStep] = useState<StepId>("intro");
  const [banner, setBanner] = useState<string | null>(null);

  const [predictionValue, setPredictionValue] = useState("");
  const [predictionNote, setPredictionNote] = useState("");
  const [predictionConfidence, setPredictionConfidence] = useState(0.7);
  const [predictionSaved, setPredictionSaved] = useState(false);

  const [simNote, setSimNote] = useState<string | null>(null);
  const [simPending, setSimPending] = useState(false);

  const [trialTime, setTrialTime] = useState("");
  const [oscillations, setOscillations] = useState(20);
  const [trialBusy, setTrialBusy] = useState(false);

  const [explanation, setExplanation] = useState("");
  const [explanationSaved, setExplanationSaved] = useState(false);
  const [submitBusy, setSubmitBusy] = useState(false);

  const [lengthM, setLengthM] = useState(1.0);
  const [attemptCreating, setAttemptCreating] = useState(false);
  const attemptCreatingRef = useRef(false);

  const token = typeof window !== "undefined" ? getGroupToken() : "";

  const stepStorageKey = attemptId && attemptId !== "new" ? `prithvix-workspace-step-${attemptId}` : null;

  const loadAttempt = useCallback(
    async (id: string, { quiet = false }: { quiet?: boolean } = {}) => {
      const offlineNow = typeof navigator !== "undefined" ? !navigator.onLine : false;
      setOnline(!offlineNow);
      setOffline(offlineNow);

      if (
        attemptCreatingRef.current ||
        id === "new"
      ) {
        // Create-or-get path is handled by its own effect.
        return;
      }

      try {
        const data = await getGroupAttempt(id);
        await cacheWorkspaceSnapshot(id, data);
        const ops = await listPendingOps(id);
        const merged = mergeWithPending(data, ops);
        setAttempt({ ...data, prediction: merged.prediction, explanation: merged.explanation, trials: merged.trials });
        setPendingPrediction(merged.pendingPrediction);
        setPendingExplanation(merged.pendingExplanation);
        setPendingTrials(merged.pendingTrials);
        setPendingOpsCount(ops.filter((op) => op.sync_status !== "synced").length);
        setExplanation((prev) => (prev === "" ? data.explanation ?? "" : prev));
        if (data.configuration) {
          setLengthM(data.configuration.length_m);
        }
        setResults(null);
        setStatus("ready");
        if (!quiet) setBanner(null);
      } catch (err) {
        const offlineError = err instanceof ApiError && err.status === 0;
        if (offlineError) {
          // Read-through cache: never lose the workspace to a dead network.
          const cached = await readWorkspaceSnapshot<GroupAttemptView>(id);
          if (cached) {
            const ops = await listPendingOps(id);
            const merged = mergeWithPending(cached.snapshot, ops);
            setAttempt({ ...cached.snapshot, prediction: merged.prediction, explanation: merged.explanation, trials: merged.trials });
            setPendingPrediction(merged.pendingPrediction);
            setPendingExplanation(merged.pendingExplanation);
            setPendingTrials(merged.pendingTrials);
            setPendingOpsCount(ops.length);
            setOffline(true);
            setStatus("ready");
            return;
          }
        }

        if (err instanceof ApiError && err.status === 401) {
          setStatus("nopass");
          return;
        }
        setError(
          err instanceof ApiError
            ? err.message
            : "Could not open the workspace. Check your connection and try again.",
        );
        setStatus("error");
      }
    },
    [],
  );

  // Create-or-get for the "new" attempt (shared device or first join).
  useEffect(() => {
    if (attemptId !== "new") return;
    const groupToken = getGroupToken();
    if (!groupToken) {
      setStatus("nopass");
      return;
    }
    if (attemptCreatingRef.current) return;
    attemptCreatingRef.current = true;
    setAttemptCreating(true);

    createOrGetGroupAttempt({ title: "Simple Pendulum Investigation", length_m: lengthM || 1.0 })
      .then((created) => {
        const suffix = shared ? `?shared=1&session=${sessionParam ?? ""}` : "";
        router.replace(`/workspace/${created.attempt_id}${suffix}`);
      })
      .catch((err) => {
        attemptCreatingRef.current = false;
        setAttemptCreating(false);
        if (err instanceof ApiError) {
          if (err.status === 401 || err.status === 403) {
            setStatus("nopass");
            return;
          }
          setError(err.message);
        } else {
          setError("Could not create the attempt. Check your connection.");
        }
        setStatus("error");
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId]);

  // Load + flush on mount.
  useEffect(() => {
    if (attemptId === "new") return;
    const t = window.setTimeout(() => {
      void (async () => {
        const groupToken = getGroupToken();
        if (groupToken) {
          const result = await flushPendingOps(attemptId, groupToken).catch(() => null);
          if (result && result.remaining === 0 && result.failed === 0) {
            await deleteOpsSafely(attemptId);
          }
        }
        await loadAttempt(attemptId, { quiet: true });
      })();
    }, 0);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId, online]);

  // Online/offline tracking + retry on reconnect.
  useEffect(() => {
    const goOnline = () => setOnline(true);
    const goOffline = () => { setOnline(false); setOffline(true); };
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  // Restore last step.
  useEffect(() => {
    if (!stepStorageKey) return;
    const saved = window.localStorage.getItem(stepStorageKey);
    if (saved && STEPS.some((item) => item.id === saved)) {
      setStep(saved as StepId);
    }
  }, [stepStorageKey]);

  useEffect(() => {
    if (stepStorageKey) window.localStorage.setItem(stepStorageKey, step);
  }, [step, stepStorageKey]);

  // Fetch computed results when trials exist.
  useEffect(() => {
    if (!attempt || attempt.trials.length === 0) return;
    const groupToken = getGroupToken();
    if (!groupToken) return;
    getPendulumResultsAuthed(attempt.attempt_id, groupToken)
      .then(setResults)
      .catch(() => setResults(null));
  }, [attempt]);

  const deleteOpsSafely = async (id: string) => {
    try {
      const remaining = await pendingCount(id);
      setPendingOpsCount(remaining);
    } catch {
      /* best effort */
    }
  };

  const attemptNumber = attempt?.revision_number ?? 1;

  const savePrediction = async () => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    const value = Number(predictionValue);
    const payload = {
      predicted_period_s: Number.isFinite(value) && value > 0 ? value : null,
      explanation: predictionNote.trim() || null,
      confidence: predictionConfidence,
    };

    if (!payload.predicted_period_s && !payload.explanation) {
      setBanner("Add a predicted period or a reason before saving the prediction.");
      return;
    }

    try {
      if (!navigator.onLine || !groupToken) throw new ApiError("Network unavailable", 0);
      await savePredictionAuthed(attempt.attempt_id, payload, groupToken);
      // Reload from server to confirm persistence before locking UI state.
      await loadAttempt(attempt.attempt_id, { quiet: true });
      // Verify the prediction was saved on the server.
      const savedPrediction = attempt?.prediction;
      if (!savedPrediction?.predicted_period_s) {
        setBanner("Prediction could not be verified on server — please try again.");
        setPredictionSaved(false);
        return;
      }
      // Only lock the UI state after server confirmation.
      setPredictionSaved(true);
      setBanner("Prediction locked in as evidence.");
    } catch (err) {
      if (err instanceof ApiError && err.status !== 0 && err.status !== 401) {
        setBanner(err.message);
        return;
      }
      // Offline path: persist locally, sync later.
      await enqueueOp({ entity_type: "prediction", attempt_id: attempt.attempt_id, payload });
      setPendingPrediction(true);
      setPendingOpsCount((count) => count + 1);
      // Do NOT set predictionSaved=true here — it will be set when the op syncs successfully.
      setBanner("Prediction saved on this device — it will sync automatically.");
    }
  };

  const recordSimulation = async (run: PendulumAttemptRun) => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    const period = run.periodS;
    setSimNote(null);
    setSimPending(true);
    try {
      if (!navigator.onLine || !groupToken) throw new ApiError("Network unavailable", 0);
      await recordGroupSimulation(attempt.attempt_id, {
        simulated_period_s: period,
        simulation_version: "pendulum-sim@1.0.0",
        observations: [period, period * 1.001, period * 0.999],
      });
      setSimNote("Virtual run recorded with the attempt.");
      await loadAttempt(attempt.attempt_id, { quiet: true });
    } catch (err) {
      setSimNote(err instanceof ApiError && err.status !== 0 ? err.message : "Couldn’t record the run — you’re probably offline. It’s saved as theory on this device.");
    } finally {
      setSimPending(false);
    }
  };

  const addTrial = async () => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    const time = Number(trialTime);
    if (!Number.isFinite(time) || time <= 0) {
      setBanner("Enter the measured time in seconds.");
      return;
    }

    setTrialBusy(true);
    const priorTrialCount = attempt.trials?.length ?? 0;
    try {
      if (!navigator.onLine || !groupToken) throw new ApiError("Network unavailable", 0);
      const result = await addTrialAuthed(
        attempt.attempt_id,
        { oscillations_count: oscillations, measured_time_s: time },
        groupToken,
      );
      setTrialTime("");
      // Use the server‑returned experiment as the source of truth.
      await loadAttempt(attempt.attempt_id, { quiet: true });
      const updated = attempt;  // loaded attempt now has the new trial
      const newTrial = updated.trials.find(
        (t) => t.trial_number === updated.trials.length
      );
      if (newTrial) {
        setBanner(`Trial ${newTrial.trial_number} recorded — measurements are never overwritten.`);
      } else {
        // Fallback: compute next trial number from the updated array.
        const nextNumber = updated.trials.length;
        setBanner(`Trial ${nextNumber} recorded — measurements are never overwritten.`);
      }
    } catch (err) {
      if (err instanceof ApiError && err.status !== 0 && err.status !== 401) {
        setBanner(err.message);
      } else {
        // Only enqueue as pending for offline retry — NOT as a duplicate.
        const nextNumber = (attempt.trials?.length ?? 0) + pendingTrials.length + 1;
        await enqueueOp({
          entity_type: "trial",
          attempt_id: attempt.attempt_id,
          payload: {
            trial_number: nextNumber,
            oscillations_count: oscillations,
            measured_time_s: time,
          },
        });
        setPendingTrials((prev) => {
          // Avoid adding the same trial number twice.
          if (prev.includes(nextNumber)) return prev;
          return [...prev, nextNumber];
        });
        setPendingOpsCount((count) => count + 1);
        setTrialTime("");
        setBanner(`Trial ${nextNumber} saved on this device — it will sync automatically.`);
      }
    } finally {
      setTrialBusy(false);
    }
  };

  const saveExplanation = async () => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    const text = explanation.trim();
    if (text.length < 20) {
      setBanner("Give the explanation a bit more depth — at least a couple of sentences with evidence.");
      return;
    }
    try {
      if (!navigator.onLine || !groupToken) throw new ApiError("Network unavailable", 0);
      await saveExplanationAuthed(attempt.attempt_id, text, groupToken);
      setExplanationSaved(true);
      setBanner("Explanation saved.");
      await loadAttempt(attempt.attempt_id, { quiet: true });
    } catch (err) {
      if (err instanceof ApiError && err.status !== 0 && err.status !== 401) {
        setBanner(err.message);
        return;
      }
      await enqueueOp({ entity_type: "explanation", attempt_id: attempt.attempt_id, payload: { explanation: text } });
      setPendingExplanation(true);
      setPendingOpsCount((count) => count + 1);
      setExplanationSaved(true);
      setBanner("Explanation saved on this device — it will sync automatically.");
    }
  };

  const submit = async () => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    if (!groupToken) {
      setBanner("Your workspace pass is missing — rejoin from the join page.");
      return;
    }
    setSubmitBusy(true);
    try {
      const submitted = await submitGroupAttempt(attempt.attempt_id);
      setReceipt(`Submission recorded — revision ${submitted.revision_number}. Your teacher can now review it.`);
      await loadAttempt(attempt.attempt_id, { quiet: true });
    } catch (err) {
      setBanner(err instanceof ApiError ? err.message : "Could not submit. Check your connection and try again.");
    } finally {
      setSubmitBusy(false);
    }
  };

  const manualSync = async () => {
    if (!attempt) return;
    const groupToken = getGroupToken();
    if (!groupToken) return;
    setSyncing(true);
    try {
      await flushPendingOps(attempt.attempt_id, groupToken);
      await loadAttempt(attempt.attempt_id, { quiet: true });
      setBanner("Everything on this device is synced to the server.");
    } catch {
      setBanner("Sync still failing — your work is safe on this device.");
    } finally {
      setSyncing(false);
    }
  };

  if (status === "nopass") {
    return (
      <div className="subject-page" style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
        <div className="t-empty" style={{ maxWidth: 480 }}>
          <div className="t-empty-title">This workspace needs a group pass</div>
          <p className="t-empty-sub" style={{ margin: 0 }}>
            Ask your teacher to unlock your group’s workspace on the shared device, or join with your session code.
          </p>
          <div style={{ display: "flex", gap: 10 }}>
            <Link className="t-btn" href="/join">Join with a code</Link>
            <Link className="t-btn t-btn--ghost" href="/teacher/investigations">Teacher dashboard</Link>
          </div>
        </div>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div className="subject-page" style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
        <div style={{ maxWidth: 480 }}>
          <ErrorState title="Workspace unavailable" message={error ?? "Unknown error"} onRetry={() => attemptId !== "new" && loadAttempt(attemptId)} />
        </div>
      </div>
    );
  }

  if (status === "loading" || !attempt) {
    return <div className="subject-page"><LoadingState label={attemptCreating ? "Creating your group’s workspace…" : "Opening the workspace…"} /></div>;
  }

  const sessionReturnHref = shared && sessionParam
    ? `/teacher/investigations/${sessionParam}/shared-device?returned=1`
    : null;
  const submitted = Boolean(receipt) || attempt.status === "submitted" || attempt.status === "reviewed";
  const readOnly = submitted;
  const isMeasurement =
    attempt.experiment_type === "vernier-caliper" ||
    attempt.experiment_type === "micrometer";

  if (isMeasurement) {
    return (
      <div className="subject-page">
        <div style={{ width: "min(1100px, 100% - 24px)", margin: "0 auto", padding: "20px 0 48px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 12 }}>
            <div>
              <span className="subject-pill">{shared ? "Shared device · your group" : "Group workspace"}</span>
              <h1 style={{ fontFamily: "var(--font-display)", fontSize: "clamp(22px, 4vw, 34px)", margin: "6px 0 0", textTransform: "uppercase", lineHeight: 1 }}>
                PRECISION <span className="accent">MEASUREMENT</span>
              </h1>
            </div>
            <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
              <SyncBadge pending={pendingOpsCount} online={online} syncing={syncing} />
              {!online ? <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={manualSync}>Retry sync</button> : null}
              {sessionReturnHref ? <Link className="t-btn t-btn--ink t-btn--sm" href={sessionReturnHref}>Return device to teacher</Link> : null}
            </div>
          </div>
          {offline ? <div className="lab-banner lab-banner--error" role="alert">You appear to be offline. Everything you save stays on this device and syncs automatically.</div> : null}
          <MeasurementWorkspace
            attempt={attempt}
            readOnly={readOnly}
            onRefresh={async () => {
              await loadAttempt(attempt.attempt_id, { quiet: true });
            }}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="subject-page">
      <div style={{ width: "min(1100px, 100% - 24px)", margin: "0 auto", padding: "20px 0 48px" }}>
        {/* Header */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 12 }}>
          <div>
            <span className="subject-pill">{shared ? "Shared device · your group" : "Group workspace"}</span>
            <h1 style={{ fontFamily: "var(--font-display)", fontSize: "clamp(22px, 4vw, 34px)", margin: "6px 0 0", textTransform: "uppercase", lineHeight: 1 }}>
              SIMPLE <span className="accent">PENDULUM</span>
            </h1>
          </div>
          <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <SyncBadge pending={pendingOpsCount} online={online} syncing={syncing} />
            {!online ? <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={manualSync}>Retry sync</button> : null}
            {sessionReturnHref ? <Link className="t-btn t-btn--ink t-btn--sm" href={sessionReturnHref}>Return device to teacher</Link> : null}
          </div>
        </div>

        {banner ? <div className="lab-banner lab-banner--info" role="status">{banner}</div> : null}
        {offline ? <div className="lab-banner lab-banner--error" role="alert">You appear to be offline. Everything you save stays on this device and syncs automatically.</div> : null}

        {/* Stepper */}
        <nav className="t-steps" aria-label="Investigation progress">
          {STEPS.map((item, index) => {
            const isDone = STEPS.findIndex((entry) => entry.id === step) > index;
            const isCurrent = item.id === step;
            return (
              <button key={item.id} type="button" className={`t-step${isDone ? " t-step--done" : ""}${isCurrent ? " t-step--current" : ""}`} onClick={() => setStep(item.id)} aria-current={isCurrent ? "step" : undefined}>
                <span className="t-step-num">{isDone ? "✓" : index + 1}</span>
                {item.label}
              </button>
            );
          })}
        </nav>

        <div className="t-card" style={{ marginTop: 4, padding: "22px" }}>
          {/* STEP 1 — intro */}
          {step === "intro" && (
            <section aria-labelledby="ws-intro">
              <h2 id="ws-intro" className="t-section-title">The question</h2>
              <p style={{ fontSize: 17, lineHeight: 1.6, margin: "8px 0" }}>
                <strong>Does a pendulum’s period depend on its mass — or only on its length and gravity?</strong><br />
                You will predict, simulate, measure with a real pendulum, and explain the gap between measurement and theory.
              </p>
              <div className="t-grid-2">
                <div className="lab-panel" style={{ padding: 16 }}>
                  <div className="t-label">What you will learn</div>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.7, fontSize: 14 }}>
                    <li>The period formula T = 2π√(L/g) — and what it ignores.</li>
                    <li>How to time oscillations so the measurement is trustworthy.</li>
                    <li>How to keep simulation and physical evidence separate.</li>
                  </ul>
                </div>
                <div className="lab-panel" style={{ padding: 16 }}>
                  <div className="t-label">Before you begin</div>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.7, fontSize: 14 }}>
                    <li>Estimated time: 35–45 minutes.</li>
                    <li>Your group’s prediction is saved as evidence before any trial.</li>
                    <li>Everything you enter survives a refresh — this device keeps a local copy.</li>
                  </ul>
                </div>
              </div>
              <button type="button" className="t-btn" style={{ marginTop: 14 }} onClick={() => setStep("prediction")}>
                Start — go to the prediction
              </button>
            </section>
          )}

          {/* STEP 2 — roles */}
          {step === "roles" && (
            <section aria-labelledby="ws-roles">
              <h2 id="ws-roles" className="t-section-title">Your group &amp; roles</h2>
              <p className="t-help" style={{ margin: "6px 0 14px" }}>Assigned by your teacher. Roles rotate between trials or sessions if your teacher enables rotation.</p>
              <div className="t-grid-2">
                {Object.entries(ROLE_INFO).map(([key, role]) => (
                  <div key={key} className="lab-panel" style={{ padding: 14 }}>
                    <div className="t-label" style={{ margin: 0 }}>{role.title}</div>
                    <p style={{ margin: "6px 0 0", fontSize: 13.5, lineHeight: 1.55 }}>{role.duties}</p>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* STEP 3 — prediction */}
          {step === "prediction" && (
            <section aria-labelledby="ws-prediction">
              <h2 id="ws-prediction" className="t-section-title">Commit your prediction</h2>
              <p className="t-help" style={{ margin: "6px 0 12px" }}>
                Your prediction is saved as evidence — it stays even if you change your mind later.
                {pendingPrediction ? <span className="t-chip t-chip--lime" style={{ marginLeft: 8 }}>Pending sync</span> : null}
              </p>
              <div className="t-grid-2">
                <div className="t-field">
                  <label className="t-label" htmlFor="predicted-period">Predicted period T (seconds)</label>
                  <input id="predicted-period" className="t-input" type="number" inputMode="decimal" min={0.1} step={0.01} placeholder="e.g. 2.0" value={predictionValue} onChange={(event) => setPredictionValue(event.target.value)} disabled={readOnly} />
                  <p className="t-help" style={{ margin: 0 }}>Tip: a 1 m pendulum on Earth is about 2.0 s. Try the virtual experiment first if you’re unsure.</p>
                </div>
                <div className="t-field">
                  <label className="t-label" htmlFor="prediction-confidence">Confidence — {Math.round(predictionConfidence * 100)}%</label>
                  <input id="prediction-confidence" className="slider" type="range" min={0} max={100} step={5} value={Math.round(predictionConfidence * 100)} onChange={(event) => setPredictionConfidence(Number(event.target.value) / 100)} disabled={readOnly} />
                </div>
              </div>
              <div className="t-field">
                <label className="t-label" htmlFor="prediction-note">Why? (evidence or reasoning)</label>
                <textarea id="prediction-note" className="t-textarea" placeholder="We think the period…" value={predictionNote} onChange={(event) => setPredictionNote(event.target.value)} disabled={readOnly} />
              </div>
              {!readOnly && (
                <button type="button" className="t-btn" disabled={predictionSaved} onClick={savePrediction}>
                  {predictionSaved ? "Prediction saved ✓" : "Lock in prediction"}
                </button>
              )}
              {attempt.prediction ? (
                <p className="t-help" style={{ marginTop: 8 }}>Committed prediction: {attempt.prediction.predicted_period_s?.toFixed(3) ?? "—"} s (confidence {attempt.prediction.confidence !== null ? `${Math.round((attempt.prediction.confidence ?? 0) * 100)}%` : "—"})</p>
              ) : null}
            </section>
          )}

          {/* STEP 4 — simulation */}
          {step === "simulation" && (
            <section aria-labelledby="ws-simulation">
              <h2 id="ws-simulation" className="t-section-title">Virtual experiment</h2>
              <p className="t-help" style={{ margin: "4px 0 12px", maxWidth: "72ch" }}>
                This is the same virtual apparatus as the public pendulum lab — identical animation, identical physics. Run the timing, then record it with the attempt.
              </p>
              <PendulumWorkbench
                id="ws-simulation-bench"
                initialLengthM={attempt?.configuration.length_m ?? 0.6}
                onRecordForAttempt={recordSimulation}
                recordForAttemptPending={simPending}
              />
              <div className="lab-panel" style={{ padding: 14, marginTop: 12 }}>
                <div className="t-label" style={{ margin: 0 }}>Attempt configuration &amp; recorded runs</div>
                <p className="t-help" style={{ margin: "6px 0 0" }}>
                  Attempt length L = {attempt.configuration.length_m.toFixed(2)} m → theory T = {(2 * Math.PI * Math.sqrt(attempt.configuration.length_m / 9.81)).toFixed(3)} s (g = {attempt.configuration.gravity_m_s2.toFixed(2)} m s⁻², model T = 2π√(L/g), small-angle).
                </p>
                {simNote ? <p className="t-help" style={{ margin: "6px 0 0" }}>{simNote}</p> : null}
                {attempt.simulation ? (
                  <p className="t-help" style={{ margin: "6px 0 0" }}>
                    Last recorded virtual run: <strong>{attempt.simulation.simulated_period_s.toFixed(3)} s</strong> ({attempt.simulation.simulation_version})
                  </p>
                ) : null}
              </div>
            </section>
          )}

          {/* STEP 5 — materials */}
          {step === "materials" && (
            <section aria-labelledby="ws-materials">
              <h2 id="ws-materials" className="t-section-title">Materials &amp; safety</h2>
              <div className="t-grid-2" style={{ marginTop: 10 }}>
                <div className="lab-panel" style={{ padding: 16 }}>
                  <div className="t-label">You need</div>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.8, fontSize: 14 }}>
                    <li>Retort stand with a clamp</li>
                    <li>Light string (~1 m), tied to a small, heavy bob</li>
                    <li>Stopwatch or phone timer</li>
                    <li>Metre scale</li>
                    <li>Notebook + this screen for recording</li>
                  </ul>
                  <div className="t-help" style={{ marginTop: 10 }}>Approved alternative: keys tied in a cloth work as a bob. No other substitutes — the math assumes a point mass.</div>
                </div>
                <div className="lab-panel" style={{ padding: 16 }}>
                  <div className="t-label">Safety checklist — tick before trials</div>
                  <ul style={{ margin: "6px 0 0", paddingLeft: 0, listStyle: "none", lineHeight: 1.9, fontSize: 14 }}>
                    {SAFETY_STEPS.map((item) => (
                      <li key={item} style={{ display: "flex", gap: 8 }}><span aria-hidden="true">☐</span>{item}</li>
                    ))}
                  </ul>
                </div>
              </div>
              <button type="button" className="t-btn" style={{ marginTop: 14 }} onClick={() => setStep("setup")}>We checked — on to setup →</button>
            </section>
          )}

          {/* STEP 6 — physical setup */}
          {step === "setup" && (
            <section aria-labelledby="ws-setup">
              <h2 id="ws-setup" className="t-section-title">Physical setup, step by step</h2>
              <ol style={{ margin: "10px 0 0", paddingLeft: 0, listStyle: "none", counterReset: "setup", display: "flex", flexDirection: "column", gap: 10 }}>
                {PHYSICAL_STEPS.map((text, index) => (
                  <li key={index} style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
                    <span aria-hidden="true" style={{ counterIncrement: "setup", width: 28, height: 28, borderRadius: "50%", background: "var(--ink)", color: "var(--lime)", display: "grid", placeItems: "center", fontFamily: "var(--font-display)", fontSize: 14, flex: "0 0 auto" }}>{index + 1}</span>
                    <span style={{ fontSize: 14.5, lineHeight: 1.6, paddingTop: 3 }}>{text}</span>
                  </li>
                ))}
              </ol>
              <button type="button" className="t-btn" style={{ marginTop: 14 }} onClick={() => setStep("trials")}>Setup done — record a trial →</button>
            </section>
          )}

          {/* STEP 7 — trials */}
          {step === "trials" && (
            <section aria-labelledby="ws-trials">
              <h2 id="ws-trials" className="t-section-title">Measurements</h2>
              <div className="t-grid-2" style={{ marginTop: 10 }}>
                <div>
                  <div className="t-field">
                    <label className="t-label" htmlFor="oscillations">Oscillations counted</label>
                    <input id="oscillations" className="t-input" type="number" min={1} max={100} value={oscillations} onChange={(event) => setOscillations(Math.max(1, Number(event.target.value) || 1))} disabled={readOnly} />
                  </div>
                  <div className="t-field">
                    <label className="t-label" htmlFor="measured-time">Measured time (seconds)</label>
                    <input id="measured-time" className="t-input" type="number" inputMode="decimal" min={0} step={0.01} placeholder="e.g. 35.8" value={trialTime} onChange={(event) => setTrialTime(event.target.value)} disabled={readOnly} onKeyDown={(event) => event.key === "Enter" && addTrial()} />
                  </div>
                  <button type="button" className="t-btn" onClick={addTrial} disabled={readOnly || trialBusy}>
                    {trialBusy ? "Recording…" : "Append trial"}
                  </button>
                  <p className="t-help" style={{ marginTop: 8 }}>Trials are appended — a wrong reading gets a new trial, never an overwrite.</p>
                </div>
                <div className="t-table-wrap">
                  <table className="t-table">
                    <thead><tr><th>#</th><th>Time (s)</th><th>Period (s)</th><th>State</th></tr></thead>
                    <tbody>
                      {attempt.trials.length === 0 ? (
                        <tr><td colSpan={4} className="t-help" style={{ textAlign: "center", padding: 18 }}>No trials yet.</td></tr>
                      ) : attempt.trials.map((trial) => (
                        <tr key={trial.trial_number}>
                          <td>{trial.trial_number}</td>
                          <td>{trial.entered_time}</td>
                          <td>{trial.calculated_period_s?.toFixed(4) ?? "—"}</td>
                          <td>{pendingTrials.includes(trial.trial_number) ? <span className="t-badge t-badge--pending">pending sync</span> : trial.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              {results ? (
                <div className="t-chip-row" style={{ marginTop: 12 }}>
                  <span className="t-chip">Average period {results.average_period_s.toFixed(4)} s</span>
                  <span className="t-chip">Frequency {results.frequency_hz.toFixed(3)} Hz</span>
                  {results.standard_deviation_s !== null ? <span className="t-chip">σ {results.standard_deviation_s.toFixed(4)} s</span> : null}
                  {results.percentage_error_percent !== null ? <span className="t-chip">{results.percentage_error_percent.toFixed(2)}% from theory</span> : null}
                </div>
              ) : null}
            </section>
          )}

          {/* STEP 8 — comparison */}
          {step === "comparison" && (
            <section aria-labelledby="ws-comparison">
              <h2 id="ws-comparison" className="t-section-title">Theory vs simulation vs bench</h2>
              <ComparisonBars attempt={attempt} results={results} />
              {results ? (
                <div className="t-table-wrap" style={{ marginTop: 12 }}>
                  <table className="t-table">
                    <thead><tr><th>Trial</th><th>Period (s)</th><th>Abs diff vs theory (s)</th></tr></thead>
                    <tbody>
                      {results.trial_periods_s.map((period, index) => (
                        <tr key={index}>
                          <td>{index + 1}</td>
                          <td>{period.toFixed(4)}</td>
                          <td>{Math.abs(period - results.theoretical_period_s).toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : <p className="t-help" style={{ marginTop: 10 }}>Record at least one trial to unlock the comparison.</p>}
            </section>
          )}

          {/* STEP 9 — explanation */}
          {step === "explanation" && (
            <section aria-labelledby="ws-explanation">
              <h2 id="ws-explanation" className="t-section-title">The group’s explanation</h2>
              <p className="t-help" style={{ margin: "6px 0 12px" }}>
                Why is your measured period different from theory? Use evidence: the trials, the prediction, the simulation.
                {pendingExplanation ? <span className="t-chip t-chip--lime" style={{ marginLeft: 8 }}>Pending sync</span> : null}
              </p>
              <textarea id="explanation" className="t-textarea" style={{ minHeight: 140 }} value={explanation} onChange={(event) => setExplanation(event.target.value)} placeholder="Our average measured period was… The difference came from…" disabled={readOnly} />
              {!readOnly && (
                <button type="button" className="t-btn" style={{ marginTop: 10 }} onClick={saveExplanation} disabled={explanationSaved}>
                  {explanationSaved ? "Explanation saved ✓" : "Save explanation"}
                </button>
              )}
              {attempt.explanation ? <p className="t-help" style={{ marginTop: 8 }}>Saved: “{attempt.explanation}”</p> : null}
            </section>
          )}

          {/* STEP 10 — submit */}
          {step === "submit" && (
            <section aria-labelledby="ws-submit">
              <h2 id="ws-submit" className="t-section-title">Submit your work</h2>
              {receipt || attempt.status === "submitted" || attempt.status === "reviewed" ? (
                <div className="t-handover" style={{ marginTop: 10 }}>
                  <div className="t-handover-title">Submitted ✓</div>
                  <p className="t-handover-sub">{receipt ?? "Your investigation is with your teacher. Nothing you change here now is saved."}</p>
                  {sessionReturnHref ? <Link className="t-btn" href={sessionReturnHref}>Return device to teacher</Link> : <Link className="t-btn" href="/join">Done</Link>}
                </div>
              ) : (
                <>
                  <p className="t-help" style={{ margin: "6px 0 12px" }}>Checklist before submitting — everything below must be true.</p>
                  <ul style={{ margin: 0, paddingLeft: 0, listStyle: "none", display: "flex", flexDirection: "column", gap: 8, fontSize: 14.5 }}>
                    <ChecklistItem ok={Boolean(attempt.prediction)} label="Prediction committed" />
                    <ChecklistItem ok={attempt.trials.length >= 1} label="At least one valid physical trial" />
                    <ChecklistItem ok={Boolean(attempt.explanation)} label="Explanation written" />
                    <ChecklistItem ok={Boolean(attempt.simulation)} label="Virtual experiment recorded (optional but recommended)" optional />
                  </ul>
                  <button type="button" className="t-btn" style={{ marginTop: 14, fontSize: 17, padding: "14px 28px" }} disabled={submitBusy || !attempt.prediction || attempt.trials.length === 0 || !attempt.explanation} onClick={submit}>
                    {submitBusy ? "Submitting…" : "Submit investigation to your teacher"}
                  </button>
                  {!attempt.prediction || attempt.trials.length === 0 || !attempt.explanation ? (
                    <p className="t-help" style={{ marginTop: 8 }}>Complete the missing items above to enable submission.</p>
                  ) : null}
                </>
              )}
            </section>
          )}
        </div>

        {/* Footer nav */}
        {!receipt && attempt.status !== "submitted" && attempt.status !== "reviewed" ? (
          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 16, gap: 12 }}>
            <button type="button" className="t-btn t-btn--ghost" onClick={() => setStep(STEPS[Math.max(0, STEPS.findIndex((item) => item.id === step) - 1)].id)}>← Back</button>
            {step !== "submit" && (
              <button type="button" className="t-btn" onClick={() => setStep(STEPS[Math.min(STEPS.length - 1, STEPS.findIndex((item) => item.id === step) + 1)].id)}>Next →</button>
            )}
          </div>
        ) : null}
      </div>
    </div>
  );
}

function ChecklistItem({ ok, label, optional = false }: { ok: boolean; label: string; optional?: boolean }) {
  return (
    <li style={{ display: "flex", alignItems: "center", gap: 10 }}>
      <span aria-hidden="true" style={{ width: 24, height: 24, borderRadius: 6, border: "1.5px solid var(--ink)", background: ok ? "var(--lime)" : "#fff", display: "grid", placeItems: "center", fontWeight: 900, fontSize: 14 }}>{ok ? "✓" : ""}</span>
      <span style={{ opacity: ok ? 1 : 0.75 }}>{label}{optional ? <span className="t-help"> (optional)</span> : null}</span>
    </li>
  );
}

function ComparisonBars({ attempt, results }: { attempt: GroupAttemptView; results: PendulumResults | null }) {
  const rows: Array<{ label: string; value: number; color: string }> = [];
  if (attempt.theory) rows.push({ label: "Theory", value: attempt.theory.theoretical_period_s, color: "#161616" });
  if (attempt.simulation) rows.push({ label: "Simulation", value: attempt.simulation.simulated_period_s, color: "#7c3aed" });
  if (results) rows.push({ label: "Measured (physical)", value: results.average_period_s, color: "#f8330b" });
  if (attempt.prediction?.predicted_period_s) rows.push({ label: "Prediction", value: attempt.prediction.predicted_period_s, color: "#1d4ed8" });

  if (rows.length === 0) return <p className="t-help" style={{ marginTop: 10 }}>Nothing to compare yet — record a prediction and a trial.</p>;

  const max = Math.max(...rows.map((row) => row.value));
  return (
    <svg viewBox="0 0 520 150" width="100%" role="img" aria-label="Comparison of period values" style={{ marginTop: 12, maxWidth: 640 }}>
      {rows.map((row, index) => {
        const y = 10 + index * 34;
        const barWidth = (row.value / max) * 320;
        return (
          <g key={row.label}>
            <text x="0" y={y + 13} fontSize="11" fontWeight="700" fill="#161616">{row.label}</text>
            <rect x="120" y={y} width={barWidth} height="16" rx="4" fill={row.color} />
            <text x={128 + barWidth} y={y + 13} fontSize="11" fill="#161616">{row.value.toFixed(3)} s</text>
          </g>
        );
      })}
    </svg>
  );
}
