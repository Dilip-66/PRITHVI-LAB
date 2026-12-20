"use client";

import { useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { setToken } from "@/lib/api";
import {
  getStoredInvitationToken,
  isSupabaseConfigured,
  sendPasswordReset,
  setStoredInvitationToken,
  signInWithPassword,
  syncTeacherProfile,
  verifyDevToken,
} from "@/lib/auth";

export function TeacherLoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawNext = searchParams.get("next") ?? "/teacher/dashboard";
  const next = rawNext.startsWith("/") && !rawNext.startsWith("//") ? rawNext : "/teacher/dashboard";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [devToken, setDevToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const supabaseMode = isSupabaseConfigured;

  const finish = async (accessToken: string) => {
    setToken(accessToken);

    // Sync the teacher actor: create it if it doesn't exist yet. Pass the
    // stored invitation token so registration can complete when Supabase
    // requires email confirmation before issuing a session.
    const displayName =
      window.localStorage.getItem("prithvix_student_display_name") || undefined;
    const invitationToken = getStoredInvitationToken();
    try {
      await syncTeacherProfile(displayName, invitationToken || undefined);
      setStoredInvitationToken("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Teacher account not found. Please create an account first."
      );
      setBusy(false);
      return;
    }
    router.replace(next);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setNotice(null);

    if (supabaseMode) {
      const trimmedEmail = email.trim();
      if (!trimmedEmail || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(trimmedEmail)) {
        setError("Enter a valid email address.");
        return;
      }
      if (password.length < 6) {
        setError("Password must be at least 6 characters.");
        return;
      }
    } else if (!devToken.trim()) {
      setError("Paste the development access token from the backend.");
      return;
    }

    setBusy(true);
    try {
      const result = supabaseMode
        ? await signInWithPassword(email, password)
        : await verifyDevToken(devToken);
      await finish(result.accessToken);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed. Try again.");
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

  return (
    <form className="t-card" style={{ gap: 14, padding: 26 }} onSubmit={handleSubmit} noValidate>
      <div>
        <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 26, fontWeight: 400 }}>
          Teacher sign in
        </h2>
        <p style={{ margin: "6px 0 0", fontSize: 13.5, color: "rgba(22,22,22,0.65)" }}>
          {supabaseMode
            ? "Use your school account to manage classes and reviews."
            : "Development mode — paste the backend token to enter."}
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

      {supabaseMode ? (
        <>
          <div className="t-field">
            <label className="t-label" htmlFor="login-email">Email</label>
            <input
              id="login-email"
              className="t-input"
              type="email"
              autoComplete="email"
              placeholder="you@yourschool.org"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>

          <div className="t-field">
            <label className="t-label" htmlFor="teacher-password">Password</label>
            <div style={{ position: "relative" }}>
              <input
                id="teacher-password"
                className="t-input"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="Your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                style={{ paddingRight: 52 }}
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword((value) => !value)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                aria-pressed={showPassword}
                style={{
                  position: "absolute",
                  right: 6,
                  top: "50%",
                  transform: "translateY(-50%)",
                  border: "none",
                  background: "transparent",
                  cursor: "pointer",
                  fontSize: 12,
                  fontWeight: 700,
                  color: "rgba(22,22,22,0.65)",
                  padding: "6px 8px",
                }}
              >
                {showPassword ? "HIDE" : "SHOW"}
              </button>
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", marginTop: -6 }}>
            <button
              type="button"
              onClick={handleForgot}
              disabled={busy}
              style={{
                background: "none",
                border: "none",
                padding: 0,
                cursor: "pointer",
                color: "var(--orange)",
                fontWeight: 700,
                fontSize: 12.5,
              }}
            >
              Forgot password?
            </button>
          </div>
        </>
      ) : (
        <div className="t-field">
          <label className="t-label" htmlFor="login-dev-token">Development access token</label>
          <input
            id="login-dev-token"
            className="t-input"
            type="password"
            autoComplete="off"
            placeholder="Paste the token from backend .env (DEV_AUTH_TOKEN)"
            value={devToken}
            onChange={(event) => setDevToken(event.target.value)}
            required
          />
          <p className="t-help" style={{ margin: 0 }}>
            Supabase is not configured for this deployment. The backend verifies
            this token on every request; student access never uses it.
          </p>
        </div>
      )}

      <button type="submit" className="t-btn" disabled={busy} style={{ justifyContent: "center", padding: "13px 18px", fontSize: 15 }}>
        {busy ? "Signing in…" : "Sign in to the lab"}
      </button>

      <p className="t-help" style={{ margin: 0, textAlign: "center" }}>
        Students don’t sign in here — they join with their session code at{" "}
        <a href="/join" style={{ color: "var(--orange)", fontWeight: 700 }}>/join</a>.
      </p>
      <p className="t-help" style={{ margin: "6px 0 0", textAlign: "center" }}>
        New to PRITHVI LAB?{" "}
        <button
          type="button"
          onClick={() => router.push("/teacher/signup")}
          style={{
            background: "none",
            border: "none",
            padding: 0,
            cursor: "pointer",
            color: "var(--orange)",
            fontWeight: 700,
            fontSize: "inherit",
          }}
        >
          Create a teacher account
        </button>
        .
      </p>
    </form>
  );
}