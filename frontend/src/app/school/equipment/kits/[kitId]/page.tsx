"use client";

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ApiError } from "@/lib/api";
import { checkKitAvailability, createBooking, getKit } from "@/lib/equipment/equipment-api";
import type { KitDetail } from "@/lib/equipment/equipment-types";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const EXPERIMENT_LABEL: Record<string, string> = {
  "simple-pendulum": "Simple Pendulum",
  "vernier-micrometer": "Vernier & Micrometer Metrology",
  "solution-calorimetry-neutralization": "Enthalpy of Neutralization",
  "bisection-method-root-convergence": "Bisection Method & Convergence",
  "ohms-law": "Ohm’s Law & Circuits",
  "acid-base": "Acid–Base Titration",
  "conservation-of-mass": "Conservation of Mass",
  "separation-techniques": "Separation Techniques",
  "reflection-refraction": "Reflection & Refraction",
  "geometry-investigation": "Geometry Investigation",
  "coordinate-geometry": "Coordinate Geometry",
};

export default function KitDetailPage({ params }: { params: Promise<{ kitId: string }> }) {
  const { kitId } = use(params);
  const router = useRouter();
  const [kit, setKit] = useState<KitDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    getKit(kitId)
      .then(setKit)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load this kit."));
  }, [kitId]);

  useEffect(load, [load]);

  if (error) {
    return <div className="t-content"><ErrorState title="Kit unavailable" message={error} onRetry={load} /></div>;
  }
  if (!kit) {
    return <div className="t-content"><LoadingState label="Opening the kit passport…" /></div>;
  }

  return (
    <div className="t-content" style={{ maxWidth: 1020 }}>
      <Link href="/school/equipment/catalogue" className="t-help" style={{ textDecoration: "none" }}>← Catalogue</Link>

      {/* ── Ink hero ─────────────────────────────────── */}
      <section
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 20,
          padding: "clamp(20px, 3vw, 30px)", marginTop: 14, boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 18, flexWrap: "wrap",
        }}
      >
        <div style={{ maxWidth: "58ch" }}>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            {kit.subject.toUpperCase()} · {kit.kit_code}{kit.is_demo ? " · DEMO DATA" : ""}
          </span>
          <h1 style={{ fontFamily: "var(--font-display)", fontWeight: 400, fontSize: "clamp(28px, 4.2vw, 48px)", color: "var(--cream)", margin: "12px 0 0", lineHeight: 0.95, textTransform: "uppercase" }}>
            {kit.name}
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "12px 0 0", fontSize: 14.5, lineHeight: 1.55 }}>
            {kit.description}
          </p>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
            {[kit.condition.toUpperCase(), `INSPECTION ${kit.inspection_status.toUpperCase()}`, kit.hub_name ?? "Hub", kit.cluster_name ?? ""].filter(Boolean).map((label) => (
              <span key={label} className="t-chip" style={{ borderColor: "rgba(247,246,240,0.35)", color: "var(--cream)", fontSize: 11 }}>{label}</span>
            ))}
          </div>
        </div>
        <div style={{ textAlign: "right" }}>
          <div className="t-side-kicker" style={{ color: kit.is_available ? "var(--lime)" : "#ffb4a2", borderColor: "currentColor" }}>
            {kit.is_available ? "AVAILABLE NOW" : "UNAVAILABLE"}
          </div>
          <p className="t-help" style={{ color: "rgba(247,246,240,0.6)", margin: "10px 0 0" }}>Grades {kit.grade_min ?? "—"}–{kit.grade_max ?? "—"}</p>
        </div>
      </section>

      <div className="t-grid-2" style={{ marginTop: 18, alignItems: "start" }}>
        {/* ── Left column: components, safety, instructions ─────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="t-card">
            <div className="t-label">Component inventory ({kit.components.length})</div>
            <div className="t-table-wrap" style={{ marginTop: 10 }}>
              <table className="t-table">
                <thead>
                  <tr><th>Component</th><th>Present</th><th></th></tr>
                </thead>
                <tbody>
                  {kit.components.map((component) => {
                    const short = component.quantity_present < component.quantity_expected;
                    return (
                      <tr key={component.component_id}>
                        <td>
                          <strong>{component.name}</strong>
                          {component.is_safety_critical ? <span className="t-help" style={{ color: "#dc2626", marginLeft: 6 }}>safety-critical</span> : null}
                        </td>
                        <td>{component.quantity_present} / {component.quantity_expected}</td>
                        <td>{short ? <span className="t-chip" style={{ borderColor: "#dc2626", color: "#dc2626", fontSize: 10 }}>SHORT</span> : <span className="t-chip t-chip--lime" style={{ fontSize: 10 }}>OK</span>}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="t-card">
            <div className="t-label">Safety requirements</div>
            <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.8 }}>
              {kit.safety_requirements.map((item) => <li key={item}>{item}</li>)}
            </ul>
          </div>

          <div className="t-card">
            <div className="t-label">Operating instructions</div>
            <ol style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13.5, lineHeight: 1.8 }}>
              {kit.operating_instructions.map((item) => <li key={item}>{item}</li>)}
            </ol>
          </div>
        </div>

        {/* ── Right column: booking form ─────────────────── */}
        <BookingForm kit={kit} onCreated={(bookingId) => router.push(`/school/equipment/bookings/${bookingId}`)} />
      </div>
    </div>
  );
}

function BookingForm({ kit, onCreated }: { kit: KitDetail; onCreated: (bookingId: string) => void }) {
  const [startAt, setStartAt] = useState("");
  const [endAt, setEndAt] = useState("");
  const [experimentId, setExperimentId] = useState(kit.supported_experiments[0] ?? "");
  const [purpose, setPurpose] = useState("");
  const [groups, setGroups] = useState(1);
  const [method, setMethod] = useState<"delivery" | "collection">("delivery");
  const [contact, setContact] = useState("");
  const [requirements, setRequirements] = useState("");
  const [ack, setAck] = useState(false);
  const [checking, setChecking] = useState(false);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [availabilityReason, setAvailabilityReason] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Live availability probe for the chosen window.
  useEffect(() => {
    if (!startAt || !endAt) {
      setAvailable(null);
      setAvailabilityReason(null);
      return;
    }
    const start = new Date(startAt);
    const end = new Date(endAt);
    if (!(start < end)) {
      setAvailable(false);
      setAvailabilityReason("INVALID_PERIOD");
      return;
    }
    setChecking(true);
    const handle = window.setTimeout(() => {
      checkKitAvailability(kit.kit_id, start.toISOString(), end.toISOString())
        .then((result) => {
          setAvailable(result.available);
          setAvailabilityReason(result.reason ?? null);
        })
        .catch(() => {
          setAvailable(null);
          setAvailabilityReason(null);
        })
        .finally(() => setChecking(false));
    }, 350);
    return () => window.clearTimeout(handle);
  }, [kit.kit_id, startAt, endAt]);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!ack) {
      setError("Acknowledge the safety and return conditions before requesting.");
      return;
    }
    const start = new Date(startAt);
    const end = new Date(endAt);
    if (!(start < end)) {
      setError("The return date must be after the start date.");
      return;
    }
    setBusy(true);
    try {
      const booking = await createBooking({
        kit_id: kit.kit_id,
        start_at: start.toISOString(),
        end_at: end.toISOString(),
        experiment_id: experimentId || null,
        purpose: purpose.trim(),
        groups_count: groups,
        delivery_method: method,
        contact_person: contact.trim(),
        special_requirements: requirements.trim() || null,
        safety_acknowledged: true,
      });
      onCreated(booking.booking_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the booking.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="t-card" onSubmit={submit} aria-label="Request booking" style={{ gap: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
        <div>
          <span className="subject-pill">Request booking</span>
          <h2 className="t-card-title" style={{ fontSize: 20, marginTop: 6 }}>Book this kit</h2>
        </div>
        {available === null
          ? checking ? <span className="t-help">Checking…</span> : <span className="t-help">Pick dates</span>
          : available
            ? <span className="t-chip t-chip--lime">AVAILABLE</span>
            : <span className="t-chip" style={{ borderColor: "#dc2626", color: "#dc2626" }}>BLOCKED</span>}
      </div>
      {availabilityReason && availabilityReason !== "INVALID_PERIOD" ? (
        <p className="t-help" style={{ margin: 0, color: "#dc2626" }}>Not available for this window — {availabilityReason.replaceAll("_", " ").toLowerCase()}.</p>
      ) : null}

      <div className="t-grid-2" style={{ gap: 10 }}>
        <div className="t-field">
          <label className="t-label" htmlFor="booking-start">Start date & time</label>
          <input id="booking-start" className="t-input" type="datetime-local" required value={startAt} onChange={(e) => setStartAt(e.target.value)} />
        </div>
        <div className="t-field">
          <label className="t-label" htmlFor="booking-end">Return date & time</label>
          <input id="booking-end" className="t-input" type="datetime-local" required value={endAt} onChange={(e) => setEndAt(e.target.value)} />
        </div>
      </div>

      {kit.supported_experiments.length > 0 ? (
        <div className="t-field">
          <label className="t-label" htmlFor="booking-experiment">Intended experiment</label>
          <select id="booking-experiment" className="t-input" value={experimentId} onChange={(e) => setExperimentId(e.target.value)}>
            {kit.supported_experiments.map((id) => (
              <option key={id} value={id}>{EXPERIMENT_LABEL[id] ?? id}</option>
            ))}
          </select>
        </div>
      ) : null}

      <div className="t-grid-2" style={{ gap: 10 }}>
        <div className="t-field">
          <label className="t-label" htmlFor="booking-purpose">Purpose / class</label>
          <input id="booking-purpose" className="t-input" maxLength={120} placeholder="Grade 9 B — Unit 4 practical" value={purpose} onChange={(e) => setPurpose(e.target.value)} required />
        </div>
        <div className="t-field">
          <label className="t-label" htmlFor="booking-groups">Groups using it</label>
          <input id="booking-groups" className="t-input" type="number" min={1} max={40} value={groups} onChange={(e) => setGroups(Number(e.target.value))} required />
        </div>
      </div>

      <div className="t-field">
        <span className="t-label">Handover</span>
        <div className="t-chip-row" role="radiogroup" aria-label="Delivery method">
          {(["delivery", "collection"] as const).map((option) => (
            <button
              key={option}
              type="button"
              role="radio"
              aria-checked={method === option}
              className={`t-chip${method === option ? " t-chip--lime" : ""}`}
              onClick={() => setMethod(option)}
            >
              {option === "delivery" ? "Deliver to school" : "Collect from hub"}
            </button>
          ))}
        </div>
      </div>

      <div className="t-field">
        <label className="t-label" htmlFor="booking-contact">Contact person</label>
        <input id="booking-contact" className="t-input" required maxLength={80} placeholder="Priya Nair" value={contact} onChange={(e) => setContact(e.target.value)} />
      </div>

      <div className="t-field">
        <label className="t-label" htmlFor="booking-req">Special requirements <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
        <input id="booking-req" className="t-input" maxLength={200} placeholder="Two spare bobs, please" value={requirements} onChange={(e) => setRequirements(e.target.value)} />
      </div>

      <label style={{ display: "flex", gap: 10, alignItems: "flex-start", fontSize: 13, lineHeight: 1.5, cursor: "pointer" }}>
        <input type="checkbox" checked={ack} onChange={(e) => setAck(e.target.checked)} style={{ marginTop: 3 }} />
        <span>I acknowledge the safety requirements above, take responsibility for the kit during the booking, and commit to returning it by the agreed date with all components.</span>
      </label>

      {error ? (
        <div className="t-error" role="alert" style={{ padding: "10px 14px" }}>
          <p className="t-error-sub" style={{ margin: 0 }}>{error}</p>
        </div>
      ) : null}

      <button type="submit" className="t-btn" disabled={busy || available === false} style={{ justifyContent: "center", fontSize: 15, padding: "13px 18px" }}>
        {busy ? "Requesting…" : "Request booking →"}
      </button>
      <p className="t-help" style={{ margin: 0 }}>Requests wait for hub confirmation — they do not reserve the kit until approved.</p>
    </form>
  );
}
