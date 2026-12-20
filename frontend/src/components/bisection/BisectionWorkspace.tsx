"use client";

/**
 * Bisection Method workspace.
 *
 * Renders the function/root-finding workflow inside the existing group
 * workspace. Raw student inputs are preserved separately from the
 * engine-derived iteration table and root. No results are fabricated.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  getGroupToken,
  runBisectionAuthed,
  saveBisectionPredictionAuthed,
  saveExplanationAuthed,
  submitGroupAttempt,
  type GroupAttemptView,
} from "@/lib/api";
import {
  enqueueOp,
  listPendingOps,
  type BisectionPredictionPayload,
  type BisectionRunPayload,
} from "@/features/offline/offline";
import { StatusBadge } from "@/components/common/States";

interface PendingState {
  prediction: BisectionPredictionPayload | null;
  run: BisectionRunPayload | null;
}

const EMPTY: PendingState = { prediction: null, run: null };

const SUPPORTED = ["sin", "cos", "tan", "asin", "acos", "atan", "sqrt", "exp", "log", "log10", "abs", "floor", "ceil", "pi", "e", "x", "+ - * / ** ( )"];

function fmt(n: number | undefined | null, digits = 8) {
  if (n === undefined || n === null || !Number.isFinite(n)) return "—";
  const abs = Math.abs(n);
  if (abs !== 0 && (abs < 0.0001 || abs >= 100000)) return n.toExponential(4);
  return Number(n.toFixed(digits)).toString();
}

export function BisectionWorkspace({
  attempt,
  onRefresh,
  readOnly,
}: {
  attempt: GroupAttemptView;
  onRefresh: () => void | Promise<void>;
  readOnly: boolean;
}) {
  const cfg = attempt.bisection_configuration ?? null;
  const result = attempt.bisection_result ?? null;
  const savedPrediction = attempt.bisection_prediction ?? null;

  const [pending, setPending] = useState<PendingState>(EMPTY);
  const [expression, setExpression] = useState(cfg?.expression ?? "x**3 - x - 2");
  const [lower, setLower] = useState(String(cfg?.lower_bound ?? "1"));
  const [upper, setUpper] = useState(String(cfg?.upper_bound ?? "2"));
  const [tolerance, setTolerance] = useState(String(cfg?.tolerance ?? "0.001"));
  const [maxIterations, setMaxIterations] = useState(String(cfg?.max_iterations ?? "50"));
  const [predictedRoot, setPredictedRoot] = useState(savedPrediction ? String(savedPrediction.predicted_root) : "");
  const [predictionNote, setPredictionNote] = useState(savedPrediction?.explanation ?? "");
  const [explanation, setExplanation] = useState(attempt.explanation ?? "");
  const [busy, setBusy] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ kind: "info" | "error" | "ok"; text: string } | null>(null);

  const loadPending = useCallback(async () => {
    try {
      const ops = await listPendingOps(attempt.attempt_id);
      const next: PendingState = { prediction: null, run: null };
      for (const op of ops) {
        if (op.sync_status === "synced") continue;
        if (op.entity_type === "bisection_prediction") next.prediction = op.payload as BisectionPredictionPayload;
        else if (op.entity_type === "bisection_run") next.run = op.payload as BisectionRunPayload;
      }
      setPending(next);
    } catch {
      setPending(EMPTY);
    }
  }, [attempt.attempt_id]);

  useEffect(() => {
    // Read pending ops from IndexedDB (external system).
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadPending();
  }, [loadPending]);

  useEffect(() => {
    if (!cfg) return;
    // Sync form when server configuration changes.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setExpression(cfg.expression);
    setLower(String(cfg.lower_bound));
    setUpper(String(cfg.upper_bound));
    setTolerance(String(cfg.tolerance));
    setMaxIterations(String(cfg.max_iterations));
  }, [cfg]);

  const configPayload = useMemo(() => ({
    expression: expression.trim(),
    lower_bound: Number(lower),
    upper_bound: Number(upper),
    tolerance: Number(tolerance),
    max_iterations: Number(maxIterations),
  }), [expression, lower, upper, tolerance, maxIterations]);

  const configError = useMemo(() => {
    if (!configPayload.expression) return "Enter a function f(x).";
    if (!Number.isFinite(configPayload.lower_bound) || !Number.isFinite(configPayload.upper_bound)) return "Enter numeric interval bounds.";
    if (configPayload.lower_bound >= configPayload.upper_bound) return "Lower bound must be smaller than upper bound.";
    if (!Number.isFinite(configPayload.tolerance) || configPayload.tolerance <= 0) return "Tolerance must be greater than zero.";
    if (!Number.isInteger(configPayload.max_iterations) || configPayload.max_iterations < 1 || configPayload.max_iterations > 200) return "Max iterations must be a whole number between 1 and 200.";
    return null;
  }, [configPayload]);

  const activePrediction = pending.prediction ?? (savedPrediction ? {
    predicted_root: savedPrediction.predicted_root,
    explanation: savedPrediction.explanation,
    confidence: savedPrediction.confidence,
  } : null);

  const predictionError = activePrediction && result
    ? Math.abs(activePrediction.predicted_root - result.root)
    : null;

  const savePrediction = async () => {
    const value = Number(predictedRoot);
    if (!Number.isFinite(value)) { setBanner({ kind: "error", text: "Enter a numeric predicted root." }); return; }
    setBusy("prediction"); setBanner(null);
    const payload: BisectionPredictionPayload = {
      predicted_root: value,
      explanation: predictionNote.trim() || null,
      confidence: null,
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await saveBisectionPredictionAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Prediction saved." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "bisection_prediction", attempt_id: attempt.attempt_id, payload });
        setPending((p) => ({ ...p, prediction: payload }));
        setBanner({ kind: "info", text: "Prediction saved on this device — it will sync automatically." });
      }
    } finally { setBusy(null); void loadPending(); }
  };

  const runMethod = async () => {
    if (configError) { setBanner({ kind: "error", text: configError }); return; }
    setBusy("run"); setBanner(null);
    const payload: BisectionRunPayload = configPayload;
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await runBisectionAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Bisection calculation completed and saved." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "bisection_run", attempt_id: attempt.attempt_id, payload });
        setPending((p) => ({ ...p, run: payload }));
        setBanner({ kind: "info", text: "Inputs saved on this device. Reconnect to run and store the calculated result." });
      }
    } finally { setBusy(null); void loadPending(); }
  };

  const saveExplanation = async () => {
    const text = explanation.trim();
    if (!text) { setBanner({ kind: "error", text: "Write an explanation before saving." }); return; }
    setBusy("explanation"); setBanner(null);
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await saveExplanationAuthed(attempt.attempt_id, text, token);
      setBanner({ kind: "ok", text: "Explanation saved." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "explanation", attempt_id: attempt.attempt_id, payload: { explanation: text } });
        setBanner({ kind: "info", text: "Explanation saved on this device — it will sync automatically." });
      }
    } finally { setBusy(null); }
  };

  const submit = async () => {
    if (!result) { setBanner({ kind: "error", text: "Run the Bisection Method before submitting." }); return; }
    if (!explanation.trim()) { setBanner({ kind: "error", text: "Write an explanation before submitting." }); return; }
    if (!window.confirm("Submit this investigation for teacher review? You can still be returned for correction.")) return;
    setBusy("submit"); setBanner(null);
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await saveExplanationAuthed(attempt.attempt_id, explanation.trim(), token);
      await submitGroupAttempt(attempt.attempt_id);
      setBanner({ kind: "ok", text: "Submitted for teacher review." });
      await onRefresh();
    } catch (error) {
      setBanner({ kind: "error", text: error instanceof ApiError ? error.message : "Could not submit right now." });
    } finally { setBusy(null); }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
      {banner ? <div className={`t-banner t-banner--${banner.kind}`}>{banner.text}</div> : null}

      <section className="t-card" aria-labelledby="bis-pred">
        <h2 id="bis-pred" className="t-card-title" style={{ fontSize: 17 }}>1. Prediction (before calculation)</h2>
        <p className="t-help" style={{ margin: 0 }}>Estimate the root before running the method. Your prediction is stored separately from the calculated result.</p>
        <div className="t-grid-2" style={{ gap: 12 }}>
          <label className="t-field"><span className="t-label">Predicted root (x)</span>
            <input className="t-input" value={predictedRoot} onChange={(e) => setPredictedRoot(e.target.value)} disabled={readOnly} placeholder="e.g. 1.5" />
          </label>
          <label className="t-field"><span className="t-label">Why do you expect this?</span>
            <input className="t-input" value={predictionNote} onChange={(e) => setPredictionNote(e.target.value)} disabled={readOnly} placeholder="Brief reasoning" />
          </label>
        </div>
        {!readOnly ? <button className="t-btn t-btn--secondary" onClick={() => void savePrediction()} disabled={busy !== null}>{busy === "prediction" ? "Saving…" : "Save prediction"}</button> : null}
        {activePrediction ? <p className="t-help" style={{ margin: 0 }}>Saved prediction: <strong>{activePrediction.predicted_root}</strong>{pending.prediction ? " (pending sync)" : ""}</p> : null}
      </section>

      <section className="t-card" aria-labelledby="bis-config">
        <h2 id="bis-config" className="t-card-title" style={{ fontSize: 17 }}>2. Function and interval</h2>
        <p className="t-help" style={{ margin: 0 }}>Enter f(x). The method checks that f(a) and f(b) have opposite signs (or an endpoint is a root). Supported: {SUPPORTED.join(", ")}.</p>
        <label className="t-field"><span className="t-label">Function f(x)</span>
          <input className="t-input" value={expression} onChange={(e) => setExpression(e.target.value)} disabled={readOnly} placeholder="x**3 - x - 2" />
        </label>
        <div className="t-grid-2" style={{ gap: 12 }}>
          <label className="t-field"><span className="t-label">Lower bound a</span><input className="t-input" value={lower} onChange={(e) => setLower(e.target.value)} disabled={readOnly} /></label>
          <label className="t-field"><span className="t-label">Upper bound b</span><input className="t-input" value={upper} onChange={(e) => setUpper(e.target.value)} disabled={readOnly} /></label>
          <label className="t-field"><span className="t-label">Tolerance</span><input className="t-input" value={tolerance} onChange={(e) => setTolerance(e.target.value)} disabled={readOnly} /></label>
          <label className="t-field"><span className="t-label">Max iterations</span><input className="t-input" value={maxIterations} onChange={(e) => setMaxIterations(e.target.value)} disabled={readOnly} /></label>
        </div>
        {configError ? <p className="t-help" style={{ margin: 0, color: "var(--danger, #b42318)" }}>{configError}</p> : <p className="t-help" style={{ margin: 0 }}>Configuration looks valid. The server will also validate the expression and sign change before running.</p>}
        {!readOnly ? <button className="t-btn" onClick={() => void runMethod()} disabled={busy !== null}>{busy === "run" ? "Calculating…" : "Run Bisection Method"}</button> : null}
        {pending.run ? <p className="t-help" style={{ margin: 0 }}>Inputs saved offline (pending run). Reconnect to calculate.</p> : null}
      </section>

      <section className="t-card" aria-labelledby="bis-result">
        <h2 id="bis-result" className="t-card-title" style={{ fontSize: 17 }}>3. Result and iteration table</h2>
        {!result ? (
          <p className="t-help" style={{ margin: 0 }}>No calculation yet. Run the method to generate the iteration table and root.</p>
        ) : (
          <>
            <div className="t-chip-row">
              <span className="t-chip">Root ≈ {fmt(result.root)}</span>
              <span className="t-chip">Residual f(root) = {fmt(result.residual)}</span>
              <span className="t-chip">Error bound = {fmt(result.error_estimate)}</span>
              <span className="t-chip">Iterations = {result.iterations.length}</span>
              <span className="t-chip" style={{ background: result.converged ? "var(--lime, #d4f57a)" : "#ffe3a3" }}>
                {result.converged ? "Converged" : "Not converged"}
              </span>
            </div>
            <p className="t-help" style={{ margin: 0 }}>
              Status: <strong>{result.convergence_status}</strong> ({result.termination_reason.replaceAll("_", " ")}). Final interval: [{fmt(result.final_lower)}, {fmt(result.final_upper)}].
            </p>
            {predictionError !== null ? <p className="t-help" style={{ margin: 0 }}>Prediction vs calculated root: |{fmt(activePrediction?.predicted_root)} − {fmt(result.root)}| = <strong>{fmt(predictionError)}</strong>.</p> : null}
            <div className="t-table-wrap">
              <table className="t-table">
                <thead><tr><th>n</th><th>a</th><th>b</th><th>c (midpoint)</th><th>f(a)</th><th>f(b)</th><th>f(c)</th><th>Width</th><th>Error bound</th></tr></thead>
                <tbody>
                  {result.iterations.map((row) => (
                    <tr key={row.iteration}>
                      <td>{row.iteration}</td>
                      <td>{fmt(row.left_endpoint)}</td>
                      <td>{fmt(row.right_endpoint)}</td>
                      <td>{fmt(row.midpoint)}</td>
                      <td>{fmt(row.f_left)}</td>
                      <td>{fmt(row.f_right)}</td>
                      <td>{fmt(row.f_mid)}</td>
                      <td>{fmt(row.interval_width)}</td>
                      <td>{fmt(row.error_estimate)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      <section className="t-card" aria-labelledby="bis-explain">
        <h2 id="bis-explain" className="t-card-title" style={{ fontSize: 17 }}>4. Explanation</h2>
        <p className="t-help" style={{ margin: 0 }}>Explain why the interval was chosen, how the sign change shows a root exists, and what the convergence/result means.</p>
        <textarea className="t-input" style={{ minHeight: 120 }} value={explanation} onChange={(e) => setExplanation(e.target.value)} disabled={readOnly} placeholder="Our f(a) and f(b) had opposite signs, so..." />
        {!readOnly ? <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button className="t-btn t-btn--secondary" onClick={() => void saveExplanation()} disabled={busy !== null}>{busy === "explanation" ? "Saving…" : "Save explanation"}</button>
          <button className="t-btn" onClick={() => void submit()} disabled={busy !== null || attempt.status === "submitted" || attempt.status === "reviewed"}>{busy === "submit" ? "Submitting…" : "Submit for review"}</button>
        </div> : null}
        <p className="t-help" style={{ margin: 0 }}>Status: <StatusBadge status={attempt.status} /></p>
      </section>
    </div>
  );
}
