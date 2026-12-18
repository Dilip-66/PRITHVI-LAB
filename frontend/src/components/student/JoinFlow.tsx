"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Wordmark } from "@/components/landing/Header";
import {
  studentJoin,
  studentAuthorizeGroup,
  setGroupToken,
  ApiError,
  type StudentJoinView,
} from "@/lib/api";

export function JoinFlow({ initialCode = "", redirectTo, ctaLabel }: { initialCode?: string; redirectTo?: string; ctaLabel?: string }) {
  const router = useRouter();
  const [code, setCode] = useState(initialCode.toUpperCase());
  const [groupCode, setGroupCode] = useState("");
  const [session, setSession] = useState<StudentJoinView | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const normalize = (value: string) =>
    value.toUpperCase().replace(/[^0-9A-Z]/g, "").slice(0, 6);

  const handleJoin = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (code.length !== 6) {
      setError("The session code is 6 characters — check with your teacher.");
      return;
    }
    setBusy(true);
    try {
      const joined = await studentJoin(code);
      setSession(joined);
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 404) setError("That code doesn’t match an open investigation. Check it and try again.");
        else if (err.status === 409) setError(err.message);
        else setError(err.message);
      } else {
        setError("Network problem — you can keep this page open and try again.");
      }
    } finally {
      setBusy(false);
    }
  };

  const handleAuthorize = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    const cleaned = normalize(groupCode);
    if (cleaned.length !== 6) {
      setError("Your group code is 6 characters, from your teacher or the board.");
      return;
    }
    setBusy(true);
    try {
      const authorized = await studentAuthorizeGroup(code, cleaned);
      setGroupToken(authorized.token);
      router.push(
        redirectTo ?? (authorized.attempt_id ? `/workspace/${authorized.attempt_id}` : "/workspace/new"),
      );
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 403) setError("That group code doesn’t match this session. Ask your teacher — don’t try other groups’ codes.");
        else if (err.status === 409) setError(err.message);
        else setError(err.message);
      } else {
        setError("Network problem — try again in a moment.");
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="subject-page" style={{ minHeight: "100vh" }}>
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/">← Home</Link>
      </header>

      <main style={{ flex: 1, display: "grid", placeItems: "center", padding: "20px 16px 64px" }}>
        <div style={{ width: "min(480px, 100%)" }}>
          <span className="subject-pill">Students</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(34px, 8vw, 54px)", marginTop: 10, textAlign: "center" }}>
            JOIN THE <span className="accent">LAB</span>
          </h1>

          {!session ? (
            <form className="t-card" style={{ marginTop: 16, textAlign: "center" }} onSubmit={handleJoin} noValidate>
              <label className="t-label" htmlFor="join-code" style={{ textAlign: "left" }}>Session code from your teacher</label>
              <input
                id="join-code"
                className="t-input"
                style={{ fontSize: 34, letterSpacing: "0.3em", textAlign: "center", fontWeight: 800, textTransform: "uppercase" }}
                autoComplete="off"
                autoCapitalize="characters"
                autoCorrect="off"
                spellCheck={false}
                inputMode="text"
                placeholder="——————"
                maxLength={6}
                value={code}
                onChange={(event) => setCode(normalize(event.target.value))}
                autoFocus
              />
              {error ? (
                <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
                  <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
                </div>
              ) : null}
              <button type="submit" className="t-btn" disabled={busy || code.length !== 6} style={{ justifyContent: "center", fontSize: 16, padding: "13px 18px" }}>
                {busy ? "Checking…" : "Continue →"}
              </button>
              <p className="t-help" style={{ margin: 0 }}>Your teacher opens the session and shows the code on the board.</p>
            </form>
          ) : (
            <form className="t-card" style={{ marginTop: 16, textAlign: "center" }} onSubmit={handleAuthorize} noValidate>
              <div className="lab-banner lab-banner--ok" style={{ margin: 0 }} role="status">
                <strong>{session.title}</strong>
                <div style={{ fontSize: 12, marginTop: 2 }}>{session.access_mode === "student_devices" ? "Join from this device with your group credential." : "This investigation uses the shared classroom device."}</div>
              </div>
              <label className="t-label" htmlFor="group-code" style={{ textAlign: "left" }}>Your group credential</label>
              <input
                id="group-code"
                className="t-input"
                style={{ fontSize: 30, letterSpacing: "0.3em", textAlign: "center", fontWeight: 800, textTransform: "uppercase" }}
                autoComplete="off"
                autoCapitalize="characters"
                autoCorrect="off"
                spellCheck={false}
                placeholder="——————"
                maxLength={6}
                value={groupCode}
                onChange={(event) => setGroupCode(normalize(event.target.value))}
                autoFocus
              />
              {error ? (
                <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
                  <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
                </div>
              ) : null}
              <button type="submit" className="t-btn" disabled={busy || normalize(groupCode).length !== 6} style={{ justifyContent: "center", fontSize: 16, padding: "13px 18px" }}>
                {busy ? "Opening your space…" : ctaLabel ?? "Open our workspace →"}
              </button>
              <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => { setSession(null); setError(null); }}>
                ← Use a different session code
              </button>
            </form>
          )}
        </div>
      </main>
    </div>
  );
}
