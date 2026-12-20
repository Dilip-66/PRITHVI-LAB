"use client";

/**
 * PRITHVI LAB · precision measurement workspace.
 *
 * Renders the Vernier caliper / micrometer student workflow inside the
 * existing group workspace. Raw scale readings are preserved exactly as
 * entered; observed and corrected values are always derived by the shared
 * measurement engine. Offline saves use the existing IndexedDB queue.
 */

import { useCallback, useEffect, useState } from "react";
import {
  addMeasurementReadingAuthed,
  ApiError,
  getGroupToken,
  getMeasurementResultsAuthed,
  saveExplanationAuthed,
  saveMeasurementPredictionAuthed,
  submitGroupAttempt,
  updateMeasurementConfigurationAuthed,
  type GroupAttemptView,
  type MeasurementResultsView,
} from "@/lib/api";
import {
  correctedReading,
  micrometerObserved,
  summarizeReadings,
  vernierObserved,
} from "@/lib/measurement/measurement";
import {
  enqueueOp,
  listPendingOps,
  type MeasurementConfigurationPayload,
  type MeasurementPredictionPayload,
  type MeasurementReadingPayload,
} from "@/features/offline/offline";
import { StatusBadge } from "@/components/common/States";

interface PendingState {
  readings: MeasurementReadingPayload[];
  prediction: MeasurementPredictionPayload | null;
  configuration: MeasurementConfigurationPayload | null;
}

const EMPTY_PENDING: PendingState = { readings: [], prediction: null, configuration: null };

export function MeasurementWorkspace({
  attempt,
  onRefresh,
  readOnly,
}: {
  attempt: GroupAttemptView;
  onRefresh: () => void | Promise<void>;
  readOnly: boolean;
}) {
  const configuration = attempt.measurement_configuration ?? null;
  const isVernier = configuration?.instrument === "vernier_caliper";
  const savedReadings = attempt.measurement_readings ?? [];

  const [pending, setPending] = useState<PendingState>(EMPTY_PENDING);
  const [zeroError, setZeroError] = useState(String(configuration?.zero_error_mm ?? 0));
  const [scaleSpec, setScaleSpec] = useState(
    String(isVernier ? configuration?.vernier_divisions ?? 50 : configuration?.thimble_divisions ?? 50),
  );
  const [pitchOrMsd, setPitchOrMsd] = useState(
    String(isVernier ? configuration?.main_scale_division_mm ?? 1 : configuration?.pitch_mm ?? 0.5),
  );
  const [predictionValue, setPredictionValue] = useState("");
  const [predictionNote, setPredictionNote] = useState("");
  const [mainScale, setMainScale] = useState("");
  const [division, setDivision] = useState("");
  const [explanation, setExplanation] = useState(attempt.explanation ?? "");
  const [results, setResults] = useState<MeasurementResultsView | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ kind: "info" | "error" | "ok"; text: string } | null>(null);

  const loadPending = useCallback(async () => {
    try {
      const ops = await listPendingOps(attempt.attempt_id);
      const next: PendingState = { readings: [], prediction: null, configuration: null };
      for (const op of ops) {
        if (op.sync_status === "synced") continue;
        if (op.entity_type === "measurement_reading") {
          next.readings.push(op.payload as MeasurementReadingPayload);
        } else if (op.entity_type === "measurement_prediction") {
          next.prediction = op.payload as MeasurementPredictionPayload;
        } else if (op.entity_type === "measurement_configuration") {
          next.configuration = op.payload as MeasurementConfigurationPayload;
        }
      }
      setPending(next);
    } catch {
      setPending(EMPTY_PENDING);
    }
  }, [attempt.attempt_id]);

  useEffect(() => {
    // Reading pending operations from IndexedDB is an external-system
    // subscription; the state update happens after the async read.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadPending();
  }, [loadPending]);

  const leastCount = isVernier
    ? Number(pitchOrMsd) / Number(scaleSpec)
    : Number(pitchOrMsd) / Number(scaleSpec);

  const zeroErrorValue = Number(zeroError);
  const correction = Number.isFinite(zeroErrorValue) ? -zeroErrorValue : 0;

  const preview = (() => {
    const main = Number(mainScale);
    const div = Number(division);
    if (mainScale.trim() === "" || division.trim() === "") return null;
    try {
      const observed = isVernier
        ? vernierObserved(main, div, {
            mainScaleDivisionMm: Number(pitchOrMsd),
            vernierDivisions: Number(scaleSpec),
          })
        : micrometerObserved(main, div, {
            pitchMm: Number(pitchOrMsd),
            thimbleDivisions: Number(scaleSpec),
          });
      return { observed, corrected: correctedReading(observed, zeroErrorValue) };
    } catch (error) {
      return { error: error instanceof Error ? error.message : "Invalid reading." };
    }
  })();

  const allCorrected = [
    ...savedReadings.map((reading) => reading.corrected_mm),
    ...pending.readings.map((reading) => {
      const observed = isVernier
        ? vernierObserved(reading.main_scale_reading_mm, reading.scale_division, {
            mainScaleDivisionMm: configuration?.main_scale_division_mm ?? 1,
            vernierDivisions: configuration?.vernier_divisions ?? 50,
          })
        : micrometerObserved(reading.main_scale_reading_mm, reading.scale_division, {
            pitchMm: configuration?.pitch_mm ?? 0.5,
            thimbleDivisions: configuration?.thimble_divisions ?? 50,
          });
      return correctedReading(observed, configuration?.zero_error_mm ?? 0);
    }),
  ];

  const localSummary = (() => {
    if (allCorrected.length === 0) return null;
    try {
      return summarizeReadings(allCorrected, configuration?.least_count_mm ?? leastCount);
    } catch {
      return null;
    }
  })();

  useEffect(() => {
    if (readOnly || allCorrected.length === 0) return;
    const token = getGroupToken();
    if (!token || typeof navigator === "undefined" || !navigator.onLine) return;
    getMeasurementResultsAuthed(attempt.attempt_id, token)
      .then(setResults)
      .catch(() => setResults(null));
  }, [attempt.attempt_id, attempt.revision_number, allCorrected.length, readOnly]);

  const saveConfiguration = async () => {
    setBusy("configuration");
    setBanner(null);
    const payload: MeasurementConfigurationPayload = isVernier
      ? { zero_error_mm: zeroErrorValue, main_scale_division_mm: Number(pitchOrMsd), vernier_divisions: Number(scaleSpec) }
      : { zero_error_mm: zeroErrorValue, pitch_mm: Number(pitchOrMsd), thimble_divisions: Number(scaleSpec) };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await updateMeasurementConfigurationAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Instrument specification saved." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "measurement_configuration", attempt_id: attempt.attempt_id, payload });
        setPending((current) => ({ ...current, configuration: payload }));
        setBanner({ kind: "info", text: "Specification saved on this device — it will sync automatically." });
      }
    } finally {
      setBusy(null);
    }
  };

  const savePrediction = async () => {
    const value = Number(predictionValue);
    if (!Number.isFinite(value) || value <= 0) {
      setBanner({ kind: "error", text: "Enter a positive expected measurement in millimetres." });
      return;
    }
    setBusy("prediction");
    setBanner(null);
    const payload: MeasurementPredictionPayload = {
      predicted_value_mm: value,
      explanation: predictionNote.trim() || null,
      confidence: null,
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await saveMeasurementPredictionAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Prediction locked in as evidence." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "measurement_prediction", attempt_id: attempt.attempt_id, payload });
        setPending((current) => ({ ...current, prediction: payload }));
        setBanner({ kind: "info", text: "Prediction saved on this device — it will sync automatically." });
      }
    } finally {
      setBusy(null);
    }
  };

  const recordReading = async () => {
    const main = Number(mainScale);
    const div = Number(division);
    if (preview === null || "error" in preview) {
      setBanner({ kind: "error", text: "Enter a valid main-scale reading and scale division first." });
      return;
    }
    setBusy("reading");
    setBanner(null);
    const trialNumber = savedReadings.length + pending.readings.length + 1;
    const payload: MeasurementReadingPayload = {
      trial_number: trialNumber,
      main_scale_reading_mm: main,
      scale_division: div,
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await addMeasurementReadingAuthed(attempt.attempt_id, payload, token);
      setMainScale("");
      setDivision("");
      setBanner({ kind: "ok", text: `Reading ${trialNumber} recorded — raw evidence is never overwritten.` });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueueOp({ entity_type: "measurement_reading", attempt_id: attempt.attempt_id, payload });
        setPending((current) => ({ ...current, readings: [...current.readings, payload] }));
        setMainScale("");
        setDivision("");
        setBanner({ kind: "info", text: `Reading ${trialNumber} saved on this device — it will sync automatically.` });
      }
    } finally {
      setBusy(null);
    }
  };

  const saveExplanation = async () => {
    const text = explanation.trim();
    if (text.length < 20) {
      setBanner({ kind: "error", text: "Write a short paragraph with evidence before saving." });
      return;
    }
    setBusy("explanation");
    setBanner(null);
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
    } finally {
      setBusy(null);
    }
  };

  const submit = async () => {
    setBusy("submit");
    setBanner(null);
    const token = getGroupToken();
    try {
      // Persist a freshly typed explanation before locking the evidence.
      const text = explanation.trim();
      if (token && text.length >= 20 && text !== attempt.explanation) {
        await saveExplanationAuthed(attempt.attempt_id, text, token);
      }
      await submitGroupAttempt(attempt.attempt_id);
      setBanner({ kind: "ok", text: "Submitted. Your teacher can now review your measurements." });
      await onRefresh();
    } catch (error) {
      setBanner({ kind: "error", text: error instanceof ApiError ? error.message : "Could not submit." });
    } finally {
      setBusy(null);
    }
  };

  const prediction = attempt.measurement_prediction ?? pending.prediction;
  const effectiveZeroError = (pending.configuration?.zero_error_mm as number | undefined) ?? configuration?.zero_error_mm ?? 0;
  const effectiveCorrection = -effectiveZeroError;
  const canSubmit = Boolean(prediction) && savedReadings.length + pending.readings.length > 0 && Boolean(attempt.explanation || explanation.trim().length >= 20);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {banner ? (
        <div className={`lab-banner lab-banner--${banner.kind === "error" ? "error" : banner.kind === "ok" ? "ok" : "info"}`} role="status">
          {banner.text}
        </div>
      ) : null}

      {/* Instrument + configuration */}
      <section className="t-card" aria-labelledby="measurement-instrument">
        <span className="subject-pill">{isVernier ? "Vernier caliper" : "Micrometer screw gauge"}</span>
        <h2 id="measurement-instrument" className="t-card-title" style={{ marginTop: 8 }}>
          {isVernier ? "Main scale + vernier coincidence" : "Sleeve + thimble reading"}
        </h2>
        <p className="t-help" style={{ margin: "2px 0 10px" }}>
          Least count = {isVernier ? "main-scale division ÷ vernier divisions" : "pitch ÷ thimble divisions"} ={" "}
          <strong>{leastCount.toFixed(3)} mm</strong>. Zero error is what the instrument reads when fully closed;
          correction = −zero error, so corrected = observed − zero error.
        </p>

        <div className="t-kpi-grid">
          <div className="t-kpi"><span className="t-kpi-value">{leastCount.toFixed(3)}</span><span className="t-kpi-label">Least count (mm)</span></div>
          <div className="t-kpi"><span className="t-kpi-value">{effectiveZeroError.toFixed(2)}</span><span className="t-kpi-label">Zero error (mm)</span></div>
          <div className="t-kpi"><span className="t-kpi-value">{effectiveCorrection.toFixed(2)}</span><span className="t-kpi-label">Zero correction (mm)</span></div>
        </div>

        <div className="t-grid-2" style={{ marginTop: 12 }}>
          <div className="t-field">
            <label className="t-label" htmlFor="measurement-zero-error">Zero error (mm) — signed</label>
            <input id="measurement-zero-error" className="t-input" type="number" step={0.01} value={zeroError} onChange={(event) => setZeroError(event.target.value)} disabled={readOnly || savedReadings.length > 0} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="measurement-scale-spec">{isVernier ? "Vernier divisions" : "Thimble divisions"}</label>
            <input id="measurement-scale-spec" className="t-input" type="number" min={1} value={scaleSpec} onChange={(event) => setScaleSpec(event.target.value)} disabled={readOnly || savedReadings.length > 0} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="measurement-scale-step">{isVernier ? "Main-scale division (mm)" : "Pitch (mm)"}</label>
            <input id="measurement-scale-step" className="t-input" type="number" min={0.001} step={0.1} value={pitchOrMsd} onChange={(event) => setPitchOrMsd(event.target.value)} disabled={readOnly || savedReadings.length > 0} />
          </div>
          <div className="t-field" style={{ alignSelf: "end" }}>
            <button type="button" className="t-btn t-btn--ghost" onClick={saveConfiguration} disabled={readOnly || savedReadings.length > 0 || busy !== null}>
              {busy === "configuration" ? "Saving…" : "Save instrument specification"}
            </button>
          </div>
        </div>
      </section>

      {/* Prediction */}
      <section className="t-card" aria-labelledby="measurement-prediction">
        <span className="subject-pill">Predict</span>
        <h2 id="measurement-prediction" className="t-card-title" style={{ marginTop: 8 }}>What do you expect to measure?</h2>
        {prediction ? (
          <p className="t-help" style={{ margin: "4px 0 0" }}>
            Committed prediction: <strong>{prediction.predicted_value_mm.toFixed(2)} mm</strong>
            {prediction.explanation ? ` — ${prediction.explanation}` : ""}
          </p>
        ) : (
          <>
            <div className="t-grid-2" style={{ marginTop: 8 }}>
              <div className="t-field">
                <label className="t-label" htmlFor="measurement-predicted">Expected measurement (mm)</label>
                <input id="measurement-predicted" className="t-input" type="number" min={0} step={0.01} value={predictionValue} onChange={(event) => setPredictionValue(event.target.value)} disabled={readOnly} />
              </div>
              <div className="t-field">
                <label className="t-label" htmlFor="measurement-prediction-note">Why do you expect it?</label>
                <input id="measurement-prediction-note" className="t-input" value={predictionNote} onChange={(event) => setPredictionNote(event.target.value)} disabled={readOnly} />
              </div>
            </div>
            <button type="button" className="t-btn" onClick={savePrediction} disabled={readOnly || busy !== null}>
              {busy === "prediction" ? "Saving…" : "Lock in prediction"}
            </button>
          </>
        )}
      </section>

      {/* Readings */}
      <section className="t-card" aria-labelledby="measurement-readings">
        <span className="subject-pill">Measure</span>
        <h2 id="measurement-readings" className="t-card-title" style={{ marginTop: 8 }}>Record a real reading</h2>
        <div className="t-grid-2" style={{ marginTop: 8 }}>
          <div>
            <div className="t-field">
              <label className="t-label" htmlFor="measurement-main-scale">{isVernier ? "Main scale reading (mm)" : "Sleeve reading (mm)"}</label>
              <input id="measurement-main-scale" className="t-input" type="number" min={0} step={0.01} value={mainScale} onChange={(event) => setMainScale(event.target.value)} disabled={readOnly} />
            </div>
            <div className="t-field">
              <label className="t-label" htmlFor="measurement-division">{isVernier ? "Coinciding vernier division" : "Thimble division"}</label>
              <input id="measurement-division" className="t-input" type="number" min={0} step={1} value={division} onChange={(event) => setDivision(event.target.value)} disabled={readOnly} />
            </div>
            <button type="button" className="t-btn" onClick={recordReading} disabled={readOnly || busy !== null}>
              {busy === "reading" ? "Recording…" : "Append reading"}
            </button>
            <p className="t-help" style={{ marginTop: 8 }}>Readings are appended: a wrong value gets a new trial, never an overwrite.</p>
          </div>
          <div className="lab-panel" style={{ padding: 14 }} aria-live="polite">
            <div className="t-label" style={{ margin: 0 }}>Live calculation</div>
            {preview === null ? (
              <p className="t-help" style={{ margin: "6px 0 0" }}>Enter the raw scale values to preview the observed and corrected reading.</p>
            ) : "error" in preview ? (
              <p role="alert" className="t-help" style={{ margin: "6px 0 0", color: "#b00020" }}>{preview.error}</p>
            ) : (
              <ul style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.8, fontSize: 14 }}>
                <li>Observed = main + division × least count = <strong>{preview.observed.toFixed(3)} mm</strong></li>
                <li>Correction = −zero error = <strong>{correction.toFixed(3)} mm</strong></li>
                <li>Corrected = observed + correction = <strong>{preview.corrected.toFixed(3)} mm</strong></li>
              </ul>
            )}
          </div>
        </div>

        <div className="t-table-wrap" style={{ marginTop: 12 }}>
          <table className="t-table">
            <thead>
              <tr><th>#</th><th>Raw main scale</th><th>Division</th><th>Observed (mm)</th><th>Zero error</th><th>Corrected (mm)</th><th>State</th></tr>
            </thead>
            <tbody>
              {savedReadings.length === 0 && pending.readings.length === 0 ? (
                <tr><td colSpan={7} className="t-help" style={{ textAlign: "center", padding: 18 }}>No readings yet.</td></tr>
              ) : (
                <>
                  {savedReadings.map((reading) => (
                    <tr key={`saved-${reading.trial_number}`}>
                      <td>{reading.trial_number}</td>
                      <td>{reading.main_scale_reading_mm}</td>
                      <td>{reading.scale_division}</td>
                      <td>{reading.observed_mm.toFixed(3)}</td>
                      <td>{reading.zero_error_mm.toFixed(2)}</td>
                      <td>{reading.corrected_mm.toFixed(3)}</td>
                      <td><StatusBadge status={reading.status} /></td>
                    </tr>
                  ))}
                  {pending.readings.map((reading) => (
                    <tr key={`pending-${reading.trial_number}`}>
                      <td>{reading.trial_number}</td>
                      <td>{reading.main_scale_reading_mm}</td>
                      <td>{reading.scale_division}</td>
                      <td>—</td>
                      <td>—</td>
                      <td>—</td>
                      <td><span className="t-badge t-badge--pending">pending sync</span></td>
                    </tr>
                  ))}
                </>
              )}
            </tbody>
          </table>
        </div>
      </section>

      {/* Results */}
      <section className="t-card" aria-labelledby="measurement-results">
        <span className="subject-pill">Calculate</span>
        <h2 id="measurement-results" className="t-card-title" style={{ marginTop: 8 }}>Mean and uncertainty</h2>
        {localSummary ? (
          <div className="t-chip-row" style={{ marginTop: 6 }}>
            <span className="t-chip">n = {localSummary.count}</span>
            <span className="t-chip">Mean {localSummary.meanMm.toFixed(3)} mm</span>
            {localSummary.standardDeviationMm !== null ? <span className="t-chip">σ {localSummary.standardDeviationMm.toFixed(4)} mm</span> : null}
            {localSummary.standardErrorMm !== null ? <span className="t-chip">SE {localSummary.standardErrorMm.toFixed(4)} mm</span> : null}
            {localSummary.combinedUncertaintyMm !== null ? <span className="t-chip">u {localSummary.combinedUncertaintyMm.toFixed(4)} mm</span> : null}
            {results?.prediction_absolute_error_mm !== null && results?.prediction_absolute_error_mm !== undefined ? (
              <span className="t-chip">vs prediction {results.prediction_absolute_error_mm.toFixed(3)} mm</span>
            ) : null}
          </div>
        ) : (
          <p className="t-help" style={{ margin: "6px 0 0" }}>Record at least one reading to compute the mean.</p>
        )}
      </section>

      {/* Explain + submit */}
      <section className="t-card" aria-labelledby="measurement-explanation">
        <span className="subject-pill">Explain</span>
        <h2 id="measurement-explanation" className="t-card-title" style={{ marginTop: 8 }}>Defend your measurement</h2>
        <textarea
          id="measurement-explanation"
          className="t-textarea"
          style={{ minHeight: 120, marginTop: 8 }}
          value={explanation}
          onChange={(event) => setExplanation(event.target.value)}
          placeholder="Our mean corrected reading was… The spread came from…"
          disabled={readOnly}
        />
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 10 }}>
          {!readOnly ? (
            <button type="button" className="t-btn t-btn--ghost" onClick={saveExplanation} disabled={busy !== null}>
              {busy === "explanation" ? "Saving…" : "Save explanation"}
            </button>
          ) : null}
          {!readOnly ? (
            <button type="button" className="t-btn" onClick={submit} disabled={busy !== null || !canSubmit}>
              {busy === "submit" ? "Submitting…" : "Submit investigation"}
            </button>
          ) : (
            <p className="t-help" style={{ margin: 0 }}>Submitted — evidence is locked for teacher review.</p>
          )}
        </div>
        {!readOnly && !canSubmit ? (
          <p className="t-help" style={{ marginTop: 8 }}>Complete a prediction, at least one reading and an explanation to enable submission.</p>
        ) : null}
      </section>
    </div>
  );
}
