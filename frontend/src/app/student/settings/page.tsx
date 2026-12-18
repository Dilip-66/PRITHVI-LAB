"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, setGroupToken, setStudentToken, ApiError } from "@/lib/api";
import { signOutStudent } from "@/lib/auth";
import { studentMe } from "@/lib/student/student-api";
import type { StudentContext } from "@/lib/student/student-types";
import { LoadingState, ErrorState } from "@/components/common/States";

export default function StudentSettingsPage() {
  const router = useRouter();
  const [ctx, setCtx] = useState<StudentContext | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    studentMe()
      .then(setCtx)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load your settings."));
  }, [router]);

  const leave = () => {
    setGroupToken("");
    setStudentToken("");
    void signOutStudent();
    router.replace("/student/login");
  };

  if (error) {
    return <div className="t-content"><ErrorState title="Settings unavailable" message={error} onRetry={() => window.location.reload()} /></div>;
  }
  if (!ctx) {
    return <div className="t-content"><LoadingState label="Loading your details…" /></div>;
  }

  const isAccount = ctx.kind === "account";

  return (
    <div className="t-content" style={{ maxWidth: 720 }}>
      <span className="subject-pill">Settings</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 40px)", marginTop: 8 }}>
        {isAccount ? <>YOUR <span className="accent">ACCOUNT</span></> : <>YOUR <span className="accent">GROUP</span></>}
      </h1>

      <div className="t-card" style={{ marginTop: 18 }}>
        <div className="t-label">Signed in as</div>
        <p style={{ margin: "6px 0 0", fontSize: 18, fontWeight: 800 }}>{isAccount ? ctx.display_name : (ctx.group_name ?? ctx.display_name)}</p>
        <p className="t-help" style={{ margin: "2px 0 0" }}>
          {isAccount
            ? `${ctx.joined_classrooms} classroom${ctx.joined_classrooms === 1 ? "" : "s"} joined`
            : `${ctx.classroom_name ?? "Classroom"} · ${ctx.access_mode === "student_devices" ? "Your device" : "Shared classroom device"}`}
        </p>

        {isAccount ? (
          <div style={{ marginTop: 14 }}>
            <div className="t-label">Your classrooms</div>
            {ctx.classrooms.length === 0 ? (
              <div style={{ marginTop: 8 }}>
                <p className="t-help" style={{ margin: "0 0 10px" }}>No classroom yet — ask your teacher for the 6-character code.</p>
                <Link className="t-btn t-btn--sm" href="/student/join-classroom">Join a classroom →</Link>
              </div>
            ) : (
              <ul style={{ listStyle: "none", margin: "8px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {ctx.classrooms.map((classroom) => (
                  <li key={classroom.membership_id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, padding: "10px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 12, background: "#fff" }}>
                    <span>
                      <strong>{classroom.name}</strong>
                      <span className="t-help" style={{ display: "block" }}>Grade {classroom.grade_level} · {classroom.academic_year}</span>
                    </span>
                    <span className="t-chip t-chip--lime">MEMBER</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : (
          <div className="t-grid-2" style={{ marginTop: 14, gap: 10 }}>
            <div className="t-card" style={{ padding: 12 }}>
              <div className="t-label" style={{ margin: 0 }}>Session</div>
              <p style={{ margin: "4px 0 0", fontWeight: 700 }}>{ctx.session_title ?? "—"}</p>
              <p className="t-help" style={{ margin: "2px 0 0" }}>{ctx.session_status ?? "active"}</p>
            </div>
            <div className="t-card" style={{ padding: 12 }}>
              <div className="t-label" style={{ margin: 0 }}>Attempt</div>
              <p style={{ margin: "4px 0 0", fontWeight: 700 }}>{ctx.attempt_id ? ctx.attempt_id.slice(0, 8) + "…" : "Not started"}</p>
              <p className="t-help" style={{ margin: "2px 0 0" }}>{ctx.attempt_id ? "linked to this group" : "start it from Experiments"}</p>
            </div>
          </div>
        )}
      </div>

      <div className="t-card" style={{ marginTop: 14 }}>
        <div className="t-label">{isAccount ? "Sign out" : "Shared-device handover"}</div>
        <p className="t-help" style={{ margin: "6px 0 10px" }}>
          {isAccount
            ? "Signing out clears your session from this browser. Your classrooms and your work stay safely linked to your account."
            : "Leaving clears your pass from this browser. Your group's work stays safely on the shared device and syncs when the teacher re-opens it."}
        </p>
        <button type="button" className="t-btn t-btn--danger" onClick={leave}>
          {isAccount ? "Sign out" : "Leave session & clear this device"}
        </button>
      </div>

      <p className="t-help" style={{ marginTop: 14 }}>
        PRITHVI LAB stores only what your learning needs — your classroom memberships and your group's investigation evidence.
      </p>
    </div>
  );
}
