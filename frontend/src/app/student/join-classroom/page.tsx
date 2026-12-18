"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getStudentToken, getGroupToken } from "@/lib/api";
import { joinStudentClassroom, ApiError } from "@/lib/student/student-api";

export default function JoinClassroomPage() {
  const router = useRouter();
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [joined, setJoined] = useState<{ name: string; grade_level: string } | null>(null);

  const hasAccount = typeof window !== "undefined" && Boolean(getStudentToken() || getGroupToken());

  const handleJoin = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    const cleaned = code.toUpperCase().replace(/[^0-9A-Z]/g, "").slice(0, 6);
    if (cleaned.length !== 6) {
      setError("The classroom code is 6 characters — check with your teacher.");
      return;
    }
    setBusy(true);
    try {
      const result = await joinStudentClassroom(cleaned);
      setJoined({ name: result.name, grade_level: result.grade_level });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not join — check the code and try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ width: "min(480px, 100%)", margin: "0 auto", padding: "8vh 16px 64px" }}>
      <span className="subject-pill">Classrooms</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(30px, 6vw, 46px)", marginTop: 10, textAlign: "center" }}>
        JOIN YOUR <span className="accent">CLASSROOM</span>
      </h1>
      <p className="t-help" style={{ textAlign: "center", margin: "8px 0 18px" }}>
        Your teacher shares a 6-character code. Enter it once — the classroom lives in your workspace forever.
      </p>

      {joined ? (
        <div className="t-card" style={{ textAlign: "center" }} role="status">
          <div className="lab-banner lab-banner--ok" style={{ margin: 0 }}>
            <strong>You’re in {joined.name}.</strong>
            <div style={{ fontSize: 12.5, marginTop: 2 }}>Grade {joined.grade_level} · classroom-linked investigations now appear in your workspace</div>
          </div>
          <button type="button" className="t-btn" style={{ justifyContent: "center", fontSize: 15, padding: "13px 18px" }} onClick={() => router.replace("/student/dashboard")}>
            Open my workspace →
          </button>
        </div>
      ) : !hasAccount ? (
        <div className="t-card" style={{ textAlign: "center" }}>
          <p className="t-help" style={{ margin: 0 }}>You need a student account before you can join a classroom.</p>
          <div style={{ display: "flex", gap: 10, justifyContent: "center", marginTop: 12, flexWrap: "wrap" }}>
            <Link className="t-btn" href="/student/signup">Create account →</Link>
            <Link className="t-btn t-btn--ghost" href="/student/login">Log in</Link>
          </div>
        </div>
      ) : (
        <form className="t-card" style={{ gap: 14, padding: 26, textAlign: "center" }} onSubmit={handleJoin} noValidate>
          <label className="t-label" htmlFor="classroom-code" style={{ textAlign: "left" }}>Classroom code from your teacher</label>
          <input
            id="classroom-code"
            className="t-input"
            style={{ fontSize: 34, letterSpacing: "0.3em", textAlign: "center", fontWeight: 800, textTransform: "uppercase" }}
            autoComplete="off"
            autoCapitalize="characters"
            autoCorrect="off"
            spellCheck={false}
            maxLength={6}
            placeholder="——————"
            value={code}
            onChange={(event) => setCode(event.target.value.toUpperCase().replace(/[^0-9A-Z]/g, "").slice(0, 6))}
            autoFocus
          />
          {error ? (
            <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
              <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
            </div>
          ) : null}
          <button type="submit" className="t-btn" disabled={busy || code.length !== 6} style={{ justifyContent: "center", fontSize: 16, padding: "13px 18px" }}>
            {busy ? "Joining…" : "Join classroom →"}
          </button>
          <p className="t-help" style={{ margin: 0 }}>The code grants classroom membership only. It is never a password and never reaches your account.</p>
        </form>
      )}
    </div>
  );
}
