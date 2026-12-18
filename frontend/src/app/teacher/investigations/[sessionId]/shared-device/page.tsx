"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import {
  getInvestigationSession,
  getSessionProgress,
  sharedDeviceActivate,
  sharedDeviceLock,
  sharedDeviceUnlock,
  sharedDeviceState,
  closeInvestigationSession,
  setGroupToken,
  ApiError,
  type InvestigationSessionView,
  type SessionProgressView,
  type SharedDeviceStateView,
} from "@/lib/api";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const STAGE_LABELS: Record<string, string> = {
  not_started: "Not started",
  started: "Started",
  prediction_completed: "Prediction done",
  virtual_completed: "Simulation done",
  measurements_recorded: "Trials recorded",
  explanation_completed: "Explanation written",
  submitted: "Submitted ✓",
  reviewed: "Reviewed ✓",
};

export default function SharedDevicePage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);
  const router = useRouter();
  const searchParams = useSearchParams();
  const justReturned = searchParams.get("returned") === "1";

  const [session, setSession] = useState<InvestigationSessionView | null>(null);
  const [progress, setProgress] = useState<SessionProgressView | null>(null);
  const [deviceState, setDeviceState] = useState<SharedDeviceStateView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(() => {
    Promise.all([
      getInvestigationSession(sessionId),
      getSessionProgress(sessionId),
      sharedDeviceState(sessionId),
    ])
      .then(([sessionView, progressView, state]) => {
        setSession(sessionView);
        setProgress(progressView);
        setDeviceState(state);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the handover screen."));
  }, [sessionId]);

  useEffect(() => { load(); }, [load]);

  const activate = async (groupId: string) => {
    setBusy(groupId);
    setBanner(null);
    try {
      const activated = await sharedDeviceActivate(sessionId, groupId);
      setGroupToken(activated.token);
      // The workspace creates/fetches this group's attempt.
      router.push(`/workspace/new?shared=1&session=${sessionId}`);
    } catch (err) {
      setBanner(err instanceof ApiError ? err.message : "Could not activate the group workspace.");
      setBusy(null);
    }
  };

  const toggleLock = async () => {
    setBusy("lock");
    setBanner(null);
    try {
      if (deviceState?.locked) {
        await sharedDeviceUnlock(sessionId);
        setBanner("Workspace unlocked. The active group can continue.");
      } else {
        await sharedDeviceLock(sessionId);
        setBanner("Workspace locked. No group can read or write until you unlock.");
      }
      load();
    } catch (err) {
      setBanner(err instanceof ApiError ? err.message : "Could not change the lock.");
    } finally {
      setBusy(null);
    }
  };

  const handleClose = () => {
    if (!window.confirm("Close this investigation? Evidence is preserved; no group will be able to edit afterwards.")) return;
    void (async () => {
      setBusy("close");
      try {
        await closeInvestigationSession(sessionId);
        router.push(`/teacher/investigations/${sessionId}`);
      } catch (err) {
        setBanner(err instanceof ApiError ? err.message : "Could not close the investigation.");
        setBusy(null);
      }
    })();
  };

  if (error) return <div className="t-content"><ErrorState title="Handover screen unavailable" message={error} onRetry={load} /></div>;
  if (!session || !progress || !deviceState) return <div className="t-content"><LoadingState label="Preparing the handover screen…" /></div>;

  // A group that already submitted has finished with the device: hide the
  // "on this device" panel so the teacher picks the next group.
  const activeGroup = deviceState.active_group_id
    ? progress.groups.find((group) => group.group_id === deviceState.active_group_id) ?? null
    : null;
  const activeGroupDone = Boolean(
    activeGroup &&
      (activeGroup.attempt_status === "submitted" ||
        activeGroup.attempt_status === "reviewed"),
  );
  const showActivePanel = activeGroup && !activeGroupDone;

  const nextCandidates = progress.groups.filter(
    (group) => group.group_id !== deviceState.active_group_id && group.attempt_status !== "reviewed",
  );

  return (
    <div className="t-content" style={{ maxWidth: 980 }}>
      <Link href={`/teacher/investigations/${sessionId}`} className="t-help" style={{ textDecoration: "none" }}>← Session dashboard</Link>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 14, flexWrap: "wrap", marginTop: 12 }}>
        <div>
          <span className="subject-pill">Shared device handover</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>{session.title.toUpperCase()}</h1>
          <p className="t-help" style={{ margin: "4px 0 0" }}>{session.classroom_name ?? ""} · {progress.groups.length} groups · {session.experiment_key}</p>
        </div>
        <StatusBadge status={session.status} />
      </div>

      {banner ? <div className="lab-banner lab-banner--ok" role="status" style={{ marginTop: 12 }}>{banner}</div> : null}

      {/* Neutral privacy screen after a handover */}
      {justReturned ? (
        <div className="t-handover" style={{ marginTop: 18 }} role="status">
          <div className="t-handover-title">Workspace closed.</div>
          <p className="t-handover-sub">Group work is saved and safe. Hand this device to the next group — their screen never shows the previous group’s work.</p>
          <button type="button" className="t-btn" onClick={() => router.replace(`/teacher/investigations/${sessionId}/shared-device`)}>
            Choose the next group →
          </button>
        </div>
      ) : null}

      {/* Active workspace panel */}
      {showActivePanel && activeGroup ? (
        <div className="t-card t-card--active" style={{ marginTop: 16 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
            <div>
              <div className="t-label" style={{ margin: 0 }}>On this device now</div>
              <div className="t-card-title" style={{ fontSize: 26 }}>{activeGroup.group_name}</div>
              <div className="t-card-sub">{STAGE_LABELS[activeGroup.stage] ?? activeGroup.stage} · {activeGroup.trial_count} trials · {activeGroup.member_count} members</div>
            </div>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button type="button" className="t-btn t-btn--ghost" disabled={busy !== null} onClick={toggleLock}>
                {deviceState.locked ? "Unlock workspace" : "Lock workspace"}
              </button>
              <button type="button" className="t-btn t-btn--ink" disabled={busy !== null} onClick={() => router.push(`/workspace/new?shared=1&session=${sessionId}`)}>
                Open their workspace →
              </button>
            </div>
          </div>
          <p className="t-help" style={{ margin: 0 }}>
            When the group is done, press “Open their workspace” — inside, they submit and press “Return device to teacher”, which lands you back here for the next group.
          </p>
        </div>
      ) : null}

      {/* Group list / activation */}
      <section className="t-section" style={{ marginTop: 18 }} aria-labelledby="activate-heading">
        <div className="t-section-head">
          <h2 id="activate-heading" className="t-section-title">{showActivePanel ? "Switch to the next group" : "Activate a group"}</h2>
          <button type="button" className="t-btn t-btn--danger t-btn--sm" disabled={busy !== null} onClick={handleClose}>
            End investigation
          </button>
        </div>
        <div className="t-grid-3">
          {progress.groups.map((group) => {
            const isActive = group.group_id === deviceState.active_group_id;
            return (
              <div key={group.group_id} className={`t-card${isActive ? " t-card--active" : ""}`}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <h3 className="t-card-title" style={{ fontSize: 16 }}>{group.group_name}</h3>
                  <StatusBadge status={group.attempt_status} />
                </div>
                <div className="t-card-sub">{STAGE_LABELS[group.stage] ?? group.stage}</div>
                <div className="t-card-sub">{group.member_count} members · {group.trial_count} trials</div>
                <button
                  type="button"
                  className="t-btn"
                  style={{ marginTop: "auto" }}
                  disabled={busy !== null || session.status !== "active" || isActive}
                  onClick={() => activate(group.group_id)}
                >
                  {isActive ? "On this device" : busy === group.group_id ? "Activating…" : `Activate ${group.group_name}`}
                </button>
              </div>
            );
          })}
        </div>
        {nextCandidates.length === 0 && !showActivePanel ? (
          <p className="t-help" style={{ marginTop: 10 }}>Every group has been reviewed. You can close the investigation from above.</p>
        ) : null}
      </section>
    </div>
  );
}
