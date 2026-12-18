"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  listInvestigationSessions,
  ApiError,
  type InvestigationSessionView,
} from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "draft", label: "Draft" },
  { key: "active", label: "Active" },
  { key: "paused", label: "Paused" },
  { key: "closed", label: "Closed" },
] as const;

export default function InvestigationsPage() {
  const [sessions, setSessions] = useState<InvestigationSessionView[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<string>("all");

  const load = () => {
    setError(null);
    listInvestigationSessions()
      .then(setSessions)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load investigations."));
  };

  useEffect(load, []);

  const visible = (sessions ?? []).filter((session) => filter === "all" || session.status === filter);

  return (
    <div className="t-content">
      <div className="t-section-head" style={{ marginBottom: 18 }}>
        <div>
          <span className="subject-pill">Investigations</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
            EVERY <span className="accent">INVESTIGATION</span>
          </h1>
        </div>
        <Link className="t-btn" href="/teacher/investigations/new">+ New investigation</Link>
      </div>

      <div className="t-chip-row" style={{ marginBottom: 16 }} role="group" aria-label="Filter by status">
        {FILTERS.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`t-chip${filter === item.key ? " t-chip--lime" : ""}`}
            style={{ cursor: "pointer", border: filter === item.key ? "1.5px solid var(--ink)" : undefined, background: undefined }}
            aria-pressed={filter === item.key}
            onClick={() => setFilter(item.key)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error ? (
        <ErrorState title="Could not load investigations" message={error} onRetry={load} />
      ) : !sessions ? (
        <LoadingState label="Loading investigations…" />
      ) : visible.length === 0 ? (
        <EmptyState
          title={filter === "all" ? "No investigations yet" : `No ${filter} investigations`}
          sub="Create one from the Simple Pendulum — your class can start within minutes."
          action={<Link className="t-btn" href="/teacher/investigations/new">Create an investigation</Link>}
        />
      ) : (
        <div className="t-table-wrap">
          <table className="t-table">
            <thead>
              <tr>
                <th>Investigation</th>
                <th>Classroom</th>
                <th>Mode</th>
                <th>Status</th>
                <th>Groups</th>
                <th>Submitted</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {visible.map((session) => (
                <tr key={session.session_id}>
                  <td>
                    <Link href={`/teacher/investigations/${session.session_id}`} style={{ color: "inherit", fontWeight: 700, textDecoration: "none" }}>
                      {session.title}
                    </Link>
                    <div className="t-help">{session.experiment_key} · v{session.experiment_version}</div>
                  </td>
                  <td>{session.classroom_name ?? "—"}</td>
                  <td><StatusBadge status={session.access_mode} /></td>
                  <td><StatusBadge status={session.status} /></td>
                  <td>{session.group_count}</td>
                  <td>{session.submitted_count}/{session.group_count}</td>
                  <td>
                    <Link className="t-btn t-btn--ghost t-btn--sm" href={`/teacher/investigations/${session.session_id}`}>
                      Open →
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
