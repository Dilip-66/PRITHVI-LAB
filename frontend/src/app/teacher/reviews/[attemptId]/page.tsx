"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  getReviewDetail,
  recordReviewDecision,
  ApiError,
  type ReviewDetailView,
} from "@/lib/api";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const ROLE_LABELS: Record<string, string> = {
  experimenter: "Experimenter",
  recorder: "Recorder",
  observer: "Observer",
  explainer: "Explainer",
};

function ComparisonChart({ detail }: { detail: ReviewDetailView }) {
  const rows: Array<{ label: string; value: number; color: string }> = [];
  if (detail.theory) rows.push({ label: "Theory", value: detail.theory.theoretical_period_s, color: "#161616" });
  if (detail.simulation) rows.push({ label: "Simulation", value: detail.simulation.simulated_period_s, color: "#7c3aed" });
  const measured = detail.results?.average_period_s;
  if (measured) rows.push({ label: "Measured (physical)", value: measured, color: "#f8330b" });
  if (detail.prediction?.predicted_period_s) rows.push({ label: "Group prediction", value: detail.prediction.predicted_period_s, color: "#1d4ed8" });

  if (rows.length < 2) return null;

  const width = 520;
  const rowHeight = 34;
  const max = Math.max(...rows.map((row) => row.value));
  const height = rows.length * rowHeight + 24;

  return (
    <div className="t-card" style={{ marginTop: 12 }}>
      <div className="t-label" style={{ margin: 0 }}>Theory vs simulation vs measurement</div>
      <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Bar chart comparing theoretical, simulated, measured and predicted periods">
        {rows.map((row, index) => {
          const y = index * rowHeight + 10;
          const barWidth = (row.value / max) * (width - 190);
          return (
            <g key={row.label}>
              <text x="0" y={y + 14} fontSize="11" fontWeight={700} fill="#161616">{row.label}</text>
              <rect x="130" y={y} width={barWidth} height="18" rx="4" fill={row.color} />
              <text x={138 + barWidth} y={y + 14} fontSize="11" fill="#161616">{row.value.toFixed(3)} s</text>
            </g>
          );
        })}
      </svg>
      <p className="t-help" style={{ margin: 0 }}>Simulated evidence is never presented as a physical measurement.</p>
    </div>
  );
}

export default function ReviewDetailPage({ params }: { params: Promise<{ attemptId: string }> }) {
  const { attemptId } = use(params);
  const [detail, setDetail] = useState<ReviewDetailView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    getReviewDetail(attemptId)
      .then((data) => {
        setDetail(data);
        // Keep the teacher's in-progress feedback across refreshes.
        setFeedback((previous) => previous);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load this submission."));
  }, [attemptId]);

  useEffect(() => { load(); }, [load]);

  const decide = (decision: "accepted" | "returned_for_correction" | "rejected") => {
    if (!detail) return;
    if (!feedback.trim()) {
      setError("Feedback is required for every decision — the group reads it.");
      return;
    }
    const confirmMessages = {
      accepted: "Accept this work? The attempt becomes REVIEWED (final).",
      returned_for_correction: "Return for correction? The group can keep working and resubmit.",
      rejected: "Reject this work? The submission stays in history; the attempt becomes REVIEWED.",
    } as const;
    if (!window.confirm(confirmMessages[decision])) return;

    setBusy(decision);
    setError(null);
    recordReviewDecision(attemptId, {
      decision,
      feedback: feedback.trim(),
      expected_revision_number: detail.revision_number,
    })
      .then(() => {
        setReceipt(decision === "accepted" ? "Accepted — the group has been notified." : decision === "returned_for_correction" ? "Returned for correction — the group can continue working." : "Rejected — decision preserved in the audit history.");
        setFeedback("");
        load();
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not record the decision."))
      .finally(() => setBusy(null));
  };

  if (error && !detail) {
    return <div className="t-content"><ErrorState title="Submission unavailable" message={error} onRetry={load} /></div>;
  }

  if (!detail) {
    return <div className="t-content"><LoadingState label="Opening the evidence…" /></div>;
  }

  const alreadyReviewed = detail.attempt_status === "reviewed";

  return (
    <div className="t-content">
      <Link href="/teacher/reviews" className="t-help" style={{ textDecoration: "none" }}>← Review queue</Link>

      <div className="t-section-head" style={{ marginTop: 12 }}>
        <div>
          <span className="subject-pill">Review · {detail.group_name}</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 40px)", marginTop: 8 }}>{detail.session_title.toUpperCase()}</h1>
          <p className="t-help" style={{ margin: "6px 0 0" }}>
            {detail.classroom_name ?? ""} · revision {detail.revision_number} · {detail.attempt_status.replaceAll("_", " ")} · submitted {detail.submitted_at ? new Date(detail.submitted_at).toLocaleString() : "—"}
          </p>
        </div>
        <StatusBadge status={detail.attempt_status} />
      </div>

      <div className="t-grid-2" style={{ alignItems: "start" }}>
        {/* Evidence column */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {/* Members */}
          <section className="t-card" aria-labelledby="members-heading">
            <h2 id="members-heading" className="t-card-title" style={{ fontSize: 17 }}>Group &amp; roles</h2>
            <div className="t-chip-row">
              {detail.members.map((member) => (
                <span key={member.actor_id} className="t-chip">
                  {member.display_name}
                  {member.role ? <span className="t-chip t-chip--lime" style={{ fontSize: 10 }}>{ROLE_LABELS[member.role] ?? member.role}</span> : null}
                </span>
              ))}
            </div>
          </section>

          {/* Precision measurement evidence */}
          {detail.measurement ? (
            <section className="t-card" aria-labelledby="measurement-heading">
              <h2 id="measurement-heading" className="t-card-title" style={{ fontSize: 17 }}>Precision measurement evidence</h2>
              {detail.measurement.configuration ? (
                <div className="t-chip-row">
                  <span className="t-chip">{detail.measurement.configuration.instrument === "vernier_caliper" ? "Vernier caliper" : "Micrometer"}</span>
                  <span className="t-chip">Least count {detail.measurement.configuration.least_count_mm.toFixed(3)} mm</span>
                  <span className="t-chip">Zero error {detail.measurement.configuration.zero_error_mm.toFixed(2)} mm</span>
                  <span className="t-chip">Correction {detail.measurement.configuration.zero_correction_mm.toFixed(2)} mm</span>
                </div>
              ) : null}
              {detail.measurement.prediction ? (
                <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                  Predicted <strong>{detail.measurement.prediction.predicted_value_mm.toFixed(2)} mm</strong>
                  {detail.measurement.prediction.explanation ? ` — “${detail.measurement.prediction.explanation}”` : ""}
                </p>
              ) : null}
              {detail.measurement.readings.length === 0 ? (
                <p className="t-help" style={{ margin: "8px 0 0" }}>No readings recorded.</p>
              ) : (
                <div className="t-table-wrap" style={{ marginTop: 8 }}>
                  <table className="t-table">
                    <thead><tr><th>#</th><th>Raw main scale</th><th>Division</th><th>Observed</th><th>Zero error</th><th>Corrected</th><th>Status</th></tr></thead>
                    <tbody>
                      {detail.measurement.readings.map((reading) => (
                        <tr key={reading.trial_number}>
                          <td>{reading.trial_number}</td>
                          <td>{reading.main_scale_reading_mm}</td>
                          <td>{reading.scale_division}</td>
                          <td>{reading.observed_mm.toFixed(3)}</td>
                          <td>{reading.zero_error_mm.toFixed(2)}</td>
                          <td>{reading.corrected_mm.toFixed(3)}</td>
                          <td>{reading.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          ) : null}

          {/* Solution calorimetry evidence */}
          {detail.calorimetry ? (
            <section className="t-card" aria-labelledby="calorimetry-heading">
              <h2 id="calorimetry-heading" className="t-card-title" style={{ fontSize: 17 }}>Solution calorimetry evidence</h2>
              {detail.calorimetry.configuration ? (
                <div className="t-chip-row">
                  <span className="t-chip">Solution {detail.calorimetry.configuration.solution_mass_g} g</span>
                  <span className="t-chip">c = {detail.calorimetry.configuration.specific_heat_capacity_j_g_k} J g⁻¹ K⁻¹</span>
                  <span className="t-chip">C_cal = {detail.calorimetry.configuration.calorimeter_heat_capacity_j_k} J/K</span>
                  <span className="t-chip">n = {detail.calorimetry.configuration.moles_neutralized_mol.toFixed(4)} mol</span>
                  <span className="t-chip">limiting: {detail.calorimetry.configuration.limiting_reagent}</span>
                </div>
              ) : (
                <p className="t-help" style={{ margin: "8px 0 0" }}>No solution/calorimeter specification recorded.</p>
              )}
              {detail.calorimetry.prediction ? (
                <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                  Predicted <strong>{detail.calorimetry.prediction.predicted_molar_enthalpy_kj_mol.toFixed(2)} kJ/mol</strong>
                  {detail.calorimetry.prediction.explanation ? ` — “${detail.calorimetry.prediction.explanation}”` : ""}
                </p>
              ) : null}
              {detail.calorimetry.observations.length === 0 ? (
                <p className="t-help" style={{ margin: "8px 0 0" }}>No temperature observations recorded.</p>
              ) : (
                <div className="t-table-wrap" style={{ marginTop: 8 }}>
                  <table className="t-table">
                    <thead><tr><th>#</th><th>T initial (°C)</th><th>T final (°C)</th><th>ΔT (K)</th><th>Status</th></tr></thead>
                    <tbody>
                      {detail.calorimetry.observations.map((observation) => (
                        <tr key={observation.trial_number}>
                          <td>{observation.trial_number}</td>
                          <td>{observation.initial_temperature_c.toFixed(3)}</td>
                          <td>{observation.final_temperature_c.toFixed(3)}</td>
                          <td>{observation.delta_t_c.toFixed(3)}</td>
                          <td>{observation.status}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {detail.calorimetry.results ? (
                <div className="t-chip-row" style={{ marginTop: 4 }}>
                  <span className="t-chip">Mean ΔH {detail.calorimetry.results.mean_molar_enthalpy_kj_mol.toFixed(2)} kJ/mol</span>
                  {detail.calorimetry.results.standard_deviation_kj_mol != null ? <span className="t-chip">σ {detail.calorimetry.results.standard_deviation_kj_mol.toFixed(3)} kJ/mol</span> : null}
                  {detail.calorimetry.results.prediction_absolute_error_kj_mol != null ? <span className="t-chip">vs prediction {detail.calorimetry.results.prediction_absolute_error_kj_mol.toFixed(2)} kJ/mol</span> : null}
                </div>
              ) : null}
            </section>
          ) : null}

          {/* Bisection method evidence */}
          {detail.bisection ? (
            <section className="t-card" aria-labelledby="bisection-heading">
              <h2 id="bisection-heading" className="t-card-title" style={{ fontSize: 17 }}>Bisection method evidence</h2>
              {detail.bisection.configuration ? (
                <div className="t-chip-row">
                  <span className="t-chip">f(x) = {detail.bisection.configuration.expression}</span>
                  <span className="t-chip">[{detail.bisection.configuration.lower_bound}, {detail.bisection.configuration.upper_bound}]</span>
                  <span className="t-chip">tol = {detail.bisection.configuration.tolerance}</span>
                  <span className="t-chip">max iter = {detail.bisection.configuration.max_iterations}</span>
                </div>
              ) : <p className="t-help" style={{ margin: "8px 0 0" }}>No bisection configuration recorded.</p>}
              {detail.bisection.prediction ? (
                <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                  Predicted root <strong>{detail.bisection.prediction.predicted_root}</strong>
                  {detail.bisection.prediction.explanation ? ` — “${detail.bisection.prediction.explanation}”` : ""}
                </p>
              ) : null}
              {detail.bisection.result ? (
                <>
                  <div className="t-chip-row" style={{ marginTop: 8 }}>
                    <span className="t-chip">Root {detail.bisection.result.root}</span>
                    <span className="t-chip">Residual {detail.bisection.result.residual}</span>
                    <span className="t-chip">Error bound {detail.bisection.result.error_estimate}</span>
                    <span className="t-chip">{detail.bisection.result.convergence_status}</span>
                  </div>
                  <div className="t-table-wrap" style={{ marginTop: 8 }}>
                    <table className="t-table">
                      <thead><tr><th>n</th><th>a</th><th>b</th><th>midpoint</th><th>f(a)</th><th>f(b)</th><th>f(c)</th><th>width</th><th>error</th></tr></thead>
                      <tbody>
                        {detail.bisection.result.iterations.map((row) => (
                          <tr key={row.iteration}>
                            <td>{row.iteration}</td>
                            <td>{row.left_endpoint}</td>
                            <td>{row.right_endpoint}</td>
                            <td>{row.midpoint}</td>
                            <td>{row.f_left}</td>
                            <td>{row.f_right}</td>
                            <td>{row.f_mid}</td>
                            <td>{row.interval_width}</td>
                            <td>{row.error_estimate}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              ) : <p className="t-help" style={{ margin: "8px 0 0" }}>No bisection run recorded.</p>}
            </section>
          ) : null}

          {/* Prediction */}
          <section className="t-card" aria-labelledby="prediction-heading">
            <h2 id="prediction-heading" className="t-card-title" style={{ fontSize: 17 }}>Prediction (committed)</h2>
            {detail.prediction ? (
              <>
                <div style={{ display: "flex", gap: 18, flexWrap: "wrap" }}>
                  <div><div className="t-label" style={{ margin: 0 }}>Predicted period</div><div style={{ fontFamily: "var(--font-display)", fontSize: 30 }}>{detail.prediction.predicted_period_s?.toFixed(3) ?? "—"} s</div></div>
                  <div><div className="t-label" style={{ margin: 0 }}>Confidence</div><div style={{ fontFamily: "var(--font-display)", fontSize: 30 }}>{detail.prediction.confidence !== null ? `${Math.round((detail.prediction.confidence ?? 0) * 100)}%` : "—"}</div></div>
                </div>
                {detail.prediction.explanation ? <p style={{ margin: 0, fontSize: 14 }}>“{detail.prediction.explanation}”</p> : null}
              </>
            ) : <p className="t-help" style={{ margin: 0 }}>No committed prediction.</p>}
          </section>

          {/* Theory and simulation */}
          <div className="t-grid-2" style={{ gap: 14 }}>
            <section className="t-card" aria-labelledby="theory-heading">
              <h2 id="theory-heading" className="t-card-title" style={{ fontSize: 17 }}>Theory</h2>
              {detail.theory ? (
                <>
                  <div style={{ fontFamily: "var(--font-display)", fontSize: 30 }}>{detail.theory.theoretical_period_s.toFixed(3)} s</div>
                  <p className="t-card-sub" style={{ margin: 0 }}>{detail.theory.model_name} · v{detail.theory.model_version}</p>
                  <details>
                    <summary className="t-help" style={{ cursor: "pointer" }}>Assumptions</summary>
                    <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: 12.5 }}>
                      {detail.theory.assumptions.map((assumption) => <li key={assumption}>{assumption}</li>)}
                    </ul>
                  </details>
                </>
              ) : <p className="t-help" style={{ margin: 0 }}>Not recorded.</p>}
            </section>

            <section className="t-card" aria-labelledby="simulation-heading">
              <h2 id="simulation-heading" className="t-card-title" style={{ fontSize: 17 }}>Virtual experiment</h2>
              {detail.simulation ? (
                <>
                  <div style={{ fontFamily: "var(--font-display)", fontSize: 30 }}>{detail.simulation.simulated_period_s.toFixed(3)} s</div>
                  <p className="t-card-sub" style={{ margin: 0 }}>{detail.simulation.simulation_version}</p>
                </>
              ) : <p className="t-help" style={{ margin: 0 }}>No virtual run recorded — the group went straight to the bench.</p>}
            </section>
          </div>

          {/* Trials */}
          <section className="t-card" aria-labelledby="trials-heading">
            <h2 id="trials-heading" className="t-card-title" style={{ fontSize: 17 }}>Physical trials (appended, never overwritten)</h2>
            {detail.trials.length === 0 ? (
              <p className="t-help" style={{ margin: 0 }}>No physical trials recorded.</p>
            ) : (
              <div className="t-table-wrap">
                <table className="t-table">
                  <thead><tr><th>#</th><th>Length (m)</th><th>Time (s) / 20 osc</th><th>Period (s)</th><th>Status</th></tr></thead>
                  <tbody>
                    {detail.trials.map((trial) => (
                      <tr key={trial.trial_number}>
                        <td>{trial.trial_number}</td>
                        <td>{trial.entered_length}</td>
                        <td>{trial.entered_time}</td>
                        <td>{trial.calculated_period_s?.toFixed(4) ?? "—"}</td>
                        <td>{trial.status}{trial.has_issue ? " · issue noted" : ""}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {detail.results ? (
              <div className="t-chip-row" style={{ marginTop: 4 }}>
                {detail.results.average_period_s != null ? (
                  <span className="t-chip">Avg period {detail.results.average_period_s.toFixed(3)} s</span>
                ) : null}
                {detail.results.standard_deviation_s != null ? <span className="t-chip">σ {detail.results.standard_deviation_s.toFixed(4)} s</span> : null}
                {detail.results.mean_corrected_mm != null ? (
                  <span className="t-chip">Mean corrected {detail.results.mean_corrected_mm.toFixed(3)} mm</span>
                ) : null}
                {detail.results.combined_uncertainty_mm != null ? (
                  <span className="t-chip">u {detail.results.combined_uncertainty_mm.toFixed(4)} mm</span>
                ) : null}
                {detail.results.comparison?.comparisons.experiment.percentage_error_percent != null ? (
                  <span className="t-chip">{detail.results.comparison.comparisons.experiment.percentage_error_percent.toFixed(2)}% from theory</span>
                ) : null}
              </div>
            ) : null}
          </section>

          <ComparisonChart detail={detail} />

          {/* Explanation */}
          <section className="t-card" aria-labelledby="explanation-heading">
            <h2 id="explanation-heading" className="t-card-title" style={{ fontSize: 17 }}>Group explanation</h2>
            <p style={{ margin: 0, fontSize: 14.5, lineHeight: 1.6 }}>{detail.explanation ?? "—"}</p>
          </section>

          {/* Revision + review history */}
          <div className="t-grid-2" style={{ gap: 14 }}>
            <section className="t-card" aria-labelledby="revisions-heading">
              <h2 id="revisions-heading" className="t-card-title" style={{ fontSize: 17 }}>Revision history</h2>
              <ul style={{ margin: 0, paddingLeft: 0, listStyle: "none", fontSize: 12.5, display: "flex", flexDirection: "column", gap: 6 }}>
                {detail.revisions.map((revision) => (
                  <li key={revision.revision_id} style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                    <span><strong>r{revision.revision_number}</strong> · {revision.reason.replaceAll("_", " ")}</span>
                    <span className="t-help">{new Date(revision.created_at).toLocaleString()}</span>
                  </li>
                ))}
              </ul>
            </section>

            <section className="t-card" aria-labelledby="reviews-heading">
              <h2 id="reviews-heading" className="t-card-title" style={{ fontSize: 17 }}>Review history</h2>
              {detail.reviews.length === 0 ? (
                <p className="t-help" style={{ margin: 0 }}>No decisions yet.</p>
              ) : (
                <ul style={{ margin: 0, paddingLeft: 0, listStyle: "none", fontSize: 12.5, display: "flex", flexDirection: "column", gap: 8 }}>
                  {detail.reviews.map((review) => (
                    <li key={review.review_id}>
                      <StatusBadge status={review.decision} /> <span className="t-help">r{review.reviewed_revision_number ?? "—"} · {new Date(review.created_at).toLocaleString()}</span>
                      <div style={{ marginTop: 2 }}>{review.feedback}</div>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </div>

        {/* Decision panel */}
        <aside className="t-card t-card--active" aria-labelledby="decision-heading" style={{ position: "sticky", top: 84 }}>
          <h2 id="decision-heading" className="t-card-title">Your decision</h2>
          <p className="t-help" style={{ margin: 0 }}>
            Decisions are auditable and pinned to revision {detail.revision_number}. AI never makes this call — it’s yours.
          </p>

          {receipt ? (
            <div className="lab-banner lab-banner--ok" role="status" style={{ margin: 0 }}>{receipt}</div>
          ) : null}
          {error ? (
            <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
              <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
            </div>
          ) : null}

          <label className="t-label" htmlFor="feedback">Feedback for the group *</label>
          <textarea
            id="feedback"
            className="t-textarea"
            placeholder="What was strong? What must change before this counts?"
            value={feedback}
            onChange={(event) => setFeedback(event.target.value)}
            disabled={busy !== null || alreadyReviewed}
          />

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <button type="button" className="t-btn" disabled={busy !== null || alreadyReviewed} onClick={() => decide("accepted")}>
              {busy === "accepted" ? "Accepting…" : "✓ Accept — evidence is solid"}
            </button>
            <button type="button" className="t-btn" disabled={busy !== null || alreadyReviewed} onClick={() => decide("returned_for_correction")} style={{ background: "#fde68a", borderColor: "#b45309", color: "#7c2d12", boxShadow: "0 3px 0 #b45309" }}>
              {busy === "returned_for_correction" ? "Returning…" : "↩ Return for correction"}
            </button>
            <button type="button" className="t-btn t-btn--danger" disabled={busy !== null || alreadyReviewed} onClick={() => decide("rejected")}>
              {busy === "rejected" ? "Rejecting…" : "✕ Reject — does not meet standard"}
            </button>
          </div>

          {alreadyReviewed ? (
            <p className="t-help" style={{ margin: 0 }}>
              This attempt is already <StatusBadge status="reviewed" /> and locked. Further work arrives as a new submission after any return-for-correction cycle.
            </p>
          ) : null}

          <Link className="t-btn t-btn--ghost t-btn--sm" href="/teacher/reviews">← Back to queue</Link>
        </aside>
      </div>
    </div>
  );
}
