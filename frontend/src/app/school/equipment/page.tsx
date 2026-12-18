"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { schoolOverview } from "@/lib/equipment/equipment-api";
import type { SchoolOverview } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function SchoolEquipmentOverviewPage() {
  const [data, setData] = useState<SchoolOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    schoolOverview()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the equipment network."));
  };

  useEffect(load, []);

  if (error) {
    return (
      <div className="t-content">
        <ErrorState title="Equipment network unavailable" message={error} onRetry={load} />
      </div>
    );
  }

  if (!data) {
    return <div className="t-content"><LoadingState label="Opening your equipment network…" /></div>;
  }

  const m = data.metrics;
  const metrics = [
    { label: "Active bookings", value: m.active_bookings },
    { label: "Awaiting confirmation", value: m.awaiting_confirmation },
    { label: "In transit", value: m.in_transit },
    { label: "Due for return", value: m.due_for_return },
    { label: "Overdue", value: m.overdue },
    { label: "Open issues", value: m.open_exceptions },
  ];

  return (
    <div className="t-content" style={{ maxWidth: 1180 }}>
      {/* ── Header band ─────────────────────────────── */}
      <section
        aria-label="School equipment overview"
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 22,
          padding: "clamp(18px, 3vw, 28px)", marginBottom: 20,
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 18, flexWrap: "wrap",
          boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
        }}
      >
        <div style={{ maxWidth: "58ch" }}>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            SCHOOL EQUIPMENT NETWORK · DEMO DATA
          </span>
          <h1 style={{
            fontFamily: "var(--font-display)", fontWeight: 400,
            fontSize: "clamp(30px, 4.6vw, 52px)", margin: "10px 0 0", lineHeight: 0.95,
            color: "var(--cream)", textTransform: "uppercase",
          }}>
            BOOK THE <span style={{ color: "var(--lime)" }}>KITS</span><br />YOU NEED
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "12px 0 0", fontSize: 13.5, lineHeight: 1.6 }}>
            Browse the hub catalogue, check live availability, request a booking and track
            preparation, dispatch, receipt, return and inspection — every step recorded.
          </p>
        </div>
        <Link href="/school/equipment/catalogue" className="t-btn" style={{ background: "var(--lime)" }}>
          Browse the catalogue →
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

      <div className="t-grid-2">
        {/* ── Current bookings ──────────────────────── */}
        <section className="t-card" aria-label="Current bookings">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
            <span className="subject-pill">Current bookings</span>
            <Link href="/school/equipment/bookings" className="t-btn t-btn--ghost t-btn--sm">All bookings →</Link>
          </div>
          {data.current_bookings.length === 0 ? (
            <div style={{ marginTop: 14 }}>
              <EmptyState
                title="No active bookings"
                sub="When a kit is approved for you, it shows here with its dispatch and return status."
                action={<Link className="t-btn" href="/school/equipment/catalogue">Request a kit →</Link>}
              />
            </div>
          ) : (
            <ul style={{ listStyle: "none", margin: "12px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 10 }}>
              {data.current_bookings.map((booking) => (
                <li key={booking.booking_id}>
                  <Link
                    href={`/school/equipment/bookings/${booking.booking_id}`}
                    style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, padding: "12px 14px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 14, background: "#fff", textDecoration: "none", color: "inherit" }}
                  >
                    <span style={{ minWidth: 0 }}>
                      <span style={{ fontWeight: 800, fontSize: 14 }}>{booking.kit_name}</span>
                      <span className="t-help" style={{ display: "block", fontSize: 11 }}>{booking.booking_reference} · {booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"}{booking.is_overdue ? " · OVERDUE" : ""}</span>
                    </span>
                    <StatusBadge status={booking.status} />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        {/* ── Recommended kits ─────────────────────── */}
        <section className="t-card" aria-label="Recommended kits">
          <span className="subject-pill">Recommended for your experiments</span>
          {data.recommended_kits.length === 0 ? (
            <p className="t-help" style={{ margin: "12px 0 0" }}>No kit recommendations yet — the hub catalogue will populate as kits are published.</p>
          ) : (
            <ul style={{ listStyle: "none", margin: "12px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 10 }}>
              {data.recommended_kits.map((kit) => (
                <li key={kit.kit_id}>
                  <Link
                    href={`/school/equipment/kits/${kit.kit_id}`}
                    style={{ display: "flex", alignItems: "center", gap: 12, padding: "11px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 12, background: "#fff", textDecoration: "none", color: "inherit" }}
                  >
                    <span
                      aria-hidden="true"
                      title={kit.is_available ? "Available now" : "Not currently available"}
                      style={{ width: 12, height: 12, borderRadius: "50%", background: kit.is_available ? "#1f9d4d" : "#c2410c", flex: "0 0 auto", boxShadow: "0 0 0 3px rgba(22,22,22,0.08)" }}
                    />
                    <span style={{ minWidth: 0 }}>
                      <span style={{ fontWeight: 800, fontSize: 13.5 }}>{kit.name}</span>
                      <span className="t-help" style={{ display: "block", fontSize: 11 }}>{kit.kit_code} · {kit.hub_name}{kit.supported_experiments.length ? ` · ${kit.supported_experiments.join(", ")}` : ""}</span>
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {/* ── Recent activity ─────────────────────────── */}
      <section className="t-section" style={{ marginTop: 20 }} aria-label="Recent booking activity">
        <div className="t-section-head">
          <h2 className="t-section-title">Recent activity</h2>
        </div>
        {data.recent_bookings.length === 0 ? (
          <EmptyState title="No history yet" sub="Your bookings and their full lifecycle will appear here as the hub processes them." />
        ) : (
          <div className="t-table-wrap">
            <table className="t-table">
              <thead>
                <tr><th>Reference</th><th>Kit</th><th>Status</th><th>Updated</th><th></th></tr>
              </thead>
              <tbody>
                {data.recent_bookings.map((booking) => (
                  <tr key={booking.booking_id}>
                    <td><strong>{booking.booking_reference}</strong></td>
                    <td>{booking.kit_name}</td>
                    <td><StatusBadge status={booking.status} /></td>
                    <td style={{ whiteSpace: "nowrap" }}>{booking.updated_at ? new Date(booking.updated_at).toLocaleString() : "—"}</td>
                    <td><Link className="t-btn t-btn--ghost t-btn--sm" href={`/school/equipment/bookings/${booking.booking_id}`}>Open →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
