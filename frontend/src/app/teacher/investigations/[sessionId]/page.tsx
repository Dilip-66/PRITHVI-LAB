"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  getInvestigationSession,
  getSessionProgress,
  startInvestigationSession,
  pauseInvestigationSession,
  resumeInvestigationSession,
  closeInvestigationSession,
  regenerateAccessCodes,
  revokeAccessCodes,
  updateInvestigationSession,
  sharedDeviceState,
  ApiError,
  type InvestigationSessionView,
  type SessionProgressView,
} from "@/lib/api";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const STAGE_LABELS: Record<string, string> = {
  not_started: "Not started",
  started: "Started",
  prediction_completed: "Prediction done",
  virtual_completed: "Simulation done",
  measurements_recorded: "Trials recorded",
  explanation_completed: "Explanation done",
  submitted: "Submitted",
  reviewed: "Reviewed",
};

function CopyButton({ value, label }: { value: string; label: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className="t-btn t-btn--ghost t-btn--sm"
      aria-label={`Copy ${label}`}
      onClick={() => {
        void navigator.clipboard?.writeText(value);
        setCopied(true);
        window.setTimeout(() => setCopied(false), 1500);
      }}
    >
      {copied ? "Copied ✓" : `Copy ${label}`}
    </button>
  );
}

export default function SessionDetailPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);
  const [session, setSession] = useState<InvestigationSessionView | null>(null);
  const [progress, setProgress] = useState<SessionProgressView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ kind: "error" | "ok"; text: string } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [revealedCodes, setRevealedCodes] = useState<{ join_code: string | null; group_codes: Record<string, string> } | null>(null);
  const [locked, setLocked] = useState(false);
  const [titleDraft, setTitleDraft] = useState("");

  const load = useCallback(() => {
    Promise.all([getInvestigationSession(sessionId), getSessionProgress(sessionId)])
      .then(([sessionView, progressView]) => {
        setSession(sessionView);
        setProgress(progressView);
        setTitleDraft((draft) => draft || sessionView.title);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the investigation."));
  }, [sessionId]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    if (session?.access_mode === "shared_device") {
      sharedDeviceState(sessionId).then((state) => setLocked(state.locked)).catch(() => undefined);
    }
  }, [session?.access_mode, sessionId]);

  const run = async (key: string, operation: () => Promise<unknown>, success: string) => {
    setBusy(key);
    setBanner(null);
    try {
      await operation();
      load();
      setBanner({ kind: "ok", text: success });
    } catch (err) {
      setBanner({ kind: "error", text: err instanceof ApiError ? err.message : "Action failed." });
    } finally {
      setBusy(null);
    }
  };

  const handleStart = async () => {
    setBusy("start");
    setBanner(null);
    try {
      const started = await startInvestigationSession(sessionId);
      setRevealedCodes({ join_code: started.join_code, group_codes: started.group_codes });
      load();
      setBanner({ kind: "ok", text: "Investigation started. Codes are shown once — share them now." });
    } catch (err) {
      setBanner({ kind: "error", text: err instanceof ApiError ? err.message : "Could not start." });
    } finally {
      setBusy(null);
    }
  };

  const handleRegenerate = async () => {
    setBusy("regenerate");
    setBanner(null);
    try {
      const codes = await regenerateAccessCodes(sessionId);
      setRevealedCodes({ join_code: codes.join_code, group_codes: codes.group_codes });
      load();
      setBanner({ kind: "ok", text: "New codes issued. Old codes and workspace passes are revoked." });
    } catch (err) {
      setBanner({ kind: "error", text: err instanceof ApiError ? err.message : "Could not regenerate." });
    } finally {
      setBusy(null);
    }
  };

  const handleClose = () => {
    if (!window.confirm("Close this investigation? No group will be able to join or edit afterwards. All evidence is preserved.")) return;
    void run("close", () => closeInvestigationSession(sessionId), "Investigation closed.");
  };

  if (error) return <div className="t-content"><ErrorState title="Investigation unavailable" message={error} onRetry={load} /></div>;
  if (!session || !progress) return <div className="t-content"><LoadingState label="Opening the investigation…" /></div>;

  const isDraft = session.status === "draft";
  const isActive = session.status === "active";
  const isPaused = session.status === "paused";
  const isClosed = session.status === "closed";

  return (
    <div className="t-content">
      <Link href="/teacher/investigations" className="t-help" style={{ textDecoration: "none" }}>← All investigations</Link>

      <div className="t-section-head" style={{ marginTop: 14 }}>
        <div style={{ minWidth: 0 }}>
          {isDraft ? (
            <div style={{ display: "flex", gap: 8, alignItems: "center", maxWidth: 560 }}>
              <input
                className="t-input"
                style={{ fontSize: 18, fontWeight: 700 }}
                aria-label="Investigation title"
                value={titleDraft}
                onChange={(event) => setTitleDraft(event.target.value)}
                onBlur={() => {
                  if (titleDraft.trim() && titleDraft.trim() !== session.title) {
                    void run("rename", () => updateInvestigationSession(sessionId, { title: titleDraft.trim() }), "Title updated.");
                  }
                }}
              />
            </div>
          ) : (
            <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 42px)", marginTop: 6 }}>{session.title.toUpperCase()}</h1>
          )}
          <p className="t-help" style={{ margin: "6px 0 0" }}>
            {session.classroom_name ?? "No classroom"} · {session.experiment_key} v{session.experiment_version} · {session.access_mode === "shared_device" ? "Shared classroom device" : "Student devices"}
          </p>
          <div className="t-chip-row" style={{ marginTop: 8 }}>
            <StatusBadge status={session.status} />
            <span className="t-chip">{session.group_count} groups</span>
            <span className="t-chip">{session.submitted_count} submitted</span>
            <span className="t-chip">{session.reviewed_count} reviewed</span>
            {locked ? <span className="t-chip" style={{ background: "#fde68a", borderColor: "#b45309" }}>Workspace locked</span> : null}
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", justifyContent: "flex-end" }}>
          {isDraft && (
            <button type="button" className="t-btn" disabled={busy !== null} onClick={handleStart}>
              {busy === "start" ? "Starting…" : "Start investigation"}
            </button>
          )}
          {isActive && (
            <button type="button" className="t-btn t-btn--ghost" disabled={busy !== null} onClick={() => run("pause", () => pauseInvestigationSession(sessionId), "Paused. No group can write until you resume.")}>
              Pause
            </button>
          )}
          {isPaused && (
            <button type="button" className="t-btn" disabled={busy !== null} onClick={() => run("resume", () => resumeInvestigationSession(sessionId), "Resumed.")}>
              Resume
            </button>
          )}
          {!isDraft && !isClosed && (
            <button type="button" className="t-btn t-btn--danger" disabled={busy !== null} onClick={handleClose}>
              Close investigation
            </button>
          )}
        </div>
      </div>

      {banner ? (
        <div className={`lab-banner lab-banner--${banner.kind === "ok" ? "ok" : "error"}`} role="status">{banner.text}</div>
      ) : null}

      {/* Revealed codes (start or regenerate) */}
      {revealedCodes && (
        <section className="lab-panel" style={{ marginTop: 16, border: "2px solid var(--ink)" }} aria-labelledby="codes-panel">
          <h2 id="codes-panel" className="lab-panel-title">Session codes — shown once</h2>
          {session.access_mode === "student_devices" ? (
            <div style={{ textAlign: "center", padding: "8px 0 4px" }}>
              <div className="t-label">Class join code</div>
              <div className="t-handover-title" style={{ color: "var(--ink)", fontSize: "clamp(40px, 8vw, 64px)", letterSpacing: "0.22em" }}>
                {revealedCodes.join_code ?? "———"}
              </div>
              <div style={{ display: "flex", gap: 10, justifyContent: "center", marginTop: 8 }}>
                {revealedCodes.join_code ? <CopyButton value={revealedCodes.join_code} label="code" /> : null}
              </div>
            </div>
          ) : null}
          <div className="t-table-wrap" style={{ marginTop: 10 }}>
            <table className="t-table">
              <thead><tr><th>Group</th><th>Group credential</th><th></th></tr></thead>
              <tbody>
                {Object.entries(revealedCodes.group_codes).map(([groupName, code]) => (
                  <tr key={groupName}>
                    <td style={{ fontWeight: 700 }}>{groupName}</td>
                    <td><code style={{ fontSize: 16, letterSpacing: "0.18em", fontWeight: 800 }}>{code}</code></td>
                    <td><CopyButton value={code} label="group code" /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="t-help" style={{ margin: "10px 0 0" }}>
            Students enter the join code at /join, then their group credential. Anyone can rotate these at any time with “Regenerate codes” (old codes die instantly).
          </p>
        </section>
      )}

      {/* Code management row */}
      {!isDraft && (
        <div className="t-card" style={{ marginTop: 16, flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <div style={{ flex: 1, minWidth: 220 }}>
            <div className="t-card-title" style={{ fontSize: 16 }}>Access codes</div>
            <div className="t-card-sub">Raw codes are never stored. Regenerating revokes every outstanding pass; closing the investigation does the same.</div>
          </div>
          <button type="button" className="t-btn t-btn--ghost t-btn--sm" disabled={busy !== null || isClosed} onClick={handleRegenerate}>
            {busy === "regenerate" ? "Regenerating…" : "Regenerate codes"}
          </button>
          <button type="button" className="t-btn t-btn--danger t-btn--sm" disabled={busy !== null || isClosed} onClick={() => run("revoke", () => revokeAccessCodes(sessionId), "All passes revoked.")}>
            Revoke now
          </button>
        </div>
      )}

      {/* Shared device shortcut */}
      {session.access_mode === "shared_device" && !isDraft && (
        <div className="t-card" style={{ marginTop: 16, flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: 12 }}>
          <div style={{ flex: 1, minWidth: 220 }}>
            <div className="t-card-title" style={{ fontSize: 16 }}>Shared device mode</div>
            <div className="t-card-sub">Hand this device to each group in turn — their screens never mix.</div>
          </div>
          <Link className="t-btn" href={`/teacher/investigations/${sessionId}/shared-device`}>Open handover screen →</Link>
        </div>
      )}

      {/* Group progress */}
      <section className="t-section" style={{ marginTop: 22 }} aria-labelledby="progress-heading">
        <div className="t-section-head">
          <h2 id="progress-heading" className="t-section-title">Group progress — live</h2>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${sessionId}/live`}>Live monitor</Link>
            <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${sessionId}/review`}>Review queue</Link>
            <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${sessionId}/results`}>Results</Link>
            <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${sessionId}/groups`}>Groups</Link>
          </div>
        </div>

        <div className="t-table-wrap">
          <table className="t-table">
            <thead>
              <tr><th>Group</th><th>Members</th><th>Stage</th><th>Attempt</th><th>Trials</th><th>Review</th></tr>
            </thead>
            <tbody>
              {progress.groups.map((row) => (
                <tr key={row.group_id}>
                  <td><strong>{row.group_name}</strong>{progress.active_group_id === row.group_id ? <span className="t-chip t-chip--lime" style={{ marginLeft: 8 }}>ON DEVICE NOW</span> : null}</td>
                  <td>{row.member_count}</td>
                  <td>{STAGE_LABELS[row.stage] ?? row.stage}</td>
                  <td><StatusBadge status={row.attempt_status} /></td>
                  <td>{row.trial_count}</td>
                  <td>{row.review_decision ? <StatusBadge status={row.review_decision} /> : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
