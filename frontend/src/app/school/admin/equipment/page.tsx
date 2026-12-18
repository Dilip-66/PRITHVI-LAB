"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { adminAddLocation, adminOverview } from "@/lib/equipment/equipment-api";
import type { AdminOverview } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function SchoolAdminEquipmentPage() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [locationOpen, setLocationOpen] = useState(false);
  const [label, setLabel] = useState("");
  const [address, setAddress] = useState("");
  const [isDefault, setIsDefault] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    adminOverview()
      .then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the admin overview."));
  }, []);

  useEffect(load, [load]);

  const addLocation = async (event: React.FormEvent) => {
    event.preventDefault();
    if (label.trim().length < 2) return;
    setBusy(true);
    setError(null);
    try {
      await adminAddLocation({ label: label.trim(), address: address.trim() ? { line1: address.trim() } : {}, is_default: isDefault });
      setLabel("");
      setAddress("");
      setIsDefault(false);
      setLocationOpen(false);
      load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add the location.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !data) {
    return <div className="t-content"><ErrorState title="Admin access unavailable" message={error} onRetry={load} /></div>;
  }
  if (!data) {
    return <div className="t-content"><LoadingState label="Opening the admin workspace…" /></div>;
  }

  const statuses = Object.entries(data.utilisation.by_status).sort((a, b) => b[1] - a[1]);

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <div className="t-section-head" style={{ marginBottom: 14 }}>
        <div>
          <span className="subject-pill">School administrator</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            MANAGE THE <span className="accent">SCHOOL SIDE</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>Authorised staff, delivery locations and booking utilisation for {data.school_name}.</p>
        </div>
      </div>

      {error ? <div className="t-error" role="alert" style={{ padding: "10px 14px", marginBottom: 14 }}><p className="t-error-sub" style={{ margin: 0 }}>{error}</p></div> : null}

      <div className="t-grid-2" style={{ alignItems: "start" }}>
        {/* ── Staff ─────────────────────────────── */}
        <section className="t-card" aria-label="Authorised staff">
          <div className="t-label">Authorised school staff</div>
          <ul style={{ listStyle: "none", margin: "10px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
            {data.staff.map((member) => (
              <li key={member.membership_id} style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 12, background: "#fff" }}>
                <span aria-hidden="true" style={{ width: 36, height: 36, borderRadius: "50%", background: member.role === "admin" ? "var(--lime)" : "var(--cream)", border: "1.5px solid var(--ink)", display: "grid", placeItems: "center", fontSize: 12, fontWeight: 800 }}>
                  {(member.display_name ?? "?").slice(0, 2).toUpperCase()}
                </span>
                <span style={{ minWidth: 0 }}>
                  <strong style={{ fontSize: 13.5 }}>{member.display_name ?? "Unknown"}</strong>
                  <span className="t-help" style={{ display: "block", fontSize: 11 }}>{member.role === "admin" ? "Administrator" : "Teacher"} · since {member.created_at ? new Date(member.created_at).toLocaleDateString() : "—"}</span>
                </span>
                <span className="t-chip t-chip--lime" style={{ marginLeft: "auto", fontSize: 10.5 }}>{member.role.toUpperCase()}</span>
              </li>
            ))}
          </ul>
          <p className="t-help" style={{ margin: "10px 0 0" }}>Staff access is granted when a teacher joins with your school — contact the network administrator to add or remove staff.</p>
        </section>

        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {/* ── Locations ─────────────────────────── */}
          <section className="t-card" aria-label="Delivery locations">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
              <div className="t-label" style={{ margin: 0 }}>Delivery locations</div>
              <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => setLocationOpen((value) => !value)}>
                {locationOpen ? "Close" : "+ Add location"}
              </button>
            </div>
            {data.locations.length === 0 && !locationOpen ? (
              <p className="t-help" style={{ margin: "8px 0 0" }}>No delivery locations yet — kits default to "collection from hub".</p>
            ) : (
              <ul style={{ listStyle: "none", margin: "10px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {data.locations.map((location) => (
                  <li key={location.location_id} style={{ padding: "9px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 10, background: "#fff" }}>
                    <strong style={{ fontSize: 13 }}>{location.label}</strong>
                    {location.is_default ? <span className="t-chip t-chip--lime" style={{ marginLeft: 8, fontSize: 10 }}>DEFAULT</span> : null}
                    <p className="t-help" style={{ margin: "2px 0 0", fontSize: 11 }}>{typeof location.address?.line1 === "string" ? location.address.line1 : "—"}</p>
                  </li>
                ))}
              </ul>
            )}
            {locationOpen ? (
              <form onSubmit={addLocation} style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 12, paddingTop: 12, borderTop: "1.5px dashed rgba(22,22,22,0.2)" }}>
                <div className="t-field">
                  <label className="t-label" htmlFor="loc-label">Label</label>
                  <input id="loc-label" className="t-input" placeholder="Science wing — ground floor store room" value={label} onChange={(e) => setLabel(e.target.value)} required minLength={2} />
                </div>
                <div className="t-field">
                  <label className="t-label" htmlFor="loc-address">Address</label>
                  <input id="loc-address" className="t-input" placeholder="21, Palace Road, Bengaluru" value={address} onChange={(e) => setAddress(e.target.value)} />
                </div>
                <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 13 }}>
                  <input type="checkbox" checked={isDefault} onChange={(e) => setIsDefault(e.target.checked)} />
                  Default delivery location
                </label>
                <button type="submit" className="t-btn t-btn--sm" disabled={busy}>{busy ? "Saving…" : "Add location →"}</button>
              </form>
            ) : null}
          </section>

          {/* ── Utilisation ────────────────────────── */}
          <section className="t-card" aria-label="Booking utilisation">
            <div className="t-label">Booking utilisation</div>
            <p style={{ margin: "8px 0 10px" }}><span style={{ fontFamily: "var(--font-display)", fontSize: 34 }}>{data.utilisation.total_bookings}</span> <span className="t-help">total bookings</span></p>
            {statuses.length === 0 ? (
              <EmptyState title="No bookings yet" sub="Bookings appear here as your teachers request kits." />
            ) : (
              <div className="t-table-wrap">
                <table className="t-table">
                  <thead><tr><th>Status</th><th>Bookings</th></tr></thead>
                  <tbody>
                    {statuses.map(([status, count]) => (
                      <tr key={status}>
                        <td><StatusBadge status={status} /></td>
                        <td>{count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
