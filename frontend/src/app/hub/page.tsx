"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { hubOverview } from "@/lib/equipment/equipment-api";
import type { HubOverview } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function HubOverviewPage() {
  const [data, setData] = useState<HubOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    hubOverview()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the hub."));
  };

  useEffect(load, []);

  if (error) {
    return <div className="t-content"><ErrorState title="Hub unreachable" message={error} onRetry={load} /></div>;
  }
  if (!data) {
    return <div className="t-content"><LoadingState label="Opening hub operations…" /></div>;
  }

  const m = data.metrics;
  const metrics = [
    { label: "Total kits", value: m.total_kits },
    { label: "Available", value: m.available },
    { label: "Pending requests", value: m.pending_requests },
    { label: "Overdue returns", value: m.overdue_returns },
    { label: "Open exceptions", value: m.open_exceptions },
    { label: "Under inspection", value: m.inspection.failed ?? 0 },
  ];

  return (
    <div className="t-content" style={{ maxWidth: 1180 }}>
      {/* ── Header band ─────────────────────────────── */}
      <section
        aria-label="Hub operations overview"
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 22,
          padding: "clamp(18px, 3vw, 28px)", marginBottom: 20,
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 18, flexWrap: "wrap",
          boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
        }}
      >
        <div style={{ maxWidth: "56ch" }}>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            HUB OPERATIONS{data.hubs[0] ? ` · ${data.hubs.map((h) => h.hub_name).join(" · ")}` : ""}
          </span>
          <h1 style={{
            fontFamily: "var(--font-display)", fontWeight: 400,
            fontSize: "clamp(30px, 4.4vw, 48px)", margin: "10px 0 0", lineHeight: 0.95,
            color: "var(--cream)", textTransform: "uppercase",
          }}>
            RUNS THE<br /><span style={{ color: "var(--lime)" }}>KITS</span>
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "12px 0 0", fontSize: 13.5, lineHeight: 1.6 }}>
            Requests, preparation, dispatch, receipts, returns and inspections — for every physical kit in your hub. Demo records are marked.
          </p>
        </div>
        <Link href="/hub/requests" className="t-btn" style={{ background: "var(--lime)" }}>
          Review requests{m.pending_requests > 0 ? ` (${m.pending_requests})` : ""} →
        </Link>
      </section>

      {/* ── Metrics ─────────────────────────────────── */}
      <div className="t-kpi-grid" style={{ marginBottom: 22 }}>
        {metrics.map((k) => (
          <div key={k.label} className="t-kpi">
            <span className="t-kpi-value">{k.value}</span>
            <span className="t-kpi-label">{k.label}</span>
          </div>
        ))}
      </div>

      {/* ── Pending requests ─────────────────────────── */}
      <section className="t-section" aria-label="Pending booking requests" style={{ marginBottom: 20 }}>
        <div className="t-section-head">
          <h2 className="t-section-title">Awaiting your review</h2>
          <Link className="t-btn t-btn--ghost t-btn--sm" href="/hub/requests">All requests →</Link>
        </div>
        {data.pending_requests.length === 0 ? (
          <EmptyState
            title="Inbox zero"
            sub="No school is waiting on you right now. Kits will appear here as schools request them."
            action={<Link className="t-btn" href="/hub/inventory">Review inventory →</Link>}
          />
        ) : (
          <div className="t-table-wrap" style={{ marginTop: 12 }}>
            <table className="t-table">
              <thead>
                <tr><th>Reference</th><th>School</th><th>Kit</th><th>Dates</th><th></th></tr>
              </thead>
              <tbody>
                {data.pending_requests.map((booking) => (
                  <tr key={booking.booking_id}>
                    <td><strong>{booking.booking_reference}</strong></td>
                    <td>{booking.school_name}</td>
                    <td>{booking.kit_name}</td>
                    <td style={{ whiteSpace: "nowrap" }}>{booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"}</td>
                    <td><Link className="t-btn t-btn--ghost t-btn--sm" href={`/hub/requests/${booking.booking_id}`}>Review →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* ── Inventory health ─────────────────────────── */}
      <div className="t-grid-2">
        <section className="t-card" aria-label="Operational status">
          <span className="subject-pill">Operational status</span>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
            {Object.entries(m.operational).map(([key, value]) => (
              <div key={key} className="t-card" style={{ padding: "10px 14px", minWidth: 110, textAlign: "center" }}>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 30, lineHeight: 1 }}>{value}</div>
                <div className="t-help" style={{ fontSize: 10.5, textTransform: "uppercase", letterSpacing: "0.1em" }}>{key}</div>
              </div>
            ))}
          </div>
        </section>
        <section className="t-card" aria-label="Inspection health">
          <span className="subject-pill">Inspection status</span>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
            {Object.entries(m.inspection).map(([key, value]) => (
              <div key={key} className="t-card" style={{ padding: "10px 14px", minWidth: 110, textAlign: "center", borderColor: key === "failed" ? "#dc2626" : undefined }}>
                <div style={{ fontFamily: "var(--font-display)", fontSize: 30, lineHeight: 1, color: key === "failed" ? "#dc2626" : undefined }}>{value}</div>
                <div className="t-help" style={{ fontSize: 10.5, textTransform: "uppercase", letterSpacing: "0.1em" }}>{key}</div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
