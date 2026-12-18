"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getClassroom,
  listInvestigationSessions,
  listClassroomMembers,
  removeClassroomMember,
  rotateClassroomJoinCode,
  ApiError,
  type ClassroomView,
  type ClassroomMemberView,
  type InvestigationSessionView,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function ClassroomDetailPage({ params }: { params: Promise<{ classroomId: string }> }) {
  const { classroomId } = use(params);
  const [classroom, setClassroom] = useState<ClassroomView | null>(null);
  const [sessions, setSessions] = useState<InvestigationSessionView[] | null>(null);
  const [members, setMembers] = useState<ClassroomMemberView[] | null>(null);
  const [joinCode, setJoinCode] = useState<string | null>(null);
  const [joinBusy, setJoinBusy] = useState(false);
  const [joinError, setJoinError] = useState<string | null>(null);
  const [memberError, setMemberError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    Promise.all([getClassroom(classroomId), listInvestigationSessions(classroomId), listClassroomMembers(classroomId)])
      .then(([room, investigations, roster]) => {
        setClassroom(room);
        setSessions(investigations);
        setMembers(roster);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load this classroom."));
  };

  const rotate = async () => {
    setJoinBusy(true);
    setJoinError(null);
    try {
      const result = await rotateClassroomJoinCode(classroomId);
      setJoinCode(result.join_code);
    } catch (err) {
      setJoinError(err instanceof ApiError ? err.message : "Could not generate a code.");
    } finally {
      setJoinBusy(false);
    }
  };

  const removeMember = async (membershipId: string, name: string) => {
    if (!window.confirm(`Remove ${name} from this classroom? They lose linked access until rejoined.`)) return;
    setMemberError(null);
    try {
      await removeClassroomMember(classroomId, membershipId);
      setMembers((current) => (current ?? []).filter((member) => member.membership_id !== membershipId));
    } catch (err) {
      setMemberError(err instanceof ApiError ? err.message : "Could not remove the member.");
    }
  };

  useEffect(load, [classroomId]);

  if (error) {
    return <div className="t-content"><ErrorState title="Classroom unavailable" message={error} onRetry={load} /></div>;
  }

  if (!classroom || !sessions) {
    return <div className="t-content"><LoadingState label="Opening classroom…" /></div>;
  }

  return (
    <div className="t-content">
      <Link href="/teacher/classrooms" className="t-help" style={{ textDecoration: "none" }}>← All classrooms</Link>

      <div className="t-section-head" style={{ marginTop: 14 }}>
        <div>
          <span className="subject-pill">Grade {classroom.grade_level} · {classroom.academic_year}</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
            {classroom.name.toUpperCase()}
          </h1>
        </div>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <Link className="t-btn t-btn--ghost" href={`/teacher/classrooms/${classroomId}/groups`}>Manage groups</Link>
          <Link className="t-btn" href={`/teacher/investigations/new?classroom=${classroomId}`}>+ New investigation</Link>
        </div>
      </div>

      <div className="t-kpi-grid">
        <div className="t-kpi"><span className="t-kpi-value">{classroom.session_count}</span><span className="t-kpi-label">Investigations</span></div>
        <div className="t-kpi"><span className="t-kpi-value">{classroom.group_count}</span><span className="t-kpi-label">Groups created</span></div>
        <div className="t-kpi"><span className="t-kpi-value">{classroom.active_group_count}</span><span className="t-kpi-label">Active groups</span></div>
        <div className="t-kpi"><span className="t-kpi-value">{members?.length ?? 0}</span><span className="t-kpi-label">Students joined</span></div>
      </div>

      {/* ── Classroom join code ─────────────────────────── */}
      <section className="t-section" aria-label="Classroom join code">
        <div className="t-section-head">
          <h2 className="t-section-title">Join code</h2>
          <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={rotate} disabled={joinBusy}>
            {joinBusy ? "Generating…" : joinCode ? "Rotate code" : "Generate join code"}
          </button>
        </div>
        <div className="t-card" style={{ display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap" }}>
          <div style={{ flex: "1 1 240px" }}>
            <p className="t-help" style={{ margin: "0 0 6px" }}>
              Students join with their PRITHVI LAB account + this code. The code grants membership only — it is never a password and never reveals anything about the class.
            </p>
            {joinCode ? (
              <div style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 8 }}>
                <code style={{ fontFamily: "var(--font-display)", fontSize: 34, letterSpacing: "0.24em", background: "var(--ink)", color: "var(--lime)", borderRadius: 12, padding: "8px 16px" }}>{joinCode}</code>
                <button type="button" className="t-btn t-btn--sm" onClick={() => { void navigator.clipboard?.writeText(joinCode); }}>
                  Copy
                </button>
              </div>
            ) : (
              <p className="t-help" style={{ margin: "8px 0 0" }}>No code shown yet — generate one to share. Rotating it kills every older code.</p>
            )}
            {joinError ? <p role="alert" style={{ color: "#b00020", margin: "8px 0 0", fontSize: 13 }}>{joinError}</p> : null}
          </div>
        </div>
      </section>

      {/* ── Members ─────────────────────────────────────── */}
      <section className="t-section" aria-label="Classroom members">
        <div className="t-section-head">
          <h2 className="t-section-title">Members</h2>
          <span className="t-help">{members?.length ?? 0} student{(members?.length ?? 0) === 1 ? "" : "s"} joined with the code</span>
        </div>
        {memberError ? <p role="alert" className="t-help" style={{ color: "#b00020" }}>{memberError}</p> : null}
        {members === null ? (
          <LoadingState label="Loading members…" />
        ) : members.length === 0 ? (
          <EmptyState
            title="No students yet"
            sub="Share the join code — students create their accounts at /student/signup, then enter the code to join."
          />
        ) : (
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr><th>Student</th><th>Joined</th><th></th></tr>
              </thead>
              <tbody>
                {members.map((member) => (
                  <tr key={member.membership_id}>
                    <td>
                      <strong>{member.display_name}</strong>
                      <div className="t-help">PRITHVI LAB student account</div>
                    </td>
                    <td style={{ whiteSpace: "nowrap" }}>{new Date(member.joined_at).toLocaleString()}</td>
                    <td>
                      <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => removeMember(member.membership_id, member.display_name)}>
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="t-section">
        <div className="t-section-head">
          <h2 className="t-section-title">Investigations</h2>
        </div>
        {sessions.length === 0 ? (
          <EmptyState
            title="No investigations in this classroom yet"
            sub="Pick the Simple Pendulum experiment, create your groups and start — the whole class can be running in minutes."
            action={<Link className="t-btn" href={`/teacher/investigations/new?classroom=${classroomId}`}>Create an investigation</Link>}
          />
        ) : (
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr>
                  <th>Investigation</th>
                  <th>Mode</th>
                  <th>Status</th>
                  <th>Groups</th>
                  <th>Submitted</th>
                  <th>Reviewed</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((session) => (
                  <tr key={session.session_id}>
                    <td>
                      <Link href={`/teacher/investigations/${session.session_id}`} style={{ color: "inherit", fontWeight: 700, textDecoration: "none" }}>
                        {session.title}
                      </Link>
                      <div className="t-help">Experiment version {session.experiment_version}</div>
                    </td>
                    <td><StatusBadge status={session.access_mode} /></td>
                    <td><StatusBadge status={session.status} /></td>
                    <td>{session.group_count}</td>
                    <td>{session.submitted_count}</td>
                    <td>{session.reviewed_count}</td>
                    <td>
                      <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${session.session_id}`}>Open →</Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
