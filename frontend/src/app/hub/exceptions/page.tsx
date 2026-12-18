"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { listExceptions, resolveException } from "@/lib/equipment/equipment-api";
import type { EquipmentException } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState } from "@/components/common/States";

const SEVERITY_TONE: Record<string, string> = {
  critical: "#b91c1c",
  high: "#dc2626",
  medium: "#d97706",
  low: "#1f9d4d",
};

export default function HubExceptionsPage() {
  const [exceptions, setExceptions] = useState<EquipmentException[] | null>(null);
  const [filter, setFilter] = useState<"open" | "resolved" | "all">("open");
  const [error, setError] = useState<string | null>(null);
  const [resolvingId, setResolvingId] = useState<string | null>(null);
  const [resolution, setResolution] = useState("");
  const [busy, setBusy] = useState(false);

  const load = (status: "open" | "resolved" | "all") => {
    setError(null);
    listExceptions(status === "all" ? undefined : status)
      .then(setExceptions)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load exceptions."));
  };

  useEffect(() => {
    load(filter);
  }, [filter]);

  const resolve = async (id: string) => {
    if (resolution.trim().length < 4) return;
    setBusy(true);
    try {
      await resolveException(id, resolution.trim());
      setResolvingId(null);
      setResolution("");
      load(filter);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not resolve the exception.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !exceptions) {
    return <div className="t-content"><ErrorState title="Exceptions unavailable" message={error} onRetry={() => load(filter)} /></div>;
  }
  if (!exceptions) {
    return <div className="t-content"><LoadingState label="Loading exceptions…" /></div>;
  }

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <div className="t-section-head" style={{ marginBottom: 14 }}>
        <div>
          <span className="subject-pill">Exception management</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            WHEN IT <span className="accent">BREAKS</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>Damage, missing components, late returns, delivery delays — every incident tracked until it is cleared.</p>
        </div>
      </div>

      <div className="t-chip-row" role="group" aria-label="Filter exceptions" style={{ marginBottom: 14 }}>
        {(["open", "resolved", "all"] as const).map((key) => (
          <button key={key} type="button" className={`t-chip${filter === key ? " t-chip--lime" : ""}`} aria-pressed={filter === key} onClick={() => setFilter(key)}>
            {key[0].toUpperCase() + key.slice(1)}
          </button>
        ))}
      </div>

      {error ? <div className="t-error" role="alert" style={{ padding: "10px 14px", marginBottom: 14 }}><p className="t-error-sub" style={{ margin: 0 }}>{error}</p></div> : null}

      {exceptions.length === 0 ? (
        <EmptyState
          title={filter === "open" ? "Nothing needs you right now" : "No exceptions in this view"}
          sub="Failed inspections, reported damage and overdue returns land here automatically."
          action={<Link className="t-btn" href="/hub/inventory">Review inventory →</Link>}
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {exceptions.map((exception) => (
            <article key={exception.exception_id} className="t-card" style={{ borderLeft: `6px solid ${SEVERITY_TONE[exception.severity]}` }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12, flexWrap: "wrap", alignItems: "flex-start" }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                    <span className="t-chip" style={{ borderColor: SEVERITY_TONE[exception.severity], color: SEVERITY_TONE[exception.severity], fontSize: 10.5 }}>{exception.severity.toUpperCase()}</span>
                    <strong style={{ fontSize: 13.5 }}>{exception.exception_type.replaceAll("_", " ")}</strong>
                    <span className="t-help" style={{ fontSize: 11 }}>{exception.status.toUpperCase()}</span>
                  </div>
                  <p style={{ margin: "8px 0 0", fontSize: 13.5 }}>{exception.description}</p>
                  <p className="t-help" style={{ margin: "6px 0 0", fontSize: 11 }}>
                    {exception.kit_code ? `Kit ${exception.kit_code} · ` : ""}{exception.reporter_name ? `reported by ${exception.reporter_name} · ` : ""}{exception.created_at ? new Date(exception.created_at).toLocaleString() : ""}
                  </p>
                  {exception.resolution ? <p className="t-help" style={{ margin: "6px 0 0", fontStyle: "italic" }}>Resolution: {exception.resolution}</p> : null}
                </div>
                {exception.status !== "resolved" ? (
                  <button type="button" className="t-btn t-btn--sm" onClick={() => setResolvingId(resolvingId === exception.exception_id ? null : exception.exception_id)}>
                    {resolvingId === exception.exception_id ? "Close" : "Resolve"}
                  </button>
                ) : null}
              </div>
              {resolvingId === exception.exception_id ? (
                <div style={{ display: "flex", gap: 8, marginTop: 12, alignItems: "center", flexWrap: "wrap" }}>
                  <input
                    className="t-input"
                    style={{ flex: "1 1 260px" }}
                    placeholder="Replacement ordered; kit back in service next week…"
                    value={resolution}
                    onChange={(e) => setResolution(e.target.value)}
                    minLength={4}
                    autoFocus
                  />
                  <button type="button" className="t-btn t-btn--sm" disabled={busy || resolution.trim().length < 4} onClick={() => resolve(exception.exception_id)}>
                    {busy ? "Saving…" : "Mark resolved"}
                  </button>
                </div>
              ) : null}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
