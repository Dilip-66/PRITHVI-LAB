"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  getTeacherOverview,
  ApiError,
  type TeacherOverviewView,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function TeacherDashboard() {
  const [data, setData] = useState<TeacherOverviewView | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    getTeacherOverview()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the dashboard."));
  };

  useEffect(load, []);

  if (error) {
    return (
      <div className="t-content">
        <ErrorState title="Dashboard unavailable" message={error} onRetry={load} />
      </div>
    );
  }

  if (!data) {
    return <div className="t-content"><LoadingState label="Loading your classroom data…" /></div>;
  }

  const kpis = [
    { label: "Active investigations", value: data.active_investigations, href: "/teacher/investigations", sub: "Sessions in progress" },
    { label: "Classrooms", value: data.total_classrooms, href: "/teacher/classrooms", sub: "You own" },
    { label: "Groups", value: data.total_groups, href: "/teacher/investigations", sub: "Across your sessions" },
    { label: "Pending reviews", value: data.pending_reviews, href: "/teacher/reviews", sub: "Awaiting your decision" },
    { label: "Reviewed", value: data.reviewed_submissions, href: "/teacher/reviews", sub: "Attempts you accepted or closed" },
    { label: "Completed", value: data.completed_investigations, href: "/teacher/investigations", sub: "Closed investigations" },
  ];

  return (
    <div className="t-content">
      <div className="t-section-head" style={{ marginBottom: 18 }}>
        <div>
          <span className="subject-pill">Teacher Overview</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
            NAMASTE, <span className="accent">{data.teacher_name.toUpperCase().split(" ")[0]}</span>
          </h1>
          <p className="t-help" style={{ margin: "6px 0 0" }}>
            Everything below is live from your backend — no demo numbers.
          </p>
        </div>
        <Link className="t-btn" href="/teacher/investigations/new">+ New investigation</Link>
        <Link className="t-btn t-btn--ghost" href="/teacher/invitations">Invite teacher</Link>
      </div>

      <div className="t-kpi-grid">
        {kpis.map((kpi) => (
          <Link key={kpi.label} href={kpi.href} className="t-kpi">
            <span className="t-kpi-value">{kpi.value}</span>
            <span className="t-kpi-label">{kpi.label}</span>
            <span className="t-kpi-sub">{kpi.sub}</span>
          </Link>
        ))}
      </div>

      <div className="t-grid-2">
        {/* Recent investigations */}
        <section className="t-section" aria-labelledby="recent-investigations">
          <div className="t-section-head">
            <h2 id="recent-investigations" className="t-section-title">Recent investigations</h2>
            <Link className="t-btn t-btn--ghost t-btn--sm" href="/teacher/investigations">View all →</Link>
          </div>

          {data.recent_investigations.length === 0 ? (
            <EmptyState
              title="No investigations yet"
              sub="Create your first investigation: pick a classroom, choose the Simple Pendulum, add your groups and start."
              action={<Link className="t-btn" href="/teacher/investigations/new">Create your first investigation</Link>}
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {data.recent_investigations.map((item) => (
                <Link
                  key={item.session_id}
                  href={`/teacher/investigations/${item.session_id}`}
                  className="t-card"
                  style={{ textDecoration: "none", color: "inherit" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "flex-start", flexWrap: "wrap" }}>
                    <div>
                      <div className="t-card-title" style={{ fontSize: 17 }}>{item.title}</div>
                      <div className="t-card-sub">
                        {item.classroom_name ?? "No classroom"} · {item.group_count} group{item.group_count === 1 ? "" : "s"}
                      </div>
                    </div>
                    <StatusBadge status={item.status} />
                  </div>
                  <div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 4 }}>
                      <span className="t-help">{item.submitted_count}/{item.group_count} submitted</span>
                      <span className="t-help">{item.completion_percent}%</span>
                    </div>
                    <div
                      role="progressbar"
                      aria-valuenow={item.completion_percent}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-label="Submission progress"
                      style={{ height: 10, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}
                    >
                      <div style={{ width: `${item.completion_percent}%`, height: "100%", background: "var(--lime)", borderRight: "1.5px solid var(--ink)" }} />
                    </div>
                  </div>
                  <div className="t-card-sub">
                    <StatusBadge status={item.access_mode} />
                    {item.pending_review_count > 0 ? (
                      <span style={{ marginLeft: 8, color: "#7c2d12", fontWeight: 700 }}>
                        {item.pending_review_count} awaiting review
                      </span>
                    ) : null}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Pending review */}
        <section className="t-section" aria-labelledby="pending-review">
          <div className="t-section-head">
            <h2 id="pending-review" className="t-section-title">Pending review</h2>
            <Link className="t-btn t-btn--ghost t-btn--sm" href="/teacher/reviews">Review queue →</Link>
          </div>

          {data.pending_review_items.length === 0 ? (
            <EmptyState
              title="Nothing awaiting review"
              sub="When a group submits its investigation, it appears here for your validation."
            />
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              {data.pending_review_items.map((item) => (
                <Link
                  key={item.experiment_id}
                  href={`/teacher/reviews/${item.experiment_id}`}
                  className="t-card"
                  style={{ textDecoration: "none", color: "inherit" }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
                    <div>
                      <div className="t-card-title" style={{ fontSize: 16 }}>{item.group_name}</div>
                      <div className="t-card-sub">
                        {item.session_title}{item.classroom_name ? ` · ${item.classroom_name}` : ""}
                      </div>
                    </div>
                    <span className="t-badge t-badge--pending"><span className="t-dot" /> Review</span>
                  </div>
                  <div className="t-card-sub">
                    Submitted {item.submitted_at ? new Date(item.submitted_at).toLocaleString() : "—"} · revision {item.revision_number}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
