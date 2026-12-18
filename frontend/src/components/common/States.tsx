"use client";

import type { ReactNode } from "react";

const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  active: "Active",
  paused: "Paused",
  closed: "Closed",
  expired: "Expired",
  not_started: "Not started",
  started: "Started",
  in_progress: "In progress",
  submitted: "Submitted",
  reviewed: "Reviewed",
  accepted: "Accepted",
  returned_for_correction: "Returned",
  rejected: "Rejected",
  needs_revision: "Returned (prev)",
  approved: "Approved",
  feedback_only: "Feedback only",
  pending: "Pending",
  shared_device: "Shared device",
  student_devices: "Student devices",
  requested: "Requested",
  under_review: "Under review",
  alternative_proposed: "Alternative proposed",
  preparing: "Preparing",
  ready_for_collection: "Ready for collection",
  dispatched: "Dispatched",
  received: "Received",
  in_use: "In use",
  return_requested: "Return requested",
  return_in_transit: "Return in transit",
  returned: "Returned",
  inspection_pending: "Inspection pending",
  exception: "Exception",
  completed: "Completed",
  cancelled: "Cancelled",
};

const STATUS_CLASSES: Record<string, string> = {
  draft: "t-badge t-badge--draft",
  active: "t-badge t-badge--active",
  paused: "t-badge t-badge--paused",
  closed: "t-badge t-badge--closed",
  expired: "t-badge t-badge--closed",
  not_started: "t-badge t-badge--not_started",
  started: "t-badge t-badge--pending",
  in_progress: "t-badge t-badge--pending",
  submitted: "t-badge t-badge--submitted",
  reviewed: "t-badge t-badge--reviewed",
  accepted: "t-badge t-badge--accepted",
  returned_for_correction: "t-badge t-badge--returned_for_correction",
  needs_revision: "t-badge t-badge--returned_for_correction",
  rejected: "t-badge t-badge--rejected",
  feedback_only: "t-badge t-badge--submitted",
  shared_device: "t-badge t-badge--shared_device",
  student_devices: "t-badge t-badge--student_devices",
  requested: "t-badge t-badge--pending",
  under_review: "t-badge t-badge--pending",
  alternative_proposed: "t-badge t-badge--paused",
  approved: "t-badge t-badge--active",
  preparing: "t-badge t-badge--paused",
  ready_for_collection: "t-badge t-badge--active",
  dispatched: "t-badge t-badge--pending",
  received: "t-badge t-badge--reviewed",
  in_use: "t-badge t-badge--pending",
  return_requested: "t-badge t-badge--paused",
  return_in_transit: "t-badge t-badge--paused",
  returned: "t-badge t-badge--submitted",
  inspection_pending: "t-badge t-badge--paused",
  exception: "t-badge t-badge--rejected",
  completed: "t-badge t-badge--accepted",
  cancelled: "t-badge t-badge--closed",
};

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const key = status ?? "not_started";
  return (
    <span className={STATUS_CLASSES[key] ?? "t-badge"}>
      {STATUS_LABELS[key] ?? key.replaceAll("_", " ")}
    </span>
  );
}

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="t-loading" role="status" aria-live="polite">
      <div className="t-spinner" aria-hidden="true" />
      <p className="t-empty-sub" style={{ margin: 0 }}>{label}</p>
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="t-error" role="alert">
      <div className="t-empty-title">{title}</div>
      {message ? <p className="t-error-sub" style={{ margin: 0 }}>{message}</p> : null}
      {onRetry ? (
        <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={onRetry}>
          Try again
        </button>
      ) : null}
    </div>
  );
}

export function EmptyState({
  title,
  sub,
  action,
}: {
  title: string;
  sub?: string;
  action?: ReactNode;
}) {
  return (
    <div className="t-empty">
      <div className="t-empty-title">{title}</div>
      {sub ? <p className="t-empty-sub" style={{ margin: 0 }}>{sub}</p> : null}
      {action}
    </div>
  );
}

export function SyncBadge({
  pending,
  online,
  syncing,
}: {
  pending: number;
  online: boolean;
  syncing: boolean;
}) {
  if (!online) {
    return <span className="t-sync t-sync--offline"><span className="t-dot" /> Offline{pending > 0 ? ` · ${pending} to sync` : ""}</span>;
  }
  if (syncing) {
    return <span className="t-sync t-sync--pending t-sync--syncing"><span className="t-dot" /> Syncing…</span>;
  }
  if (pending > 0) {
    return <span className="t-sync t-sync--pending"><span className="t-dot" /> {pending} change{pending === 1 ? "" : "s"} pending</span>;
  }
  return <span className="t-sync t-sync--ok"><span className="t-dot" /> All changes synced</span>;
}
