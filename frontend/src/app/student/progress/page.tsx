"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, ApiError } from "@/lib/api";
import { studentProgress } from "@/lib/student/student-api";
import type { StudentProgress } from "@/lib/student/student-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function StudentProgressPage() {
  const router = useRouter();
  const [progress, setProgress] = useState<StudentProgress | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    setError(null);
    studentProgress()
      .then(setProgress)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load progress."));
  };

  useEffect(load, [router]);

  if (error) {
    return <div className="t-content"><ErrorState title="Progress unavailable" message={error} onRetry={load} /></div>;
  }
  if (!progress) {
    return <div className="t-content"><LoadingState label="Reading your record…" /></div>;
  }

  const metrics = [
    { label: "Assigned", value: progress.assigned_total },
    { label: "Completed", value: progress.completed },
    { label: "In progress", value: progress.in_progress },
    { label: "Awaiting review", value: progress.awaiting_review },
    { label: "Returned", value: progress.returned },
  ];

  return (
    <div className="t-content" style={{ maxWidth: 980 }}>
      <div className="t-section-head" style={{ marginBottom: 16 }}>
        <div>
          <span className="subject-pill">Progress</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            YOUR <span className="accent">RECORD</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>
            Every assignment, every attempt revision, every teacher decision — visible, permanent.
          </p>
        </div>
      </div>

      <div className="t-kpi-grid">
        {metrics.map((m) => (
          <div key={m.label} className="t-kpi">
            <span className="t-kpi-value">{m.value}</span>
            <span className="t-kpi-label">{m.label}</span>
          </div>
        ))}
      </div>

      <section className="t-section" aria-labelledby="history-heading">
        <h2 id="history-heading" className="t-section-title">Attempt history</h2>
        {progress.history.length === 0 ? (
          <EmptyState
            title="No attempts yet"
            sub="Record your first prediction in the workspace and this page starts writing itself."
            action={<Link className="t-btn" href="/join">Start the investigation →</Link>}
          />
        ) : (
          <div className="t-table-wrap" style={{ marginTop: 12 }}>
            <table className="t-table">
              <thead>
                <tr><th>Session</th><th>Experiment</th><th>Revision</th><th>Status</th><th>Review</th></tr>
              </thead>
              <tbody>
                {progress.history.map((h) => (
                  <tr key={h.attempt_id}>
                    <td>{h.session_title}</td>
                    <td>{h.experiment_title}</td>
                    <td>r{h.revision_number}</td>
                    <td>{h.status.replaceAll("_", " ")}</td>
                    <td>{h.review_decision ? <StatusBadge status={h.review_decision} /> : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {progress.history[0]?.review_feedback && (
        <div className="lab-banner lab-banner--info" role="status" style={{ marginTop: 14 }}>
          <strong>Latest teacher feedback:</strong> {progress.history[0].review_feedback}
        </div>
      )}
    </div>
  );
}
