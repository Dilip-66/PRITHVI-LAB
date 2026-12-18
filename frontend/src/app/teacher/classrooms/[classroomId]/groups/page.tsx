"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getClassroom,
  listInvestigationSessions,
  ApiError,
  type InvestigationSessionView,
} from "@/lib/api";
import { GroupManager } from "@/components/teacher/GroupManager";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

export default function ClassroomGroupsPage({ params }: { params: Promise<{ classroomId: string }> }) {
  const { classroomId } = use(params);
  const [session, setSession] = useState<InvestigationSessionView | null>(null);
  const [classroomName, setClassroomName] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getClassroom(classroomId), listInvestigationSessions(classroomId)])
      .then(([room, sessions]) => {
        if (cancelled) return;
        setClassroomName(room.name);
        // Groups live inside an investigation session; use the latest one.
        setSession(sessions[0] ?? null);
        setLoading(false);
      })
      .catch((err) => {
        if (cancelled) return;
        setError(err instanceof ApiError ? err.message : "Could not load this classroom.");
        setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [classroomId]);

  if (error) {
    return <div className="t-content"><ErrorState title="Groups unavailable" message={error} /></div>;
  }

  if (loading) {
    return <div className="t-content"><LoadingState label="Loading the groups…" /></div>;
  }

  if (!session) {
    return (
      <div className="t-content">
        <Link href={`/teacher/classrooms/${classroomId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to classroom</Link>
        <EmptyState
          title="This classroom has no investigations yet"
          sub="Groups are created inside an investigation. Create one first — you can set up the groups in the final step or right after."
          action={<Link className="t-btn" href={`/teacher/investigations/new?classroom=${classroomId}`}>Create an investigation</Link>}
        />
      </div>
    );
  }

  return (
    <div className="t-content">
      <Link href={`/teacher/classrooms/${classroomId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to classroom</Link>
      <span className="subject-pill" style={{ marginTop: 14 }}>Groups · {classroomName}</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 42px)", marginTop: 8 }}>
        THE <span className="accent">GROUPS</span>
      </h1>
      <p className="t-help" style={{ marginTop: 8 }}>
        Group membership is managed per investigation so each session keeps its own
        roster. This is the roster for <strong>{session.title}</strong>.
      </p>
      <div style={{ marginTop: 16 }}>
        <GroupManager sessionId={session.session_id} />
      </div>
    </div>
  );
}
