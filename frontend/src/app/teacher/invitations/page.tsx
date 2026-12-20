"use client";

import { useState, useCallback, useEffect } from "react";
import Link from "next/link";
import {
  createTeacherInvitation,
  listTeacherInvitations,
  ApiError,
  type TeacherInvitationListItem,
  type TeacherInvitationResponse,
} from "@/lib/api";

export default function TeacherInvitationsPage() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [invitation, setInvitation] = useState<TeacherInvitationResponse | null>(null);
  const [invitations, setInvitations] = useState<TeacherInvitationListItem[]>([]);
  const [loadingInvitations, setLoadingInvitations] = useState(true);

  const loadInvitations = useCallback(async () => {
    try {
      setInvitations(await listTeacherInvitations());
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to load your invitations. Try again."
      );
    } finally {
      setLoadingInvitations(false);
    }
  }, []);

  useEffect(() => {
    void loadInvitations();
  }, [loadInvitations]);

  const isValidEmail = (value: string) => {
    const trimmed = value.trim();
    return trimmed.includes("@") && trimmed.length > 0;
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setInvitation(null);

    if (!isValidEmail(email)) {
      setError("Enter a valid email address.");
      return;
    }

    setBusy(true);
    try {
      const created = await createTeacherInvitation(email);
      setInvitation(created);
      await loadInvitations();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to create invitation. Try again."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleCopy = useCallback(async (token: string) => {
    await navigator.clipboard.writeText(token);
  }, []);

  return (
    <main className="subject-page" style={{ minHeight: "100vh" }}>
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home" />
        <Link className="lab-topbar-back" href="/teacher/dashboard">
          ← Dashboard
        </Link>
      </header>

      <div
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "minmax(0, 1.05fr) minmax(320px, 420px)",
          gap: 24,
          alignItems: "center",
          width: "min(1120px, 100% - 40px)",
          margin: "0 auto",
          padding: "28px 0 64px",
        }}
        className="login-grid"
      >
        <section
          style={{
            background: "var(--ink)",
            borderRadius: 24,
            border: "2px solid var(--ink)",
            padding: "clamp(28px, 4vw, 52px)",
            color: "var(--cream)",
            position: "relative",
            overflow: "hidden",
            minHeight: 420,
            display: "flex",
            flexDirection: "column",
            gap: 18,
            boxShadow: "0 10px 0 rgba(22,22,22,0.35)",
          }}
        >
          <span className="t-side-kicker" style={{ alignSelf: "flex-start" }}>
            PRITHVI LAB · Teacher Invitations
          </span>
          <h1
            style={{
              margin: 0,
              fontFamily: "var(--font-display)",
              fontWeight: 400,
              fontSize: "clamp(44px, 6vw, 84px)",
              lineHeight: 0.95,
              textTransform: "uppercase",
              color: "var(--cream)",
            }}
          >
            INVITE A<br />
            <span style={{ color: "var(--lime)" }}>TEACHER</span>
          </h1>
          <p style={{ margin: 0, color: "rgba(247,246,240,0.78)", fontSize: 15, lineHeight: 1.6, maxWidth: "46ch" }}>
            Create a single-use invitation for a colleague. Share the token
            privately — the invitee uses it when registering at{" "}
            <Link href="/teacher/signup" style={{ color: "var(--lime)", fontWeight: 700 }}>
              /teacher/signup
            </Link>
            .
          </p>
        </section>

        <form
          className="t-card"
          style={{ gap: 14, padding: 26 }}
          onSubmit={handleSubmit}
          noValidate
        >
          <div>
            <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 26, fontWeight: 400 }}>
              New teacher invitation
            </h2>
          </div>

          {error ? (
            <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
              <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
            </div>
          ) : null}

          <div className="t-field">
            <label className="t-label" htmlFor="invite-email">Invitee email</label>
            <input
              id="invite-email"
              className="t-input"
              type="email"
              autoComplete="email"
              placeholder="colleague@school.org"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
            <p className="t-help" style={{ margin: 0 }}>
              The invitation is bound to this email address. The invitee must
              register with the same email.
            </p>
          </div>

          <button
            type="submit"
            className="t-btn"
            disabled={busy}
            style={{ justifyContent: "center", padding: "13px 18px", fontSize: 15 }}
          >
            {busy ? "Creating invitation…" : "Create invitation"}
          </button>

          {invitation ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 12 }}>
              <div
                role="status"
                className="lab-banner lab-banner--ok"
                style={{ margin: 0 }}
              >
                <p style={{ margin: 0, fontWeight: 700 }}>Invitation created</p>
                <p style={{ margin: "4px 0 0", fontSize: 13.5, color: "rgba(22,22,22,0.65)" }}>
                  Share this token with {invitation.email}. They will need it to complete
                  teacher registration.
                </p>
              </div>

              <div
                style={{
                  border: "1px dashed rgba(22,22,22,0.25)",
                  borderRadius: 8,
                  padding: 12,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 10,
                }}
              >
                <code
                  style={{
                    fontSize: 13,
                    fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace",
                    wordBreak: "break-all",
                    flex: 1,
                    color: "var(--ink)",
                  }}
                >
                  {invitation.token}
                </code>
                <button
                  type="button"
                  onClick={() => handleCopy(invitation.token)}
                  disabled={busy}
                  style={{
                    background: "none",
                    border: "none",
                    padding: 6,
                    cursor: "pointer",
                    color: "var(--orange)",
                    fontWeight: 700,
                    fontSize: 12,
                  }}
                >
                  Copy
                </button>
              </div>

              <div className="t-help" style={{ margin: 0, fontSize: 13, color: "rgba(22,22,22,0.65)" }}>
                Expires:{ " "}
                <strong>
                  {new Date(invitation.expires_at).toLocaleString(undefined, {
                    month: "short",
                    day: "numeric",
                    year: "numeric",
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </strong>
                . Single-use only — consumed when the invitee registers.
              </div>
            </div>
          ) : null}

          <p className="t-help" style={{ margin: "6px 0 0", textAlign: "center" }}>
            Already have an account?{" "}
            <Link href="/teacher/dashboard" style={{ color: "var(--orange)", fontWeight: 700 }}>
              Go to dashboard
            </Link>
          </p>
        </form>

        <section className="t-card" style={{ gap: 12, padding: 26 }}>
          <div>
            <h2 style={{ margin: 0, fontFamily: "var(--font-display)", fontSize: 26, fontWeight: 400 }}>
              Your invitations
            </h2>
            <p className="t-help" style={{ margin: "6px 0 0" }}>
              Tokens are shown only once when an invitation is created.
            </p>
          </div>

          {loadingInvitations ? (
            <p className="t-help" style={{ margin: 0 }}>Loading invitations…</p>
          ) : invitations.length === 0 ? (
            <p className="t-help" style={{ margin: 0 }}>No invitations created yet.</p>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {invitations.map((item) => (
                <div
                  key={item.invitation_id}
                  className="t-card"
                  style={{ padding: 14, border: "1px solid rgba(22,22,22,0.16)" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                    <strong>{item.email}</strong>
                    <span className="t-help">
                      {item.is_active ? "Active" : item.used_at ? "Used" : "Expired"}
                    </span>
                  </div>
                  <p className="t-help" style={{ margin: "6px 0 0" }}>
                    Expires {new Date(item.expires_at).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
