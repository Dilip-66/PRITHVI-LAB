"use client";

/**
 * PRITHVI LAB · solution calorimetry workspace.
 *
 * Renders the strong acid / strong base neutralization workflow inside
 * the existing group workspace. Raw temperatures are preserved exactly
 * as entered; every heat and molar enthalpy is derived by the shared
 * calorimetry engine. Offline saves use the existing IndexedDB queue.
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  addCalorimetryObservationAuthed,
  ApiError,
  getCalorimetryResultsAuthed,
  getGroupToken,
  saveCalorimetryPredictionAuthed,
  saveExplanationAuthed,
  submitGroupAttempt,
  updateCalorimetryConfigurationAuthed,
  type CalorimetryResultsView,
  type GroupAttemptView,
} from "@/lib/api";
import {
  ASSUMPTIONS,
  CalorimetryError,
  computeObservation,
  summarizeMolarEnthalpies,
} from "@/lib/calorimetry/calorimetry";
import {
  enqueueOp,
  listPendingOps,
  type CalorimetryConfigurationPayload,
  type CalorimetryObservationPayload,
  type CalorimetryPredictionPayload,
} from "@/features/offline/offline";
import { StatusBadge } from "@/components/common/States";

interface PendingState {
  configuration: CalorimetryConfigurationPayload | null;
  prediction: CalorimetryPredictionPayload | null;
  observations: CalorimetryObservationPayload[];
}

const EMPTY_PENDING: PendingState = { configuration: null, prediction: null, observations: [] };

function numberOrEmpty(value: number | undefined | null): string {
  return value === undefined || value === null ? "" : String(value);
}

export function CalorimetryWorkspace({
  attempt,
  onRefresh,
  readOnly,
}: {
  attempt: GroupAttemptView;
  onRefresh: () => void | Promise<void>;
  readOnly: boolean;
}) {
  const configuration = attempt.calorimetry_configuration ?? null;
  const savedObservations = useMemo(
    () => attempt.calorimetry_observations ?? [],
    [attempt.calorimetry_observations],
  );

  const [pending, setPending] = useState<PendingState>(EMPTY_PENDING);
  const [mass, setMass] = useState(numberOrEmpty(configuration?.solution_mass_g));
  const [capacity, setCapacity] = useState(numberOrEmpty(configuration?.specific_heat_capacity_j_g_k));
  const [calorimeter, setCalorimeter] = useState(numberOrEmpty(configuration?.calorimeter_heat_capacity_j_k ?? 0));
  const [acidConc, setAcidConc] = useState(numberOrEmpty(configuration?.acid_concentration_mol_l));
  const [acidVol, setAcidVol] = useState(numberOrEmpty(configuration?.acid_volume_ml));
  const [baseConc, setBaseConc] = useState(numberOrEmpty(configuration?.base_concentration_mol_l));
  const [baseVol, setBaseVol] = useState(numberOrEmpty(configuration?.base_volume_ml));
  const [predictionValue, setPredictionValue] = useState("");
  const [predictionNote, setPredictionNote] = useState("");
  const [initialTemperature, setInitialTemperature] = useState("");
  const [finalTemperature, setFinalTemperature] = useState("");
  const [explanation, setExplanation] = useState(attempt.explanation ?? "");
  const [results, setResults] = useState<CalorimetryResultsView | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ kind: "info" | "error" | "ok"; text: string } | null>(null);

  const specificationLocked = readOnly || savedObservations.length > 0 || pending.observations.length > 0;

  const loadPending = useCallback(async () => {
    try {
      const ops = await listPendingOps(attempt.attempt_id);
      const next: PendingState = { configuration: null, prediction: null, observations: [] };
      for (const op of ops) {
        if (op.sync_status === "synced") continue;
        if (op.entity_type === "calorimetry_configuration") next.configuration = op.payload as CalorimetryConfigurationPayload;
        else if (op.entity_type === "calorimetry_prediction") next.prediction = op.payload as CalorimetryPredictionPayload;
        else if (op.entity_type === "calorimetry_observation") next.observations.push(op.payload as CalorimetryObservationPayload);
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

  const specification = useMemo(
    () => ({
      solutionMassG: Number(mass),
      specificHeatCapacityJgK: Number(capacity),
      calorimeterHeatCapacityJK: Number(calorimeter || 0),
      acidConcentrationMolL: Number(acidConc),
      acidVolumeMl: Number(acidVol),
      baseConcentrationMolL: Number(baseConc),
      baseVolumeMl: Number(baseVol),
    }),
    [mass, capacity, calorimeter, acidConc, acidVol, baseConc, baseVol],
  );

  const specificationComplete =
    [mass, capacity, acidConc, acidVol, baseConc, baseVol].every((value) => value.trim() !== "") &&
    Number(mass) > 0 &&
    Number(capacity) > 0 &&
    Number(acidConc) > 0 &&
    Number(acidVol) > 0 &&
    Number(baseConc) > 0 &&
    Number(baseVol) > 0;

  const preview = (() => {
    if (!specificationComplete) return null;
    if (initialTemperature.trim() === "" || finalTemperature.trim() === "") return null;
    try {
      return computeObservation(specification, Number(initialTemperature), Number(finalTemperature));
    } catch (error) {
      return { error: error instanceof CalorimetryError ? error.message : "Invalid observation." };
    }
  })();

  const localSummary = useMemo(() => {
    if (!specificationComplete || savedObservations.length + pending.observations.length === 0) return null;
    try {
      const enthalpies = [
        ...savedObservations.map(
          (observation) =>
            computeObservation(specification, observation.initial_temperature_c, observation.final_temperature_c)
              .molarEnthalpyKjMol,
        ),
        ...pending.observations.map(
          (observation) =>
            computeObservation(specification, observation.initial_temperature_c, observation.final_temperature_c)
              .molarEnthalpyKjMol,
        ),
      ];
      return summarizeMolarEnthalpies(enthalpies);
    } catch {
      return null;
    }
  }, [specification, specificationComplete, savedObservations, pending.observations]);

  useEffect(() => {
    if (readOnly || savedObservations.length === 0) return;
    const token = getGroupToken();
    if (!token || typeof navigator === "undefined" || !navigator.onLine) return;
    getCalorimetryResultsAuthed(attempt.attempt_id, token)
      .then(setResults)
      .catch(() => setResults(null));
  }, [attempt.attempt_id, attempt.revision_number, savedObservations.length, readOnly]);

  const enqueue = async (entity_type: "calorimetry_configuration" | "calorimetry_prediction" | "calorimetry_observation", payload: CalorimetryConfigurationPayload | CalorimetryPredictionPayload | CalorimetryObservationPayload) => {
    await enqueueOp({ entity_type, attempt_id: attempt.attempt_id, payload });
  };

  const saveConfiguration = async () => {
    if (!specificationComplete) {
      setBanner({ kind: "error", text: "Enter every field: solution mass, specific heat capacity, both concentrations and both volumes." });
      return;
    }
    setBusy("configuration");
    setBanner(null);
    const payload: CalorimetryConfigurationPayload = {
      solution_mass_g: specification.solutionMassG,
      specific_heat_capacity_j_g_k: specification.specificHeatCapacityJgK,
      calorimeter_heat_capacity_j_k: specification.calorimeterHeatCapacityJK,
      acid_concentration_mol_l: specification.acidConcentrationMolL,
      acid_volume_ml: specification.acidVolumeMl,
      base_concentration_mol_l: specification.baseConcentrationMolL,
      base_volume_ml: specification.baseVolumeMl,
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await updateCalorimetryConfigurationAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Solution and calorimeter specification saved." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueue("calorimetry_configuration", payload);
        setPending((current) => ({ ...current, configuration: payload }));
        setBanner({ kind: "info", text: "Specification saved on this device — it will sync automatically." });
      }
    } finally {
      setBusy(null);
    }
  };

  const savePrediction = async () => {
    const value = Number(predictionValue);
    if (!Number.isFinite(value) || value === 0) {
      setBanner({ kind: "error", text: "Enter a non-zero expected molar enthalpy (kJ/mol)." });
      return;
    }
    setBusy("prediction");
    setBanner(null);
    const payload: CalorimetryPredictionPayload = {
      predicted_molar_enthalpy_kj_mol: value,
      explanation: predictionNote.trim() || null,
      confidence: null,
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await saveCalorimetryPredictionAuthed(attempt.attempt_id, payload, token);
      setBanner({ kind: "ok", text: "Prediction locked in as evidence." });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueue("calorimetry_prediction", payload);
        setPending((current) => ({ ...current, prediction: payload }));
        setBanner({ kind: "info", text: "Prediction saved on this device — it will sync automatically." });
      }
    } finally {
      setBusy(null);
    }
  };

  const recordObservation = async () => {
    if (!specificationComplete) {
      setBanner({ kind: "error", text: "Complete the specification before recording temperatures." });
      return;
    }
    if (preview === null || "error" in preview || preview === undefined) {
      setBanner({ kind: "error", text: "Enter valid initial and final temperatures first." });
      return;
    }
    setBusy("observation");
    setBanner(null);
    const trialNumber = savedObservations.length + pending.observations.length + 1;
    const payload: CalorimetryObservationPayload = {
      trial_number: trialNumber,
      initial_temperature_c: Number(initialTemperature),
      final_temperature_c: Number(finalTemperature),
    };
    const token = getGroupToken();
    try {
      if (!navigator.onLine || !token) throw new ApiError("Network unavailable", 0);
      await addCalorimetryObservationAuthed(attempt.attempt_id, payload, token);
      setInitialTemperature("");
      setFinalTemperature("");
      setBanner({ kind: "ok", text: `Observation ${trialNumber} recorded — raw temperatures are never overwritten.` });
      await onRefresh();
    } catch (error) {
      if (error instanceof ApiError && error.status !== 0 && error.status !== 401) {
        setBanner({ kind: "error", text: error.message });
      } else {
        await enqueue("calorimetry_observation", payload);
        setPending((current) => ({ ...current, observations: [...current.observations, payload] }));
        setInitialTemperature("");
        setFinalTemperature("");
        setBanner({ kind: "info", text: `Observation ${trialNumber} saved on this device — it will sync automatically.` });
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
      const text = explanation.trim();
      if (token && text.length >= 20 && text !== attempt.explanation) {
        await saveExplanationAuthed(attempt.attempt_id, text, token);
      }
      await submitGroupAttempt(attempt.attempt_id);
      setBanner({ kind: "ok", text: "Submitted. Your teacher can now review your calorimetry evidence." });
      await onRefresh();
    } catch (error) {
      setBanner({ kind: "error", text: error instanceof ApiError ? error.message : "Could not submit." });
    } finally {
      setBusy(null);
    }
  };

  const prediction = attempt.calorimetry_prediction ?? pending.prediction;
  const effectiveMoles = configuration?.moles_neutralized_mol ?? null;
  const effectiveLimiting = configuration?.limiting_reagent ?? null;
  const canSubmit =
    Boolean(prediction) &&
    savedObservations.length + pending.observations.length > 0 &&
    Boolean(attempt.explanation || explanation.trim().length >= 20);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {banner ? (
        <div className={`lab-banner lab-banner--${banner.kind === "error" ? "error" : banner.kind === "ok" ? "ok" : "info"}`} role="status">
          {banner.text}
        </div>
      ) : null}

      {/* Specification */}
      <section className="t-card" aria-labelledby="calorimetry-specification">
        <span className="subject-pill">Specification</span>
        <h2 id="calorimetry-specification" className="t-card-title" style={{ marginTop: 8 }}>
          Solution and calorimeter
        </h2>
        <p className="t-help" style={{ margin: "2px 0 10px" }}>
          Nothing is assumed: enter the mass and specific heat capacity of the mixed solution, the calorimeter heat
          capacity (0 if negligible) and both reactant concentrations and volumes. The limiting reagent is derived
          from the 1:1 neutralization.
        </p>

        <div className="t-kpi-grid">
          <div className="t-kpi">
            <span className="t-kpi-value">{effectiveMoles !== null ? effectiveMoles.toFixed(4) : "—"}</span>
            <span className="t-kpi-label">Moles neutralized (mol)</span>
          </div>
          <div className="t-kpi">
            <span className="t-kpi-value">{effectiveLimiting ?? "—"}</span>
            <span className="t-kpi-label">Limiting reagent</span>
          </div>
          <div className="t-kpi">
            <span className="t-kpi-value">{Number(calorimeter || 0).toFixed(1)}</span>
            <span className="t-kpi-label">C_calorimeter (J/K)</span>
          </div>
        </div>

        <div className="t-grid-2" style={{ marginTop: 12 }}>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-mass">Solution mass (g)</label>
            <input id="cal-mass" className="t-input" type="number" min={0} step={0.01} value={mass} onChange={(event) => setMass(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-capacity">Specific heat capacity (J g⁻¹ K⁻¹)</label>
            <input id="cal-capacity" className="t-input" type="number" min={0} step={0.01} value={capacity} onChange={(event) => setCapacity(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-calorimeter">Calorimeter heat capacity (J/K)</label>
            <input id="cal-calorimeter" className="t-input" type="number" min={0} step={0.1} value={calorimeter} onChange={(event) => setCalorimeter(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-acid-conc">Acid concentration (mol/L)</label>
            <input id="cal-acid-conc" className="t-input" type="number" min={0} step={0.001} value={acidConc} onChange={(event) => setAcidConc(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-acid-vol">Acid volume (mL)</label>
            <input id="cal-acid-vol" className="t-input" type="number" min={0} step={0.1} value={acidVol} onChange={(event) => setAcidVol(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-base-conc">Base concentration (mol/L)</label>
            <input id="cal-base-conc" className="t-input" type="number" min={0} step={0.001} value={baseConc} onChange={(event) => setBaseConc(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="cal-base-vol">Base volume (mL)</label>
            <input id="cal-base-vol" className="t-input" type="number" min={0} step={0.1} value={baseVol} onChange={(event) => setBaseVol(event.target.value)} disabled={specificationLocked} />
          </div>
          <div className="t-field" style={{ alignSelf: "end" }}>
            <button type="button" className="t-btn t-btn--ghost" onClick={saveConfiguration} disabled={specificationLocked || busy !== null}>
              {busy === "configuration" ? "Saving…" : "Save specification"}
            </button>
          </div>
        </div>
        {pending.configuration ? (
          <p className="t-help" style={{ marginTop: 8 }}>A newer specification is saved on this device and will sync automatically.</p>
        ) : null}
      </section>

      {/* Prediction */}
      <section className="t-card" aria-labelledby="calorimetry-prediction">
        <span className="subject-pill">Predict</span>
        <h2 id="calorimetry-prediction" className="t-card-title" style={{ marginTop: 8 }}>What molar enthalpy do you expect?</h2>
        {prediction ? (
          <p className="t-help" style={{ margin: "4px 0 0" }}>
            Committed prediction: <strong>{prediction.predicted_molar_enthalpy_kj_mol.toFixed(2)} kJ/mol</strong>
            {prediction.explanation ? ` — ${prediction.explanation}` : ""}
          </p>
        ) : (
          <>
            <div className="t-grid-2" style={{ marginTop: 8 }}>
              <div className="t-field">
                <label className="t-label" htmlFor="cal-predicted">Expected ΔH (kJ/mol) — negative if exothermic</label>
                <input id="cal-predicted" className="t-input" type="number" step={0.01} value={predictionValue} onChange={(event) => setPredictionValue(event.target.value)} disabled={readOnly} />
              </div>
              <div className="t-field">
                <label className="t-label" htmlFor="cal-prediction-note">Why do you expect it?</label>
                <input id="cal-prediction-note" className="t-input" value={predictionNote} onChange={(event) => setPredictionNote(event.target.value)} disabled={readOnly} />
              </div>
            </div>
            <button type="button" className="t-btn" onClick={savePrediction} disabled={readOnly || busy !== null}>
              {busy === "prediction" ? "Saving…" : "Lock in prediction"}
            </button>
          </>
        )}
      </section>

      {/* Observations */}
      <section className="t-card" aria-labelledby="calorimetry-observations">
        <span className="subject-pill">Measure</span>
        <h2 id="calorimetry-observations" className="t-card-title" style={{ marginTop: 8 }}>Record the temperatures</h2>
        <div className="t-grid-2" style={{ marginTop: 8 }}>
          <div>
            <div className="t-field">
              <label className="t-label" htmlFor="cal-t-initial">Initial temperature (°C)</label>
              <input id="cal-t-initial" className="t-input" type="number" step={0.001} value={initialTemperature} onChange={(event) => setInitialTemperature(event.target.value)} disabled={readOnly} />
            </div>
            <div className="t-field">
              <label className="t-label" htmlFor="cal-t-final">Final (corrected) temperature (°C)</label>
              <input id="cal-t-final" className="t-input" type="number" step={0.001} value={finalTemperature} onChange={(event) => setFinalTemperature(event.target.value)} disabled={readOnly} />
            </div>
            <button type="button" className="t-btn" onClick={recordObservation} disabled={readOnly || busy !== null}>
              {busy === "observation" ? "Recording…" : "Append observation"}
            </button>
            <p className="t-help" style={{ marginTop: 8 }}>Observations are appended: a wrong value gets a new trial, never an overwrite.</p>
          </div>
          <div className="lab-panel" style={{ padding: 14 }} aria-live="polite">
            <div className="t-label" style={{ margin: 0 }}>Live calculation</div>
            {preview === null ? (
              <p className="t-help" style={{ margin: "6px 0 0" }}>Complete the specification and enter both temperatures to preview the heat balance.</p>
            ) : "error" in preview ? (
              <p role="alert" className="t-help" style={{ margin: "6px 0 0", color: "#b00020" }}>{preview.error}</p>
            ) : (
              <ul style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.8, fontSize: 14 }}>
                <li>ΔT = T_final − T_initial = <strong>{preview.deltaTC.toFixed(3)} K</strong></li>
                <li>q_solution = m·c·ΔT = <strong>{preview.qSolutionJ.toFixed(1)} J</strong></li>
                <li>q_calorimeter = C_cal·ΔT = <strong>{preview.qCalorimeterJ.toFixed(1)} J</strong></li>
                <li>q_reaction = −(q_solution + q_calorimeter) = <strong>{preview.qReactionJ.toFixed(1)} J</strong></li>
                <li>ΔH = q_reaction / n = <strong>{preview.molarEnthalpyKjMol.toFixed(2)} kJ/mol</strong></li>
              </ul>
            )}
          </div>
        </div>

        <div className="t-table-wrap" style={{ marginTop: 12 }}>
          <table className="t-table">
            <thead>
              <tr><th>#</th><th>T initial (°C)</th><th>T final (°C)</th><th>ΔT (K)</th><th>ΔH (kJ/mol)</th><th>State</th></tr>
            </thead>
            <tbody>
              {savedObservations.length === 0 && pending.observations.length === 0 ? (
                <tr><td colSpan={6} className="t-help" style={{ textAlign: "center", padding: 18 }}>No observations yet.</td></tr>
              ) : (
                <>
                  {savedObservations.map((observation) => {
                    let enthalpy: number | null = null;
                    if (specificationComplete) {
                      try {
                        enthalpy = computeObservation(specification, observation.initial_temperature_c, observation.final_temperature_c).molarEnthalpyKjMol;
                      } catch {
                        enthalpy = null;
                      }
                    }
                    return (
                      <tr key={`saved-${observation.trial_number}`}>
                        <td>{observation.trial_number}</td>
                        <td>{observation.initial_temperature_c.toFixed(3)}</td>
                        <td>{observation.final_temperature_c.toFixed(3)}</td>
                        <td>{observation.delta_t_c.toFixed(3)}</td>
                        <td>{enthalpy === null ? "—" : enthalpy.toFixed(2)}</td>
                        <td><StatusBadge status={observation.status} /></td>
                      </tr>
                    );
                  })}
                  {pending.observations.map((observation) => (
                    <tr key={`pending-${observation.trial_number}`}>
                      <td>{observation.trial_number}</td>
                      <td>{observation.initial_temperature_c.toFixed(3)}</td>
                      <td>{observation.final_temperature_c.toFixed(3)}</td>
                      <td>{(observation.final_temperature_c - observation.initial_temperature_c).toFixed(3)}</td>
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
      <section className="t-card" aria-labelledby="calorimetry-results">
        <span className="subject-pill">Calculate</span>
        <h2 id="calorimetry-results" className="t-card-title" style={{ marginTop: 8 }}>Mean molar enthalpy</h2>
        {localSummary ? (
          <div className="t-chip-row" style={{ marginTop: 6 }}>
            <span className="t-chip">n = {localSummary.count}</span>
            <span className="t-chip">Mean ΔH {localSummary.meanKjMol.toFixed(2)} kJ/mol</span>
            {localSummary.standardDeviationKjMol !== null ? <span className="t-chip">σ {localSummary.standardDeviationKjMol.toFixed(3)} kJ/mol</span> : null}
            {localSummary.standardErrorKjMol !== null ? <span className="t-chip">SE {localSummary.standardErrorKjMol.toFixed(3)} kJ/mol</span> : null}
            {results?.prediction_absolute_error_kj_mol !== null && results?.prediction_absolute_error_kj_mol !== undefined ? (
              <span className="t-chip">vs prediction {results.prediction_absolute_error_kj_mol.toFixed(2)} kJ/mol</span>
            ) : null}
          </div>
        ) : (
          <p className="t-help" style={{ margin: "6px 0 0" }}>Complete the specification and record at least one observation to compute ΔH.</p>
        )}
        <p className="t-help" style={{ margin: "10px 0 0" }}>
          Assumptions: {ASSUMPTIONS[0]} {ASSUMPTIONS[1]}
        </p>
      </section>

      {/* Explain + submit */}
      <section className="t-card" aria-labelledby="calorimetry-explanation">
        <span className="subject-pill">Explain</span>
        <h2 id="calorimetry-explanation" className="t-card-title" style={{ marginTop: 8 }}>Defend your result</h2>
        <textarea
          id="calorimetry-explanation"
          className="t-textarea"
          style={{ minHeight: 120, marginTop: 8 }}
          value={explanation}
          onChange={(event) => setExplanation(event.target.value)}
          placeholder="Our mean ΔH was… The heat lost to the calorimeter was… The limiting reagent was…"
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
          <p className="t-help" style={{ marginTop: 8 }}>Complete a prediction, at least one observation and an explanation to enable submission.</p>
        ) : null}
      </section>
    </div>
  );
}
