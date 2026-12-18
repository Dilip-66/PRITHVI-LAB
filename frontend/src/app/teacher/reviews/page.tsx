"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  getReviewQueue,
  ApiError,
  type ReviewQueueItem,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

function ReviewQueue() {
  const searchParams = useSearchParams();
  const sessionId = searchParams.get("session") ?? undefined;
  const [status, setStatus] = useState<"all" | "pending" | "reviewed">("all");
  const [items, setItems] = useState<ReviewQueueItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    getReviewQueue({ sessionId, reviewStatus: status === "all" ? undefined : status })
      .then(setItems)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the review queue."));
  }, [sessionId, status]);

  useEffect(() => { load(); }, [load]);

  if (error) {
    return <ErrorState title="Review queue unavailable" message={error} onRetry={load} />;
  }

  if (!items) {
    return <LoadingState label="Loading submissions…" />;
  }

  const pendingCount = items.filter((item) => item.attempt_status === "submitted").length;

  return (
    <>
      <div className="t-chip-row" style={{ margin: "14px 0 16px" }} role="group" aria-label="Filter submissions">
        {([
          { key: "all", label: "All" },
          { key: "pending", label: "Pending review" },
          { key: "reviewed", label: "Reviewed" },
        ] as const).map((item) => (
          <button
            key={item.key}
            type="button"
            className={`t-chip${status === item.key ? " t-chip--lime" : ""}`}
            aria-pressed={status === item.key}
            onClick={() => setStatus(item.key)}
          >
            {item.label}
          </button>
        ))}
        {sessionId ? <span className="t-chip">Filtered to one investigation</span> : null}
      </div>

      {items.length === 0 ? (
        <EmptyState
          title="Nothing in the queue"
          sub={sessionId ? "No submissions in this investigation yet." : "When groups submit their investigations, they land here for your review."}
          action={!sessionId ? <Link className="t-btn" href="/teacher/investigations">Go to investigations</Link> : undefined}
        />
      ) : (
        <>
          <p className="t-help" style={{ marginBottom: 12 }}>{pendingCount} pending · {items.length} total</p>
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr><th>Group</th><th>Investigation</th><th>Classroom</th><th>Submitted</th><th>Revision</th><th>Status</th><th></th></tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.experiment_id}>
                    <td><strong>{item.group_name}</strong></td>
                    <td>{item.session_title}</td>
                    <td>{item.classroom_name ?? "—"}</td>
                    <td>{item.submitted_at ? new Date(item.submitted_at).toLocaleString() : "—"}</td>
                    <td>{item.revision_number}</td>
                    <td>{item.latest_decision ? <StatusBadge status={item.latest_decision} /> : <StatusBadge status="submitted" />}</td>
                    <td><Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/reviews/${item.experiment_id}`}>Review →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}

export default function ReviewsPage() {
  return (
    <div className="t-content">
      <span className="subject-pill">Submissions</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
        THE <span className="accent">REVIEW</span> QUEUE
      </h1>
      <p className="t-help" style={{ margin: "6px 0 0" }}>Every submission, pinned to the exact revision you review.</p>
      <Suspense fallback={<LoadingState label="Loading submissions…" />}>
        <ReviewQueue />
      </Suspense>
    </div>
  );
}
