"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { setStudentToken } from "@/lib/api";
import {
  isSupabaseConfigured,
  sendPasswordReset,
  signInStudentWithPassword,
  signUpStudentWithPassword,
} from "@/lib/auth";
import { syncStudentProfile } from "@/lib/student/student-api";

export function StudentAuthForm({ mode }: { mode: "signup" | "login" }) {
  const router = useRouter();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const isSignup = mode === "signup";

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setNotice(null);

    const trimmedEmail = email.trim();
    if (isSignup && displayName.trim().length < 2) {
      setError("Choose a display name — this is what your teacher and group see.");
      return;
    }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
      setError("Enter a valid email address.");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (isSignup && password !== confirm) {
      setError("Passwords do not match.");
      return;
    }

    setBusy(true);
    try {
      const result = isSignup
        ? await signUpStudentWithPassword(trimmedEmail, password, displayName.trim())
        : { accessToken: (await signInStudentWithPassword(trimmedEmail, password)).accessToken, needsEmailConfirmation: false };

      if (result.needsEmailConfirmation) {
        setNotice("Account created — check your inbox to confirm your email, then log in.");
        return;
      }

      setStudentToken(result.accessToken ?? "");
      try {
        await syncStudentProfile(isSignup ? displayName.trim() : undefined);
      } catch {
        // The account exists; the profile links on first authenticated call.
      }
      router.replace("/student/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const handleForgot = async () => {
    setError(null);
    setNotice(null);
    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setError("Enter your email first, then use “Forgot password”.");
      return;
    }
    setBusy(true);
    try {
      await sendPasswordReset(trimmedEmail);
      setNotice("If an account exists for that email, a reset link is on its way.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not send the reset email.");
    } finally {
      setBusy(false);
    }
  };

  if (!isSupabaseConfigured) {
    return (
      <div className="t-card" style={{ padding: 26 }}>
        <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 24, fontWeight: 400 }}>Student sign-in is unavailable</h2>
        <p style={{ margin: "8px 0 0", fontSize: 13.5, color: "rgba(22,22,22,0.65)" }}>
          This deployment has no authentication provider configured. Ask your teacher to start the session.
        </p>
        <Link className="t-btn" href="/join" style={{ marginTop: 14, justifyContent: "center" }}>Enter with a session code →</Link>
      </div>
    );
  }

  return (
    <form className="t-card" style={{ gap: 14, padding: 26 }} onSubmit={handleSubmit} noValidate>
      <div>
        <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 26, fontWeight: 400 }}>
          {isSignup ? "Create your account" : "Welcome back"}
        </h2>
        <p style={{ margin: "6px 0 0", fontSize: 13.5, color: "rgba(22,22,22,0.65)" }}>
          {isSignup
            ? "Your identity across every classroom. You join classes with the code your teacher shares."
            : "Sign in to your PRITHVI LAB student workspace."}
        </p>
      </div>

      {error ? (
        <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
          <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
        </div>
      ) : null}
      {notice ? (
        <div className="lab-banner lab-banner--ok" role="status" style={{ margin: 0 }}>
          {notice}
        </div>
      ) : null}

      {isSignup ? (
        <div className="t-field">
          <label className="t-label" htmlFor="signup-name">Display name</label>
          <input
            id="signup-name"
            className="t-input"
            autoComplete="name"
            placeholder="Asha R."
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            autoFocus
          />
        </div>
      ) : null}

      <div className="t-field">
        <label className="t-label" htmlFor="student-email">Email</label>
        <input
          id="student-email"
          className="t-input"
          type="email"
          autoComplete="email"
          placeholder="you@yourschool.org"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoFocus={!isSignup}
        />
      </div>

      <div className="t-field">
        <label className="t-label" htmlFor="student-password">Password</label>
        <div style={{ position: "relative" }}>
          <input
            id="student-password"
            className="t-input"
            type={showPassword ? "text" : "password"}
            autoComplete={isSignup ? "new-password" : "current-password"}
            placeholder="At least 6 characters"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <button
            type="button"
            onClick={() => setShowPassword((value) => !value)}
            aria-label={showPassword ? "Hide password" : "Show password"}
            style={{ position: "absolute", right: 12, top: "50%", transform: "translateY(-50%)", background: "none", border: "none", cursor: "pointer", fontSize: 12, fontWeight: 700, color: "rgba(22,22,22,0.55)" }}
          >
            {showPassword ? "HIDE" : "SHOW"}
          </button>
        </div>
      </div>

      {isSignup ? (
        <div className="t-field">
          <label className="t-label" htmlFor="student-confirm">Confirm password</label>
          <input
            id="student-confirm"
            className="t-input"
            type={showPassword ? "text" : "password"}
            autoComplete="new-password"
            placeholder="Re-enter your password"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
          />
        </div>
      ) : null}

      <button type="submit" className="t-btn" disabled={busy} style={{ justifyContent: "center", fontSize: 15, padding: "13px 18px" }}>
        {busy ? (isSignup ? "Creating your account…" : "Signing in…") : isSignup ? "Create account →" : "Sign in →"}
      </button>

      {!isSignup ? (
        <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={handleForgot}>
          Forgot password
        </button>
      ) : null}

      <p className="t-help" style={{ margin: 0, textAlign: "center" }}>
        {isSignup ? (
          <>Already have an account? <Link href="/student/login" style={{ fontWeight: 700 }}>Log in</Link></>
        ) : (
          <>New to PRITHVI LAB? <Link href="/student/signup" style={{ fontWeight: 700 }}>Create an account</Link></>
        )}
      </p>
    </form>
  );
}
