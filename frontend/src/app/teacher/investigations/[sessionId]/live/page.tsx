"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getSessionProgress,
  sharedDeviceState,
  ApiError,
  type SessionProgressView,
  type SharedDeviceStateView,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const STAGE_LABELS: Record<string, string> = {
  not_started: "Not started",
  started: "Reading introduction",
  prediction_completed: "Prediction recorded",
  virtual_completed: "Virtual experiment done",
  measurements_recorded: "Physical trials recorded",
  explanation_completed: "Explanation written",
  submitted: "Submitted — awaiting review",
  reviewed: "Reviewed",
};

export default function LiveMonitorPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);
  const [progress, setProgress] = useState<SessionProgressView | null>(null);
  const [deviceState, setDeviceState] = useState<SharedDeviceStateView | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const next = await getSessionProgress(sessionId);
      setProgress(next);
      setError(null);
      if (next.access_mode === "shared_device") {
        sharedDeviceState(sessionId).then(setDeviceState).catch(() => undefined);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load progress.");
    }
  };

  useEffect(() => {
    void load();
    const interval = window.setInterval(() => { void load(); }, 5000);
    return () => window.clearInterval(interval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId]);

  if (error && !progress) {
    return <div className="t-content"><ErrorState title="Live monitor unavailable" message={error} onRetry={() => void load()} /></div>;
  }

  if (!progress) {
    return <div className="t-content"><LoadingState label="Watching the classroom…" /></div>;
  }

  return (
    <div className="t-content">
      <div className="t-section-head">
        <div>
          <Link href={`/teacher/investigations/${sessionId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to the investigation</Link>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 40px)", marginTop: 8 }}>
            LIVE <span className="accent">MONITOR</span>
          </h1>
          <p className="t-help" style={{ margin: "6px 0 0" }}>
            Refreshes every 5 seconds · session {progress.status}
            {progress.access_mode === "shared_device" && deviceState?.active_group_id ? ` · device with ${deviceState.active_group_name ?? "a group"}${deviceState.locked ? " (locked)" : ""}` : ""}
          </p>
        </div>
        <div className="t-chip-row">
          <span className="t-chip">{progress.groups.length} groups</span>
          <span className="t-chip">{progress.submitted_count} submitted</span>
          <span className="t-chip">{progress.reviewed_count} reviewed</span>
          <span className="t-chip t-chip--lime">{progress.completion_percent}% complete</span>
        </div>
      </div>

      {progress.groups.length === 0 ? (
        <EmptyState
          title="No groups yet"
          sub="Add groups to this session to see their progress here."
          action={<Link className="t-btn" href={`/teacher/investigations/${sessionId}/groups`}>Manage groups</Link>}
        />
      ) : (
        <div className="t-grid-3">
          {progress.groups.map((group) => (
            <article
              key={group.group_id}
              className={`t-card${progress.active_group_id === group.group_id ? " t-card--active" : ""}`}
              aria-label={`Group ${group.group_name}`}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <h2 className="t-card-title" style={{ fontSize: 17 }}>{group.group_name}</h2>
                <StatusBadge status={group.attempt_status} />
              </div>
              <p className="t-card-sub" style={{ margin: 0 }}>{group.member_count} members · {group.trial_count} valid trial{group.trial_count === 1 ? "" : "s"}</p>
              <p style={{ margin: 0, fontSize: 13.5, fontWeight: 600 }}>{STAGE_LABELS[group.stage] ?? group.stage}</p>
              {group.revision_number ? <p className="t-help" style={{ margin: 0 }}>Attempt revision {group.revision_number}</p> : null}
              {group.review_decision ? <p style={{ margin: 0 }}><StatusBadge status={group.review_decision} /></p> : null}
              <div style={{ marginTop: "auto", display: "flex", gap: 8, flexWrap: "wrap" }}>
                {group.attempt_id ? (
                  <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/reviews/${group.attempt_id}`}>View evidence →</Link>
                ) : (
                  <span className="t-help">No workspace opened yet</span>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
