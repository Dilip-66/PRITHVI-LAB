"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  getGroupToken,
  getStudentToken,
  setGroupToken,
  setStudentToken,
  ApiError,
} from "@/lib/api";
import { signOutStudent } from "@/lib/auth";
import {
  studentAssignments,
  studentDashboard,
  studentProgress,
  studentExperiment,
} from "@/lib/student/student-api";
import type {
  StudentAssignment,
  StudentDashboard,
  StudentProgress as ProgressT,
  StudentExperiment,
} from "@/lib/student/student-types";
import {
  EmptyState,
  ErrorState,
  LoadingState,
  StatusBadge,
} from "@/components/common/States";

export default function StudentDashboardPage() {
  const router = useRouter();
  const [dash, setDash] = useState<StudentDashboard | null>(null);
  const [progress, setProgress] = useState<ProgressT | null>(null);
  const [assignment, setAssignment] = useState<StudentAssignment | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    setError(null);
    Promise.all([studentDashboard(), studentProgress(), studentAssignments()])
      .then(([d, p, a]) => {
        setDash(d);
        setProgress(p);
        setAssignment(a[0] ?? null);
      })
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Could not load your lab."),
      );
  }, [router]);

  useEffect(load, [load]);

  const leave = () => {
    setGroupToken("");
    setStudentToken("");
    void signOutStudent();
    router.replace("/student/login");
  };

  if (error) {
    return (
      <div className="t-content">
        <ErrorState title="Your lab is unreachable" message={error} onRetry={load} />
      </div>
    );
  }

  if (!dash) {
    return (
      <div className="t-content">
        <LoadingState label="Opening your laboratory…" />
      </div>
    );
  }

  const isAccount = dash.kind === "account";
  const student = dash.student;
  const classrooms = student.classrooms ?? [];
  const primary = dash.continue_learning ?? dash.assigned_experiments[0] ?? null;
  const investigationHref = isAccount
    ? "/join"
    : primary
      ? primary.progress_percent === 0
        ? "/workspace/new"
        : `/workspace/${assignment?.attempt_id ?? "new"}`
      : "/workspace/new";

  return (
    <div className="t-content" style={{ maxWidth: 1180 }}>
      {/* ── Welcome band ─────────────────────────────────── */}
      <section
        aria-label="Student welcome"
        style={{
          background: "var(--ink)",
          borderRadius: 22,
          border: "1.5px solid var(--ink)",
          padding: "clamp(18px, 3vw, 28px)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-end",
          gap: 18,
          flexWrap: "wrap",
          boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
          marginBottom: 20,
        }}
      >
        <div>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            PRITHVI LAB · STUDENT SPACE
          </span>
          <h1 style={{
            fontFamily: "var(--font-display)", fontWeight: 400,
            fontSize: "clamp(30px, 4.6vw, 52px)", margin: "10px 0 0", lineHeight: 0.95,
            color: "var(--cream)", textTransform: "uppercase",
          }}>
            Welcome, <span style={{ color: "var(--lime)" }}>{student.display_name.toUpperCase()}</span>
          </h1>
        </div>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          {isAccount
            ? classrooms.length === 0 ? (
              <Link href="/student/join-classroom" className="t-btn" style={{ background: "var(--lime)" }}>
                Join a classroom →
              </Link>
            ) : (
              <Link href="/student/join-classroom" className="t-btn t-btn--ghost" style={{ color: "var(--cream)", borderColor: "rgba(247,246,240,0.4)" }}>
                Join another classroom
              </Link>
            )
            : null}
          <button type="button" className="t-btn t-btn--ghost" style={{ color: "var(--cream)", borderColor: "rgba(247,246,240,0.4)" }} onClick={leave}>
            {isAccount ? "Sign out" : "Leave session"}
          </button>
        </div>
      </section>

      {/* ── Metrics ─────────────────────────────────────── */}
      <div className="t-kpi-grid" style={{ marginBottom: 22 }}>
        {[
          { label: "Assigned", value: dash.counts.assigned, href: "/student/assignments" },
          { label: "In progress", value: dash.counts.in_progress, href: "/student/assignments" },
          { label: "Completed", value: dash.counts.completed, href: "/student/progress" },
          { label: "Pending submission", value: dash.counts.pending_submission, href: "/student/assignments" },
        ].map((k) => (
          <Link key={k.label} href={k.href} className="t-kpi">
            <span className="t-kpi-value">{k.value}</span>
            <span className="t-kpi-label">{k.label}</span>
          </Link>
        ))}
      </div>

      <div className="t-grid-2">
        {/* ── Continue learning ───────────────────────────── */}
        <section className="t-card" aria-labelledby="continue-learning">
          <span className="subject-pill">Continue learning</span>
          {primary ? (
            <>
              <h2 id="continue-learning" className="t-card-title" style={{ marginTop: 8 }}>
                {primary.title}
              </h2>
              <p className="t-help" style={{ margin: "2px 0 12px" }}>
                {primary.subject.toUpperCase()} · Class {primary.grade}
                {primary.classroom_name ? ` · ${primary.classroom_name}` : ""}
                {assignment?.session_status ? ` · ${assignment.session_status}` : ""}
              </p>
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 12 }}>
                <div role="progressbar" aria-valuenow={primary.progress_percent} aria-valuemin={0} aria-valuemax={100}
                  aria-label="Progress through assignment"
                  style={{ flex: 1, height: 12, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}>
                  <div style={{ width: `${primary.progress_percent}%`, height: "100%", background: "var(--lime)", borderRight: "1.5px solid var(--ink)" }} />
                </div>
                <span className="t-chip t-chip--lime">{primary.progress_percent}%</span>
              </div>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <Link className="t-btn" href={investigationHref}>
                  {isAccount ? "Enter the investigation →" : primary.progress_percent === 0 ? "Start investigation →" : "Resume investigation →"}
                </Link>
                <Link className="t-btn t-btn--ghost" href="/student/experiments">All experiments</Link>
              </div>
            </>
          ) : (
            <EmptyState
              title={isAccount ? (classrooms.length === 0 ? "No classroom yet" : "Nothing assigned yet") : "Nothing assigned yet"}
              sub={isAccount
                ? classrooms.length === 0
                  ? "Ask your teacher for the classroom code — it links the class to your account. Until then, the library is yours."
                  : "Your teacher hasn't assigned this class an investigation yet. Explore the library while you wait."
                : "Your teacher hasn't assigned this class an investigation. Explore the experiment library while you wait."}
              action={isAccount && classrooms.length === 0
                ? <Link className="t-btn" href="/student/join-classroom">Join a classroom →</Link>
                : <Link className="t-btn" href="/student/experiments">Explore experiments →</Link>}
            />
          )}
        </section>

        {/* ── Classrooms (account) or group roster (group) ─────────────── */}
        {isAccount ? (
          <section className="t-card" aria-labelledby="my-classrooms">
            <span className="subject-pill">Your classrooms</span>
            <h2 id="my-classrooms" className="t-card-title" style={{ marginTop: 8 }}>
              {classrooms.length > 0 ? `${classrooms.length} joined` : "None yet"}
            </h2>
            {classrooms.length === 0 ? (
              <p className="t-help" style={{ margin: "10px 0 14px" }}>
                When your teacher creates the classroom, they share a 6-character code. Join once — the class stays in your workspace.
              </p>
            ) : (
              <ul style={{ listStyle: "none", margin: "12px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {classrooms.map((classroom) => (
                  <li key={classroom.membership_id}
                    style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 12, background: "#fff" }}>
                    <span aria-hidden="true" style={{ width: 38, height: 38, borderRadius: 10, background: "var(--lime)", border: "1.5px solid var(--ink)", display: "grid", placeItems: "center", fontFamily: "var(--font-display)", fontSize: 13 }}>
                      {classroom.grade_level}
                    </span>
                    <span style={{ minWidth: 0 }}>
                      <span style={{ fontWeight: 700, fontSize: 13.5, display: "block" }}>{classroom.name}</span>
                      <span className="t-help" style={{ fontSize: 11 }}>Grade {classroom.grade_level} · {classroom.academic_year} · joined {new Date(classroom.joined_at).toLocaleDateString()}</span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
            <div style={{ marginTop: 12 }}>
              <Link className="t-btn t-btn--ghost t-btn--sm" href="/student/join-classroom">＋ Join a classroom</Link>
            </div>
          </section>
        ) : (
          <section className="t-card" aria-labelledby="group-roster">
            <span className="subject-pill">Your group</span>
            <h2 id="group-roster" className="t-card-title" style={{ marginTop: 8 }}>
              {student.group_name ?? "Ungrouped"}
              <span className="t-help" style={{ marginLeft: 10 }}>{student.members.length} members</span>
            </h2>
            <ul style={{ listStyle: "none", margin: "10px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
              {student.members.map((member) => (
                <li key={member.actor_id}
                  style={{ display: "flex", alignItems: "center", gap: 10, padding: "9px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 12, background: "#fff" }}>
                  <span aria-hidden="true" style={{ width: 34, height: 34, borderRadius: "50%", background: member.is_leader ? "var(--lime)" : "var(--cream)", border: "1.5px solid var(--ink)", display: "grid", placeItems: "center", fontFamily: "var(--font-display)", fontSize: 13 }}>
                    {member.display_name.slice(0, 2).toUpperCase()}
                  </span>
                  <span style={{ fontWeight: 700, fontSize: 13.5 }}>{member.display_name}</span>
                  {member.is_leader && <span className="t-chip t-chip--lime" style={{ marginLeft: "auto" }}>LEADER</span>}
                </li>
              ))}
            </ul>
          </section>
        )}
      </div>

      {/* ── Recent activity ──────────────────────────────── */}
      <section className="t-section" style={{ marginTop: 20 }} aria-labelledby="recent-activity">
        <div className="t-section-head">
          <h2 id="recent-activity" className="t-section-title">Recent activity</h2>
          <Link className="t-btn t-btn--ghost t-btn--sm" href="/student/progress">Full progress →</Link>
        </div>
        {dash.recent_activity.length === 0 ? (
          <EmptyState
            title="No activity yet"
            sub={isAccount
              ? "Once you start a class investigation, your predictions, trials and teacher decisions appear here."
              : "Once you start the investigation, your trials and predictions appear here."}
          />
        ) : (
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr><th>When</th><th>What happened</th></tr>
              </thead>
              <tbody>
                {dash.recent_activity.map((item) => (
                  <tr key={item.at + item.label}>
                    <td style={{ whiteSpace: "nowrap" }}>{new Date(item.at).toLocaleString()}</td>
                    <td>{item.label}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ── Experiment report ──────────────────────────────── */}
      {assignment?.experiment_id && (
        <section className="t-section" style={{ marginTop: 20 }} aria-labelledby="experiment-report">
          <div className="t-section-head">
            <h2 id="experiment-report" className="t-section-title">Experiment Report</h2>
          </div>
          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <button className="t-btn" onClick={() => window.open(`/api/v1/teacher-reports/export/csv/student_experiment?experiment_id=${assignment?.experiment_id}`, '_blank')}>
              Download CSV
            </button>
            <button className="t-btn t-btn--ghost" onClick={() => window.open(`/api/v1/teacher-reports/export/pdf/student_experiment?experiment_id=${assignment?.experiment_id}`, '_blank')}>
              Download PDF
            </button>
          </div>
          <div style={{ marginTop: 12 }}>
            <strong>Experiment:</strong> {assignment?.experiment_title}
            <br /><strong>Status:</strong> {assignment?.status}
            <br /><strong>Progress:</strong> {assignment?.progress_percent}%
          </div>
        </section>
      )}

      {/* ── Progress ─────────────────────────────────────── */}
      {progress ? (
        <p className="t-help" style={{ marginTop: 18 }}>
          {isAccount
            ? `Classrooms joined: ${classrooms.length} · Assigned investigations: ${progress.assigned_total}`
            : `Group progress: ${progress.completed} completed · ${progress.awaiting_review} awaiting review · revision ${progress.revision_number ?? "—"}`}
        </p>
      ) : null}
    </div>
  );
}