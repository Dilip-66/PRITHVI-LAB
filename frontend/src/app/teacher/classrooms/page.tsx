"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { listClassrooms, ApiError, type ClassroomView } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function ClassroomsPage() {
  const [classrooms, setClassrooms] = useState<ClassroomView[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    listClassrooms()
      .then(setClassrooms)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load classrooms."));
  };

  useEffect(load, []);

  return (
    <div className="t-content">
      <div className="t-section-head" style={{ marginBottom: 18 }}>
        <div>
          <span className="subject-pill">Classrooms</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(30px, 4vw, 46px)", marginTop: 8 }}>
            MY <span className="accent">CLASSROOMS</span>
          </h1>
        </div>
        <Link className="t-btn" href="/teacher/classrooms/new">+ New classroom</Link>
      </div>

      {error ? (
        <ErrorState title="Could not load classrooms" message={error} onRetry={load} />
      ) : !classrooms ? (
        <LoadingState label="Loading classrooms…" />
      ) : classrooms.length === 0 ? (
        <EmptyState
          title="No classrooms yet"
          sub="Create your first classroom — it takes 20 seconds, and every investigation lives inside it."
          action={<Link className="t-btn" href="/teacher/classrooms/new">Create a classroom</Link>}
        />
      ) : (
        <div className="t-grid-3">
          {classrooms.map((classroom) => (
            <Link
              key={classroom.classroom_id}
              href={`/teacher/classrooms/${classroom.classroom_id}`}
              className="t-card"
              style={{ textDecoration: "none", color: "inherit" }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "center" }}>
                <span className="t-side-kicker" style={{ borderColor: "var(--ink)", color: "var(--ink)" }}>
                  Grade {classroom.grade_level}
                </span>
                <StatusBadge status={classroom.status} />
              </div>
              <h2 className="t-card-title">{classroom.name}</h2>
              <p className="t-card-sub" style={{ margin: 0 }}>{classroom.academic_year}</p>
              <div className="t-chip-row">
                <span className="t-chip">{classroom.session_count} investigation{classroom.session_count === 1 ? "" : "s"}</span>
                <span className="t-chip">{classroom.group_count} groups</span>
                <span className="t-chip">{classroom.active_group_count} active</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
