"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { getGroupToken, getStudentToken, ApiError } from "@/lib/api";
import { studentResources } from "@/lib/student/student-api";
import type { StudentResource } from "@/lib/student/student-types";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

const TYPE_LABEL: Record<StudentResource["type"], string> = {
  note: "Note",
  formula_sheet: "Formula sheet",
  apparatus_guide: "Apparatus guide",
  safety: "Safety",
  video: "Video",
  document: "Document",
};

const SUBJECTS = ["all", "physics", "chemistry", "mathematics"] as const;

export default function StudentResourcesPage() {
  const router = useRouter();
  const [subject, setSubject] = useState<(typeof SUBJECTS)[number]>("all");
  const [search, setSearch] = useState("");
  const [resources, setResources] = useState<StudentResource[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    if (!getGroupToken() && !getStudentToken()) {
      router.replace("/student/login");
      return;
    }
    setError(null);
    studentResources({ subject: subject === "all" ? undefined : subject, search: search || undefined })
      .then(setResources)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load resources."));
  };

  useEffect(load, [subject]); // eslint-disable-line react-hooks/exhaustive-deps

  const filtered = (resources ?? []).filter((r) =>
    subject === "all" || r.subject === subject,
  );

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <div className="t-section-head" style={{ marginBottom: 12 }}>
        <div>
          <span className="subject-pill">Resources</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            LEARNING <span className="accent">LIBRARY</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>
            Theory notes, formula sheets and worked reports — curated for this investigation. Read first, then predict.
          </p>
        </div>
      </div>

      <div className="t-chip-row" role="group" aria-label="Filter by subject" style={{ margin: "10px 0 10px" }}>
        {SUBJECTS.map((key) => (
          <button
            key={key}
            type="button"
            className={`t-chip${subject === key ? " t-chip--lime" : ""}`}
            aria-pressed={subject === key}
            onClick={() => setSubject(key)}
          >
            {key === "all" ? "All subjects" : key[0].toUpperCase() + key.slice(1)}
          </button>
        ))}
      </div>

      <div className="t-field" style={{ maxWidth: 420, marginBottom: 16 }}>
        <label className="t-label" htmlFor="resource-search">Search resources</label>
        <input
          id="resource-search"
          className="t-input"
          placeholder="Formula, safety, calorimetry…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          onBlur={load}
          onKeyDown={(e) => e.key === "Enter" && load()}
        />
      </div>

      {error ? (
        <ErrorState title="Library unavailable" message={error} onRetry={load} />
      ) : !resources ? (
        <LoadingState label="Gathering resources…" />
      ) : filtered.length === 0 ? (
        <EmptyState title="Nothing here yet" sub="Resources for this investigation are on the way from your teacher." />
      ) : (
        <div className="t-grid-3">
          {filtered.map((r) => (
            <a
              key={r.id}
              href={r.href}
              target={r.href.startsWith("http") || r.href.startsWith("/") ? "_self" : "_blank"}
              rel="noreferrer"
              className="t-card"
              style={{ textDecoration: "none", color: "inherit" }}
            >
              <span className="t-chip" style={{ alignSelf: "flex-start" }}>{TYPE_LABEL[r.type]}</span>
              <h3 className="t-card-title" style={{ fontSize: 16 }}>{r.title}</h3>
              <p className="t-card-sub" style={{ margin: 0 }}>{r.description}</p>
              <span className="t-help" style={{ marginTop: "auto" }}>{r.subject.toUpperCase()} · Grade {r.grade}</span>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
