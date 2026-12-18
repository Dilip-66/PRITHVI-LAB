"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { catalogue } from "@/lib/equipment/equipment-api";
import type { CatalogueKit, EquipmentSubject } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

const SUBJECT_LABEL: Record<EquipmentSubject, string> = {
  physics: "Physics",
  chemistry: "Chemistry",
  mathematics: "Mathematics",
};

const CONDITION_TONE: Record<string, string> = {
  new: "var(--lime)",
  good: "#1f9d4d",
  fair: "#d97706",
  damaged: "#dc2626",
  unsafe: "#b91c1c",
};

export default function CataloguePage() {
  const [kits, setKits] = useState<CatalogueKit[] | null>(null);
  const [total, setTotal] = useState(0);
  const [subject, setSubject] = useState<"all" | EquipmentSubject>("all");
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    catalogue({
      subject: subject === "all" ? undefined : subject,
      search: search.trim() || undefined,
      page_size: 24,
    })
      .then((data) => {
        setKits(data.items);
        setTotal(data.total);
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the catalogue."));
  }, [subject, search]);

  useEffect(() => {
    const handle = window.setTimeout(load, 220);
    return () => window.clearTimeout(handle);
  }, [load]);

  return (
    <div className="t-content" style={{ maxWidth: 1180 }}>
      <div className="t-section-head" style={{ marginBottom: 6 }}>
        <div>
          <span className="subject-pill">Equipment catalogue</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 44px)", marginTop: 8 }}>
            BOOK THE <span className="accent">RIGHT KIT</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0", maxWidth: "62ch" }}>
            Every kit below is a physical asset at a partner hub — availability is computed from
            inspection status, condition, maintenance blocks and confirmed reservations. Demo records are marked.
          </p>
        </div>
      </div>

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

      <div className="t-field" style={{ marginBottom: 16, maxWidth: 460 }}>
        <label className="t-label" htmlFor="kit-search">Search kits</label>
        <input
          id="kit-search"
          className="t-input"
          placeholder="Pendulum, titration, electricity…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {error ? (
        <ErrorState title="Catalogue unavailable" message={error} onRetry={load} />
      ) : !kits ? (
        <LoadingState label="Fetching the catalogue…" />
      ) : kits.length === 0 ? (
        <EmptyState title="No kits match" sub="Try clearing the subject filter or a shorter search term." />
      ) : (
        <>
          <p className="t-help" style={{ margin: "0 0 12px" }}>{total} kit{total === 1 ? "" : "s"} in the network{subject !== "all" ? ` · ${SUBJECT_LABEL[subject]}` : ""}</p>
          <div className="catalogue-grid">
            {kits.map((kit) => (
              <article key={kit.kit_id} className="exp-card exp-card--live" aria-label={kit.name}>
                <div className="exp-card-top">
                  <span className="exp-icon" aria-hidden="true">
                    <KitMark subject={kit.subject as EquipmentSubject} />
                  </span>
                  <span className="exp-badge exp-badge--live" style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <span
                      aria-hidden="true"
                      style={{ width: 8, height: 8, borderRadius: "50%", background: kit.is_available ? "#1f9d4d" : "#c2410c", display: "inline-block" }}
                    />
                    {kit.is_available ? "Available" : "Unavailable"}
                  </span>
                </div>
                <span className="t-help" style={{ fontSize: 10.5, letterSpacing: "0.14em", textTransform: "uppercase" }}>
                  {SUBJECT_LABEL[kit.subject as EquipmentSubject]} · Grades {kit.grade_min ?? "—"}–{kit.grade_max ?? "—"} · {kit.kit_code}
                  {kit.is_demo ? " · DEMO" : ""}
                </span>
                <h2 className="exp-name" style={{ fontSize: 19 }}>{kit.name}</h2>
                <p className="exp-desc">{kit.description}</p>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
                  <span className="t-chip" style={{ fontSize: 10.5 }}>
                    <span aria-hidden="true" style={{ display: "inline-block", width: 8, height: 8, borderRadius: "50%", background: CONDITION_TONE[kit.condition] ?? "#888", marginRight: 5 }} />
                    {kit.condition.toUpperCase()}
                  </span>
                  <span className="t-chip" style={{ fontSize: 10.5 }}>{kit.inspection_status === "passed" ? "INSPECTION PASSED" : `INSPECTION ${kit.inspection_status.toUpperCase()}`}</span>
                  <span className="t-chip" style={{ fontSize: 10.5 }}>{kit.hub_name ?? "Hub"}</span>
                  {kit.missing_critical_count > 0 && (
                    <span className="t-chip" style={{ fontSize: 10.5, borderColor: "#dc2626", color: "#dc2626" }}>{kit.missing_critical_count} critical missing</span>
                  )}
                </div>
                <Link className="t-btn" href={`/school/equipment/kits/${kit.kit_id}`} style={{ alignSelf: "flex-start" }}>
                  View kit →
                </Link>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

function KitMark({ subject }: { subject: EquipmentSubject }) {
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
