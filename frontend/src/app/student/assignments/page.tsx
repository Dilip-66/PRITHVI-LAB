"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, ApiError } from "@/lib/api";
import { studentAssignment, studentAssignments } from "@/lib/student/student-api";
import type { StudentAssignment } from "@/lib/student/student-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function StudentAssignmentsPage() {
  const router = useRouter();
  const [assignments, setAssignments] = useState<StudentAssignment[] | null>(null);
  const [active, setActive] = useState<StudentAssignment | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    setError(null);
    studentAssignments()
      .then((list) => {
        setAssignments(list);
        if (list[0]) {
          studentAssignment(list[0].id).then(setActive).catch(() => setActive(list[0]));
        } else {
          setActive(null);
        }
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load assignments."));
  };

  useEffect(load, [router]);

  if (error) {
    return <div className="t-content"><ErrorState title="Assignments unavailable" message={error} onRetry={load} /></div>;
  }
  if (!assignments) {
    return <div className="t-content"><LoadingState label="Checking what's assigned…" /></div>;
  }

  const workspaceHref = active
    ? active.attempt_id
      ? `/workspace/${active.attempt_id}`
      : "/join"
    : "/join";

  return (
    <div className="t-content" style={{ maxWidth: 980 }}>
      <div className="t-section-head" style={{ marginBottom: 16 }}>
        <div>
          <span className="subject-pill">Assignments</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            WHAT'S <span className="accent">DUE</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>
            Everything your teacher has assigned to your group. Submit through the investigation — your evidence is what gets reviewed.
          </p>
        </div>
      </div>

      {assignments.length === 0 ? (
        <EmptyState
          title="No assignments yet"
          sub="When your teacher assigns an investigation to your class, it lands here."
          action={<Link className="t-btn" href="/student/experiments">Browse experiments →</Link>}
        />
      ) : (
        <>
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr><th>Investigation</th><th>Subject</th><th>Status</th><th>Progress</th><th></th></tr>
              </thead>
              <tbody>
                {assignments.map((a) => (
                  <tr key={a.id}>
                    <td><strong>{a.title}</strong><div className="t-help">{a.experiment_title}</div></td>
                    <td>{a.subject}{a.classroom_name ? <div className="t-help">{a.classroom_name}</div> : null}</td>
                    <td><StatusBadge status={a.status} /></td>
                    <td>{a.progress_percent}%</td>
                    <td><Link className="t-btn t-btn--ghost t-btn--sm" href={a.attempt_id ? `/workspace/${a.attempt_id}` : "/join"}>Enter →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {active && (
            <section className="t-card" style={{ marginTop: 16 }} aria-label="Active assignment detail">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
                <div>
                  <div className="t-label">Active assignment</div>
                  <h2 className="t-card-title" style={{ fontSize: 20, marginTop: 4 }}>{active.title}</h2>
                  <p className="t-help" style={{ margin: "2px 0 0" }}>{active.experiment_title} · {active.access_mode === "account" ? "Your account" : active.access_mode === "student_devices" ? "Your device" : "Shared classroom device"} · started {active.started_at ? new Date(active.started_at).toLocaleString() : "—"}</p>
                </div>
                <StatusBadge status={active.status} />
              </div>

              <div style={{ display: "flex", alignItems: "center", gap: 12, margin: "14px 0" }}>
                <div role="progressbar" aria-valuenow={active.progress_percent} aria-valuemin={0} aria-valuemax={100}
                  aria-label="Assignment progress"
                  style={{ flex: 1, height: 10, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}>
                  <div style={{ width: `${active.progress_percent}%`, height: "100%", background: "var(--lime)", borderRight: "1.5px solid var(--ink)" }} />
                </div>
                <span className="t-help">{active.progress_percent}%</span>
              </div>

              {active.review_decision && (
                <div className="lab-banner lab-banner--info" role="status" style={{ marginBottom: 10 }}>
                  <strong>Teacher decision: {active.review_decision.replaceAll("_", " ")}.</strong>
                  {active.review_feedback ? <span> {active.review_feedback}</span> : null}
                  {active.review_reviewed_revision ? <span> (revision {active.review_reviewed_revision})</span> : null}
                </div>
              )}

              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <Link className="t-btn" href={workspaceHref}>{active.attempt_id ? "Resume investigation →" : "Enter the investigation →"}</Link>
                <Link className="t-btn t-btn--ghost" href="/student/experiments">Change experiment</Link>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
