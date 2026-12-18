"use client";

import { use, useEffect, useState } from "react";
import Link from "next/link";
import {
  getReviewQueue,
  ApiError,
  type ReviewQueueItem,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function SessionReviewPage({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = use(params);
  const [items, setItems] = useState<ReviewQueueItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    getReviewQueue({ sessionId })
      .then(setItems)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load submissions."));
  };

  useEffect(load, [sessionId]);

  if (error) {
    return <div className="t-content"><ErrorState title="Submissions unavailable" message={error} onRetry={load} /></div>;
  }

  if (!items) {
    return <div className="t-content"><LoadingState label="Gathering submissions…" /></div>;
  }

  const pending = items.filter((item) => item.attempt_status === "submitted");
  const reviewed = items.filter((item) => item.attempt_status === "reviewed");

  return (
    <div className="t-content">
      <Link href={`/teacher/investigations/${sessionId}`} className="t-help" style={{ textDecoration: "none" }}>← Back to the investigation</Link>
      <span className="subject-pill" style={{ marginTop: 14 }}>Review · this investigation</span>
      <h1 className="subject-title" style={{ fontSize: "clamp(28px, 3.6vw, 40px)", marginTop: 8 }}>
        SUBMITTED <span className="accent">WORK</span>
      </h1>
      <p className="t-help" style={{ marginTop: 8 }}>
        {pending.length} awaiting your decision · {reviewed.length} already reviewed.
      </p>

      {items.length === 0 ? (
        <EmptyState
          title="No submissions yet"
          sub="Groups appear here as soon as they submit their investigation."
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 16 }}>
          {items.map((item) => (
            <Link
              key={item.experiment_id}
              href={`/teacher/reviews/${item.experiment_id}`}
              className="t-card"
              style={{ textDecoration: "none", color: "inherit", flexDirection: "row", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}
            >
              <div>
                <div className="t-card-title" style={{ fontSize: 16 }}>{item.group_name}</div>
                <div className="t-card-sub">
                  Revision {item.revision_number} · submitted {item.submitted_at ? new Date(item.submitted_at).toLocaleString() : "—"}
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                {item.latest_decision ? <StatusBadge status={item.latest_decision} /> : <StatusBadge status="submitted" />}
                <span className="t-btn t-btn--ghost t-btn--sm">Open evidence →</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
