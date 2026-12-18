"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getSessionResults,
  ApiError,
  type SessionResultsView,
} from "@/lib/api";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function SessionResultsPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);
  const [results, setResults] = useState<SessionResultsView | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    getSessionResults(sessionId)
      .then(setResults)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load results."));
  };

  useEffect(load, [sessionId]);

  if (error) {
    return <div className="t-content"><ErrorState title="Results unavailable" message={error} onRetry={load} /></div>;
  }

  if (!results) {
    return <div className="t-content"><LoadingState label="Crunching the class data…" /></div>;
  }

  const exportCsv = () => {
    const header = ["Group", "Attempt status", "Predicted period (s)", "Theoretical period (s)", "Average measured period (s)", "Valid trials", "% error vs theory", "Prediction % error", "Explanation saved", "Teacher review", "Reviewed revision"];
    const rows = results.groups.map((row) => [
      row.group_name,
      row.attempt_status,
      row.predicted_period_s ?? "",
      row.theoretical_period_s ?? "",
      row.average_period_s ?? "",
      row.trial_count,
      row.percentage_error_percent ?? "",
      row.prediction_percentage_error_percent ?? "",
      row.explanation_saved ? "yes" : "no",
      row.review_decision ?? "",
      row.reviewed_revision_number ?? "",
    ]);
    const csv = [header, ...rows]
      .map((line) => line.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(","))
      .join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${results.title.replaceAll(/[^a-z0-9]+/gi, "-").toLowerCase()}-results.csv`;
    anchor.click();
    URL.revokeObjectURL(url);
  };

  const summary = [
    { label: "Total groups", value: results.total_groups },
    { label: "Started", value: results.started_groups },
    { label: "Submitted", value: results.submitted_groups },
    { label: "Accepted", value: results.accepted_groups },
    { label: "Returned", value: results.returned_groups },
    { label: "Pending review", value: results.pending_reviews },
  ];

  return (
    <div className="t-content">
      <Link href={`/teacher/investigations/${sessionId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to the investigation</Link>
      <div className="t-section-head" style={{ marginTop: 12 }}>
        <div>
          <span className="subject-pill">Class results</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 40px)", marginTop: 8 }}>{results.title.toUpperCase()}</h1>
          <p className="t-help" style={{ margin: "6px 0 0" }}>{results.classroom_name ?? ""} · experiment v{results.experiment_version} · {results.access_mode === "shared_device" ? "Shared device" : "Student devices"}</p>
        </div>
        <button type="button" className="t-btn t-btn--ghost" onClick={exportCsv}>Download CSV</button>
      </div>

      <div className="t-kpi-grid">
        {summary.map((item) => (
          <div key={item.label} className="t-kpi">
            <span className="t-kpi-value">{item.value}</span>
            <span className="t-kpi-label">{item.label}</span>
          </div>
        ))}
      </div>

      {results.rejected_groups > 0 ? (
        <div className="lab-banner lab-banner--info" style={{ marginBottom: 14 }}>
          {results.rejected_groups} group{results.rejected_groups === 1 ? "" : "s"} rejected — evidence preserved in the review history.
        </div>
      ) : null}

      <div className="t-table-wrap">
        <table className="t-table">
          <thead>
            <tr>
              <th>Group</th>
              <th>Prediction (s)</th>
              <th>Theory (s)</th>
              <th>Measured avg (s)</th>
              <th>Trials</th>
              <th>% error</th>
              <th>Explanation</th>
              <th>Teacher review</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {results.groups.map((row) => (
              <tr key={row.group_id}>
                <td><strong>{row.group_name}</strong><div className="t-help">{row.attempt_status.replaceAll("_", " ")}</div></td>
                <td>{row.predicted_period_s?.toFixed(3) ?? "—"}</td>
                <td>{row.theoretical_period_s?.toFixed(3) ?? "—"}</td>
                <td>{row.average_period_s?.toFixed(3) ?? "—"}</td>
                <td>{row.trial_count}</td>
                <td>{row.percentage_error_percent !== null ? `${row.percentage_error_percent.toFixed(2)}%` : "—"}</td>
                <td>{row.explanation_saved ? "✓" : "—"}</td>
                <td>{row.review_decision ? <StatusBadge status={row.review_decision} /> : <StatusBadge status="submitted" />}</td>
                <td>
                  {row.attempt_id ? (
                    <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/reviews/${row.attempt_id}`}>Evidence →</Link>
                  ) : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="t-help" style={{ marginTop: 14 }}>
        Prediction and theory are per the committed experiment version ({results.experiment_version}).
        Simulated and physical evidence are never blended; % error is measured against theory.
      </p>
    </div>
  );
}
