"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, ApiError } from "@/lib/api";
import { studentExperiments } from "@/lib/student/student-api";
import type { StudentExperiment, Subject } from "@/lib/student/student-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const SUBJECT_LABEL: Record<Subject, string> = {
  physics: "Physics",
  chemistry: "Chemistry",
  mathematics: "Mathematics",
};

const STATUS_FILTERS = [
  { key: "all", label: "All" },
  { key: "assigned", label: "Assigned" },
  { key: "in_progress", label: "In progress" },
  { key: "completed", label: "Completed" },
  { key: "available", label: "Explore" },
] as const;

export default function StudentExperimentsPage() {
  const router = useRouter();
  const [experiments, setExperiments] = useState<StudentExperiment[] | null>(null);
  const [subject, setSubject] = useState<"all" | Subject>("all");
  const [status, setStatus] = useState<(typeof STATUS_FILTERS)[number]["key"]>("all");
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    setError(null);
    studentExperiments()
      .then(setExperiments)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load experiments."));
  };

  useEffect(load, [router]);

  const visible = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return (experiments ?? []).filter((item) => {
      if (subject !== "all" && item.subject !== subject) return false;
      if (status !== "all") {
        if (status === "available") {
          if (item.is_assigned) return false;
          if (item.status === "completed") return false;
        } else if (item.status !== status) {
          return false;
        }
      }
      if (needle) {
        const hay = `${item.title} ${item.description} ${item.topic} ${item.subject}`.toLowerCase();
        if (!hay.includes(needle)) return false;
      }
      return true;
    });
  }, [experiments, subject, status, search]);

  return (
    <div className="t-content" style={{ maxWidth: 1180 }}>
      <div className="t-section-head" style={{ marginBottom: 6 }}>
        <div>
          <span className="subject-pill">Experiment library</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 44px)", marginTop: 8 }}>
            PICK AN <span className="accent">EXPERIMENT</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0", maxWidth: "60ch" }}>
            Every card is wired to the PRITHVI LAB scientific engine — theory, simulation and
            physical evidence, always separate. Assigned work lights up; exploration needs no login.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="t-chip-row" role="group" aria-label="Filter by subject" style={{ margin: "16px 0 10px" }}>
        {(["all", "physics", "chemistry", "mathematics"] as const).map((key) => (
          <button
            key={key}
            type="button"
            className={`t-chip${subject === key ? " t-chip--lime" : ""}`}
            aria-pressed={subject === key}
            onClick={() => setSubject(key)}
          >
            {key === "all" ? "All subjects" : SUBJECT_LABEL[key]}
          </button>
        ))}
      </div>

      <div className="t-chip-row" role="group" aria-label="Filter by status" style={{ marginBottom: 10 }}>
        {STATUS_FILTERS.map((item) => (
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
      </div>

      <div className="t-field" style={{ marginBottom: 16, maxWidth: 420 }}>
        <label className="t-label" htmlFor="experiment-search">Search experiments</label>
        <input
          id="experiment-search"
          className="t-input"
          placeholder="Pendulum, calorimetry, bisection…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {error ? (
        <ErrorState title="Library unavailable" message={error} onRetry={load} />
      ) : !experiments ? (
        <LoadingState label="Fetching the experiment library…" />
      ) : visible.length === 0 ? (
        <EmptyState title="Nothing matches" sub="Try clearing a filter — not every lab is built for every grade yet." />
      ) : (
        <div className="catalogue-grid">
          {visible.map((experiment) => (
            <article
              key={experiment.id}
              className={`exp-card ${experiment.status === "coming_soon" ? "exp-card--soon" : "exp-card--live"}`}
              aria-label={experiment.title}
            >
              <div className="exp-card-top">
                <span className="exp-icon" aria-hidden="true">
                  <ExperimentMark subject={experiment.subject} />
                </span>
                <span className={`exp-badge ${experiment.is_assigned ? "exp-badge--live" : "exp-badge--soon"}`}>
                  {experiment.is_assigned ? "Assigned" : experiment.status === "coming_soon" ? "In development" : "Live"}
                </span>
              </div>
              <span className="t-help" style={{ fontSize: 10.5, letterSpacing: "0.14em", textTransform: "uppercase" }}>
                {SUBJECT_LABEL[experiment.subject]} · Grades {experiment.grade}+ · {experiment.topic} · {experiment.duration_minutes} min
              </span>
              <h2 className="exp-name" style={{ fontSize: 20 }}>{experiment.title}</h2>
              <p className="exp-desc">{experiment.description}</p>
              {experiment.is_assigned && (
                <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 2 }}>
                  <div role="progressbar" aria-valuenow={experiment.progress_percent} aria-valuemin={0} aria-valuemax={100}
                    aria-label="Assignment progress"
                    style={{ flex: 1, height: 8, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}>
                    <div style={{ width: `${experiment.progress_percent}%`, height: "100%", background: "var(--lime)" }} />
                  </div>
                  <span className="t-help" style={{ fontSize: 11 }}>{experiment.progress_percent}%</span>
                </div>
              )}
              {experiment.status === "coming_soon" ? (
                <div className="exp-foot"><span style={{ color: "rgba(22,22,22,0.5)" }}>Coming soon</span></div>
              ) : (
                <Link className="t-btn" href={`/student/experiments/${experiment.id}`} style={{ alignSelf: "flex-start" }}>
                  {experiment.is_assigned ? "Continue →" : "Open lab →"}
                </Link>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

function ExperimentMark({ subject }: { subject: Subject }) {
  const common = { width: 26, height: 26, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.7, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  switch (subject) {
    case "physics":
      return <svg {...common}><path d="M12 3v9" /><circle cx="12" cy="16" r="4.5" /><path d="M5 21h14" /></svg>;
    case "chemistry":
      return <svg {...common}><path d="M10 3h4M11 3v6.3L6.8 17a2.4 2.4 0 0 0 2.2 3h6a2.4 2.4 0 0 0 2.2-3L13 9.3V3" /><path d="M8.5 15h7" /></svg>;
    case "mathematics":
      return <svg {...common}><path d="M4 4v16h16" /><path d="M8 15l4-5 4 3 5-7" /></svg>;
  }
}
