"use client";

import { use, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { hubKitPassport, recordMaintenance } from "@/lib/equipment/equipment-api";
import type { KitPassport } from "@/lib/equipment/equipment-types";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const BLOCK_REASON_COPY: Record<string, string> = {
  KIT_NOT_ACTIVE: "Not operational — retired or blocked for maintenance",
  INSPECTION_REQUIRED: "Failed or pending inspection",
  KIT_UNSAFE: "Flagged damaged or unsafe",
  COMPONENTS_MISSING: "Safety-critical components missing",
  MAINTENANCE_BLOCK: "Maintenance block active",
  MAINTENANCE_OPEN: "Open maintenance record",
  HUB_CLOSED: "Hub closed",
  ALREADY_RESERVED: "Already reserved",
};

export default function KitPassportPage({ params }: { params: Promise<{ kitId: string }> }) {
  const { kitId } = use(params);
  const [kit, setKit] = useState<KitPassport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [maintOpen, setMaintOpen] = useState(false);

  const load = useCallback(() => {
    setError(null);
    hubKitPassport(kitId)
      .then(setKit)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the passport."));
  }, [kitId]);

  useEffect(load, [load]);

  if (error) {
    return <div className="t-content"><ErrorState title="Passport unavailable" message={error} onRetry={load} /></div>;
  }
  if (!kit) {
    return <div className="t-content"><LoadingState label="Reading the kit passport…" /></div>;
  }

  const blocking = kit.blocking_reason ?? (!kit.is_available ? kit.availability_reason : null);

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <Link href="/hub/inventory" className="t-help" style={{ textDecoration: "none" }}>← Inventory</Link>

      {/* ── Passport header ─────────────────────────── */}
      <section
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 20,
          padding: "clamp(18px, 3vw, 28px)", marginTop: 14, marginBottom: 18,
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 16, flexWrap: "wrap",
          boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
        }}
      >
        <div>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            KIT PASSPORT · {kit.kit_code}{kit.is_demo ? " · DEMO DATA" : ""}
          </span>
          <h1 style={{ fontFamily: "var(--font-display)", fontWeight: 400, fontSize: "clamp(28px, 4vw, 46px)", color: "var(--cream)", margin: "10px 0 0", lineHeight: 0.95, textTransform: "uppercase" }}>
            {kit.name}
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "10px 0 0", fontSize: 13 }}>
            {kit.hub_name}{kit.cluster_name ? ` · ${kit.cluster_name}` : ""} · {kit.subject} · catalogue {kit.catalogue_code}
          </p>
        </div>
        <div style={{ textAlign: "right" }}>
          <span className="t-side-kicker" style={{ color: blocking ? "#ffb4a2" : "var(--lime)", borderColor: "currentColor" }}>
            {blocking ? "BLOCKED" : "READY TO BOOK"}
          </span>
          {blocking ? <p className="t-help" style={{ color: "rgba(247,246,240,0.7)", margin: "8px 0 0", maxWidth: 280 }}>{BLOCK_REASON_COPY[blocking] ?? blocking.replaceAll("_", " ").toLowerCase()}</p> : null}
        </div>
      </section>

      {banner ? <div className="lab-banner lab-banner--ok" role="status" style={{ marginBottom: 14 }}>{banner}</div> : null}

      {/* ── Identity strip ───────────────────────────── */}
      <div className="t-kpi-grid" style={{ marginBottom: 18 }}>
        {[
          { label: "Components", value: kit.components.length },
          { label: "Total bookings", value: kit.total_bookings },
          { label: "Inspections logged", value: kit.inspections.length },
          { label: "Condition", value: kit.condition.toUpperCase() },
          { label: "Inspection", value: kit.inspection_status.toUpperCase() },
          { label: "Status", value: kit.operational_status.toUpperCase() },
        ].map((k) => (
          <div key={k.label} className="t-kpi">
            <span className="t-kpi-value" style={{ fontSize: k.label === "Condition" || k.label === "Inspection" || k.label === "Status" ? "clamp(14px, 1.6vw, 22px)" : undefined }}>{k.value}</span>
            <span className="t-kpi-label">{k.label}</span>
          </div>
        ))}
      </div>

      <div className="t-grid-2" style={{ alignItems: "start" }}>
        {/* ── Left: components + maintenance ─────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <section className="t-card" aria-label="Components">
            <div className="t-label">Components</div>
            <div className="t-table-wrap" style={{ marginTop: 10 }}>
              <table className="t-table">
                <thead><tr><th>Component</th><th>Present</th><th>Health</th></tr></thead>
                <tbody>
                  {kit.components.map((component) => {
                    const pct = component.quantity_expected === 0 ? 100 : Math.round((component.quantity_present / component.quantity_expected) * 100);
                    const tone = pct >= 100 ? "#1f9d4d" : pct >= 50 ? "#d97706" : "#dc2626";
                    return (
                      <tr key={component.component_id}>
                        <td>
                          <strong>{component.name}</strong>
                          {component.is_safety_critical ? <span className="t-help" style={{ color: "#dc2626", marginLeft: 6 }}>CRITICAL</span> : null}
                        </td>
                        <td>{component.quantity_present} / {component.quantity_expected}</td>
                        <td>
                          <div role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={`${component.name} health`}
                            style={{ width: 90, height: 8, borderRadius: 999, background: "rgba(22,22,22,0.12)", overflow: "hidden" }}>
                            <div style={{ width: `${pct}%`, height: "100%", background: tone }} />
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>

          <section className="t-card" aria-label="Maintenance">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
              <div className="t-label" style={{ margin: 0 }}>Maintenance ({kit.maintenance.length})</div>
              <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => setMaintOpen((value) => !value)}>
                {maintOpen ? "Close" : "+ Record maintenance"}
              </button>
            </div>
            {kit.maintenance.length === 0 && !maintOpen ? (
              <p className="t-help" style={{ margin: "8px 0 0" }}>No maintenance history. First record starts the log.</p>
            ) : (
              <ul style={{ listStyle: "none", margin: "10px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {kit.maintenance.map((item) => (
                  <li key={item.maintenance_id} style={{ padding: "9px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 10, background: "#fff" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                      <strong style={{ fontSize: 13 }}>{item.maintenance_type}</strong>
                      <StatusBadge status={item.status} />
                    </div>
                    <p style={{ margin: "4px 0 0", fontSize: 13 }}>{item.description}</p>
                    <p className="t-help" style={{ margin: "2px 0 0", fontSize: 11 }}>{new Date(item.created_at).toLocaleString()}</p>
                  </li>
                ))}
              </ul>
            )}
            {maintOpen ? (
              <MaintenanceForm
                kitId={kit.kit_id}
                onDone={() => {
                  setMaintOpen(false);
                  setBanner("Maintenance recorded.");
                  load();
                }}
              />
            ) : null}
          </section>
        </div>

        {/* ── Right: inspections + booking history ───── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <section className="t-card" aria-label="Inspection history">
            <div className="t-label">Inspection history</div>
            {kit.inspections.length === 0 ? (
              <p className="t-help" style={{ margin: "8px 0 0" }}>No inspections yet.</p>
            ) : (
              <ul style={{ listStyle: "none", margin: "10px 0 0", padding: 0, display: "flex", flexDirection: "column", gap: 8 }}>
                {kit.inspections.map((inspection) => (
                  <li key={inspection.inspection_id} style={{ padding: "10px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 10, background: inspection.outcome === "passed" ? "rgba(190,242,100,0.18)" : "#fff4ec" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", gap: 10, alignItems: "center" }}>
                      <strong style={{ fontSize: 13 }}>{inspection.inspection_type} · {inspection.outcome}</strong>
                      <span className="t-help" style={{ fontSize: 11 }}>{inspection.inspected_at ? new Date(inspection.inspected_at).toLocaleString() : "—"}</span>
                    </div>
                    <p className="t-help" style={{ margin: "4px 0 0", fontSize: 11.5 }}>
                      {inspection.inspector_name ? `${inspection.inspector_name} · ` : ""}cleaning {inspection.cleaning_status}
                      {inspection.damage_notes ? ` · damage: ${inspection.damage_notes}` : ""}
                      {inspection.missing_component_notes ? ` · missing: ${inspection.missing_component_notes}` : ""}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="t-card" aria-label="Booking history">
            <div className="t-label">Booking history</div>
            {kit.bookings.length === 0 ? (
              <p className="t-help" style={{ margin: "8px 0 0" }}>Never been booked.</p>
            ) : (
              <div className="t-table-wrap" style={{ marginTop: 10 }}>
                <table className="t-table">
                  <thead><tr><th>Ref</th><th>School</th><th>Dates</th><th>Status</th></tr></thead>
                  <tbody>
                    {kit.bookings.map((booking) => (
                      <tr key={booking.booking_id}>
                        <td><strong>{booking.booking_reference}</strong></td>
                        <td>{booking.school_name}</td>
                        <td style={{ whiteSpace: "nowrap" }}>{booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"}</td>
                        <td><StatusBadge status={booking.status} /></td>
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

function MaintenanceForm({ kitId, onDone }: { kitId: string; onDone: () => void }) {
  const [type, setType] = useState("cleaning");
  const [description, setDescription] = useState("");
  const [status, setStatus] = useState("planned");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    if (description.trim().length < 4) {
      setError("Describe the work briefly.");
      return;
    }
    setBusy(true);
    try {
      await recordMaintenance(kitId, {
        maintenance_type: type as "cleaning" | "repair" | "replacement" | "inspection_fix" | "other",
        description: description.trim(),
        status: status as "planned" | "in_progress" | "completed",
      });
      onDone();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not record maintenance.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit} style={{ display: "flex", flexDirection: "column", gap: 10, marginTop: 12, paddingTop: 12, borderTop: "1.5px dashed rgba(22,22,22,0.2)" }}>
      <div className="t-grid-2" style={{ gap: 10 }}>
        <div className="t-field">
          <label className="t-label" htmlFor="maint-type">Type</label>
          <select id="maint-type" className="t-input" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="cleaning">Cleaning</option>
            <option value="repair">Repair</option>
            <option value="replacement">Replacement</option>
            <option value="inspection_fix">Inspection fix</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div className="t-field">
          <label className="t-label" htmlFor="maint-status">Status</label>
          <select id="maint-status" className="t-input" value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="planned">Planned</option>
            <option value="in_progress">In progress</option>
            <option value="completed">Completed</option>
          </select>
        </div>
      </div>
      <div className="t-field">
        <label className="t-label" htmlFor="maint-desc">Description</label>
        <input id="maint-desc" className="t-input" maxLength={300} placeholder="Replaced stopwatch #2 battery; re-verified all bobs." value={description} onChange={(e) => setDescription(e.target.value)} required />
      </div>
      {error ? <p role="alert" style={{ color: "#b00020", fontSize: 12.5, margin: 0 }}>{error}</p> : null}
      <button type="submit" className="t-btn" disabled={busy}>{busy ? "Saving…" : "Record maintenance →"}</button>
    </form>
  );
}
