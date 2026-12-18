"use client";

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import {
  approveBooking,
  completePreparation,
  confirmReturn,
  dispatchBooking,
  getHubBooking,
  inspectKit,
  markReturnInTransit,
  proposeAlternative,
  rejectBooking,
  startPreparation,
} from "@/lib/equipment/equipment-api";
import type { BookingDetail } from "@/lib/equipment/equipment-types";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const DEFAULT_CHECKLIST = [
  { label: "All expected components present", ok: false },
  { label: "Safety-critical components verified", ok: false },
  { label: "Instruments inspected and clean", ok: false },
  { label: "Case packed and sealed", ok: false },
];

export default function HubRequestDetailPage({ params }: { params: Promise<{ bookingId: string }> }) {
  const { bookingId } = use(params);
  const [booking, setBooking] = useState<BookingDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    getHubBooking(bookingId)
      .then(setBooking)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load this booking."));
  }, [bookingId]);

  useEffect(load, [load]);

  const act = async (fn: () => Promise<BookingDetail>, success: string) => {
    setBusy(true);
    setError(null);
    try {
      const updated = await fn();
      setBooking(updated);
      setBanner(success);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "That action did not go through.");
    } finally {
      setBusy(false);
    }
  };

  if (error && !booking) {
    return <div className="t-content"><ErrorState title="Booking unavailable" message={error} onRetry={load} /></div>;
  }
  if (!booking) {
    return <div className="t-content"><LoadingState label="Reading the booking…" /></div>;
  }

  const status = booking.status;
  const readiness = booking.preparation?.outcome === "passed";

  return (
    <div className="t-content" style={{ maxWidth: 1020 }}>
      <Link href="/hub/requests" className="t-help" style={{ textDecoration: "none" }}>← Request queue</Link>

      {/* ── Header ─────────────────────────────── */}
      <section
        style={{
          background: "var(--ink)", border: "1.5px solid var(--ink)", borderRadius: 20,
          padding: "clamp(18px, 3vw, 26px)", marginTop: 14, marginBottom: 18,
          display: "flex", justifyContent: "space-between", alignItems: "flex-end", gap: 16, flexWrap: "wrap",
          boxShadow: "0 8px 0 rgba(22,22,22,0.85)",
        }}
      >
        <div>
          <span className="t-side-kicker" style={{ color: "var(--lime)", borderColor: "var(--lime)" }}>
            {booking.booking_reference} · {booking.school_name}
          </span>
          <h1 style={{ fontFamily: "var(--font-display)", fontWeight: 400, fontSize: "clamp(28px, 4vw, 44px)", color: "var(--cream)", margin: "10px 0 0", lineHeight: 0.95, textTransform: "uppercase" }}>
            {booking.kit_name}
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "10px 0 0", fontSize: 13.5 }}>
            {booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"} · {booking.groups_count} groups · {booking.delivery_method === "delivery" ? "Delivery to school" : "School collects"} · contact {booking.contact_person || "—"}
          </p>
        </div>
        <StatusBadge status={status} />
      </section>

      {banner ? <div className="lab-banner lab-banner--ok" role="status" style={{ marginBottom: 14 }}>{banner}</div> : null}
      {error ? <div className="t-error" role="alert" style={{ padding: "10px 14px", marginBottom: 14 }}><p className="t-error-sub" style={{ margin: 0 }}>{error}</p></div> : null}

      <div className="t-grid-2" style={{ alignItems: "start" }}>
        {/* ── Action panel ──────────────────────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {(status === "requested" || status === "under_review") ? (
            <>
              <DecisionPanel onApprove={() => act(() => approveBooking(booking.booking_id), "Approved — kit reserved for the school.")}
                             onReject={(reason) => act(() => rejectBooking(booking.booking_id, reason), "Rejected and the school was notified.")}
                             onPropose={(start, end, note) => act(() => proposeAlternative(booking.booking_id, { start_at: start, end_at: end, note: note || null }), "Alternative proposed to the school.")}
                             busy={busy} />
            </>
          ) : null}

          {status === "alternative_proposed" ? (
            <div className="t-card">
              <span className="subject-pill">Waiting on school</span>
              <p style={{ margin: "10px 0 0", fontSize: 13.5 }}>The school must accept the proposed alternative or cancel. You will be notified either way.</p>
            </div>
          ) : null}

          {status === "approved" ? (
            <div className="t-card">
              <span className="subject-pill">Approved</span>
              <p style={{ margin: "10px 0 12px", fontSize: 13.5 }}>Kit reserved. Prepare it before {booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"}.</p>
              <button type="button" className="t-btn" disabled={busy} onClick={() => act(() => startPreparation(booking.booking_id), "Preparation started.")}>Start preparation →</button>
            </div>
          ) : null}

          {status === "preparing" ? (
            <PreparationPanel busy={busy} onComplete={(checklist, notes) => act(() => completePreparation(booking.booking_id, checklist, notes), "Kit prepared and ready for collection.")} />
          ) : null}

          {status === "ready_for_collection" ? (
            <DispatchPanel busy={busy} onDispatch={(method, tracking, eta) => act(() => dispatchBooking(booking.booking_id, { method, tracking_reference: tracking || null, expected_delivery_at: eta || null }), "Dispatched — the school has been notified.")} />
          ) : null}

          {status === "dispatched" ? (
            <div className="t-card">
              <span className="subject-pill">Dispatched</span>
              <p style={{ margin: "10px 0 0", fontSize: 13.5 }}>Waiting for the school to confirm receipt. Nothing more is needed from you until they report back or raise an issue.</p>
            </div>
          ) : null}

          {status === "return_requested" ? (
            <div className="t-card">
              <span className="subject-pill">Return requested</span>
              {booking.return_record?.issues_reported ? <p className="t-help" style={{ margin: "10px 0 12px", fontStyle: "italic" }}>“{booking.return_record.issues_reported}”</p> : <p className="t-help" style={{ margin: "10px 0 12px" }}>No issues reported by the school.</p>}
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button type="button" className="t-btn t-btn--ghost" disabled={busy} onClick={() => act(() => markReturnInTransit(booking.booking_id), "Marked as return-in-transit.")}>Mark return in transit</button>
                <button type="button" className="t-btn" disabled={busy} onClick={() => act(() => confirmReturn(booking.booking_id), "Return confirmed — inspection pending.")}>Confirm physical return →</button>
              </div>
            </div>
          ) : null}

          {status === "return_in_transit" ? (
            <div className="t-card">
              <span className="subject-pill">Return in transit</span>
              <p style={{ margin: "10px 0 12px", fontSize: 13.5 }}>Receiving the kit? Confirm it physically arrived to move it into inspection.</p>
              <button type="button" className="t-btn" disabled={busy} onClick={() => act(() => confirmReturn(booking.booking_id), "Return confirmed — inspection pending.")}>Confirm physical return →</button>
            </div>
          ) : null}

          {status === "returned" || status === "inspection_pending" ? (
            <InspectionPanel
              busy={busy}
              kitId={booking.kit_id}
              bookingId={booking.booking_id}
              onInspected={() => {
                setBanner("Inspection recorded.");
                load();
              }}
            />
          ) : null}

          {status === "completed" ? (
            <div className="t-card">
              <span className="subject-pill">Completed</span>
              <p style={{ margin: "10px 0 0", fontSize: 13.5 }}>Inspection passed. The kit is back in the available pool.</p>
            </div>
          ) : null}

          {(status === "rejected" || status === "cancelled") ? (
            <div className="t-card">
              <span className="subject-pill">{status === "rejected" ? "Rejected" : "Cancelled"}</span>
              {booking.hub_notes ? <p className="t-help" style={{ margin: "10px 0 0", fontStyle: "italic" }}>“{booking.hub_notes}”</p> : null}
              {booking.cancellation_reason ? <p className="t-help" style={{ margin: "10px 0 0" }}>Reason: {booking.cancellation_reason}</p> : null}
            </div>
          ) : null}
        </div>

        {/* ── Context panel ─────────────────────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="t-card">
            <div className="t-label">Booking details</div>
            <dl style={{ margin: "10px 0 0", fontSize: 13, display: "grid", gridTemplateColumns: "auto 1fr", gap: "6px 14px" }}>
              <dt className="t-help">Kit</dt><dd style={{ margin: 0 }}>{booking.kit_name} ({booking.kit_code})</dd>
              <dt className="t-help">Condition</dt><dd style={{ margin: 0 }}>{booking.kit_condition ?? "—"}</dd>
              <dt className="t-help">Inspection</dt><dd style={{ margin: 0 }}>{booking.kit_inspection_status ?? "—"}</dd>
              <dt className="t-help">Purpose</dt><dd style={{ margin: 0 }}>{booking.purpose || "—"}</dd>
              <dt className="t-help">Experiment</dt><dd style={{ margin: 0 }}>{booking.experiment_id ?? "—"}</dd>
              <dt className="t-help">Required</dt><dd style={{ margin: 0 }}>{booking.safety_acknowledged ? "Safety acknowledged ✓" : "Not acknowledged"}</dd>
            </dl>
            {booking.special_requirements ? <p className="t-help" style={{ margin: "10px 0 0" }}>Requirements: {booking.special_requirements}</p> : null}
          </div>

          <div className="t-card" aria-label="Preparation state">
            <div className="t-label">Preparation</div>
            {booking.preparation ? (
              <>
                <p className="t-help" style={{ margin: "8px 0 6px" }}>Outcome: <strong>{booking.preparation.outcome}</strong></p>
                <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, lineHeight: 1.8 }}>
                  {booking.preparation.checklist.map((item, index) => <li key={index}>{item.ok ? "✓" : "✗"} {item.label}</li>)}
                </ul>
              </>
            ) : (
              <p className="t-help" style={{ margin: "8px 0 0" }}>Not started yet. The checklist unlocks dispatch.</p>
            )}
          </div>

          <div className="t-card" aria-label="Timeline">
            <div className="t-label">Lifecycle</div>
            <ol style={{ listStyle: "none", margin: "10px 0 0", padding: 0, fontSize: 12.5 }}>
              {booking.events.slice(-6).map((event) => (
                <li key={event.event_id} style={{ padding: "5px 0", borderBottom: "1px solid rgba(22,22,22,0.08)" }}>
                  <strong>{event.new_status.replaceAll("_", " ")}</strong>
                  <span className="t-help" style={{ marginLeft: 8 }}>{event.actor_name ?? event.actor_role}{event.created_at ? ` · ${new Date(event.created_at).toLocaleDateString()}` : ""}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ── Decision panel: approve / reject / propose alternative ── */
function DecisionPanel({ onApprove, onReject, onPropose, busy }: {
  onApprove: () => void;
  onReject: (reason: string) => void;
  onPropose: (start: string, end: string, note: string) => void;
  busy: boolean;
}) {
  const [mode, setMode] = useState<"choose" | "reject" | "propose">("choose");
  const [reason, setReason] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [note, setNote] = useState("");

  if (mode === "reject") {
    return (
      <div className="t-card">
        <span className="subject-pill">Reject request</span>
        <label className="t-label" htmlFor="reject-reason" style={{ marginTop: 10 }}>Reason for the school</label>
        <input id="reject-reason" className="t-input" placeholder="Kit already reserved by another school…" value={reason} onChange={(e) => setReason(e.target.value)} minLength={4} autoFocus />
        <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
          <button type="button" className="t-btn" disabled={busy || reason.trim().length < 4} onClick={() => onReject(reason.trim())}>Reject & notify</button>
          <button type="button" className="t-btn t-btn--ghost" onClick={() => setMode("choose")}>Back</button>
        </div>
      </div>
    );
  }

  if (mode === "propose") {
    return (
      <div className="t-card">
        <span className="subject-pill">Propose alternative</span>
        <div className="t-grid-2" style={{ gap: 10, marginTop: 10 }}>
          <div className="t-field">
            <label className="t-label" htmlFor="alt-start">Start</label>
            <input id="alt-start" className="t-input" type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="alt-end">Return</label>
            <input id="alt-end" className="t-input" type="datetime-local" value={end} onChange={(e) => setEnd(e.target.value)} />
          </div>
        </div>
        <label className="t-label" htmlFor="alt-note" style={{ marginTop: 10 }}>Note to the school <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
        <input id="alt-note" className="t-input" placeholder="KIT-PHY-002 is free for the following week…" value={note} onChange={(e) => setNote(e.target.value)} />
        <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
          <button type="button" className="t-btn" disabled={busy || !start || !end} onClick={() => onPropose(new Date(start).toISOString(), new Date(end).toISOString(), note)}>Send proposal →</button>
          <button type="button" className="t-btn t-btn--ghost" onClick={() => setMode("choose")}>Back</button>
        </div>
      </div>
    );
  }

  return (
    <div className="t-card">
      <span className="subject-pill">Review decision</span>
      <p style={{ margin: "10px 0 12px", fontSize: 13.5 }}>Availability has been re-verified when you open this page. The reservation happens at approval — not before.</p>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <button type="button" className="t-btn" disabled={busy} onClick={onApprove}>Approve booking →</button>
        <button type="button" className="t-btn t-btn--ghost" onClick={() => setMode("propose")}>Propose alternative</button>
        <button type="button" className="t-btn t-btn--ghost" onClick={() => setMode("reject")}>Reject</button>
      </div>
    </div>
  );
}

/* ── Preparation panel: checklist ── */
function PreparationPanel({ busy, onComplete }: { busy: boolean; onComplete: (checklist: Array<{ label: string; ok: boolean }>, notes: string) => void }) {
  const [items, setItems] = useState(DEFAULT_CHECKLIST);
  const [notes, setNotes] = useState("");
  const allOk = items.every((item) => item.ok);

  return (
    <form className="t-card" style={{ gap: 10 }} onSubmit={(e: FormEvent) => { e.preventDefault(); onComplete(items, notes.trim()); }}>
      <span className="subject-pill">Preparation checklist</span>
      <p className="t-help" style={{ margin: 0 }}>Every box must be ticked — an unchecked item blocks dispatch.</p>
      <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 6 }}>
        {items.map((item, index) => (
          <label key={index} style={{ display: "flex", gap: 10, alignItems: "center", padding: "9px 12px", border: "1.5px solid rgba(22,22,22,0.15)", borderRadius: 10, cursor: "pointer", background: item.ok ? "rgba(190,242,100,0.25)" : "#fff" }}>
            <input type="checkbox" checked={item.ok} onChange={(e) => setItems(items.map((it, i) => i === index ? { ...it, ok: e.target.checked } : it))} />
            <span style={{ fontSize: 13.5, fontWeight: 600 }}>{item.label}</span>
          </label>
        ))}
      </div>
      <label className="t-label" htmlFor="prep-notes" style={{ marginTop: 6 }}>Notes <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
      <input id="prep-notes" className="t-input" maxLength={400} placeholder="Bob set matched by mass…" value={notes} onChange={(e) => setNotes(e.target.value)} />
      <button type="submit" className="t-btn" disabled={busy || !allOk} style={{ marginTop: 6 }}>{busy ? "Saving…" : allOk ? "Complete preparation →" : "Tick everything first"}</button>
    </form>
  );
}

/* ── Dispatch panel ── */
function DispatchPanel({ busy, onDispatch }: { busy: boolean; onDispatch: (method: "courier" | "collection" | "self", tracking: string, eta: string) => void }) {
  const [method, setMethod] = useState<"courier" | "collection" | "self">("courier");
  const [tracking, setTracking] = useState("");
  const [eta, setEta] = useState("");

  return (
    <form className="t-card" style={{ gap: 12 }} onSubmit={(e: FormEvent) => { e.preventDefault(); onDispatch(method, tracking.trim(), eta ? new Date(eta).toISOString() : ""); }}>
      <span className="subject-pill">Dispatch / handover</span>
      <div className="t-chip-row" role="radiogroup" aria-label="Dispatch method">
        {(["courier", "collection", "self"] as const).map((option) => (
          <button key={option} type="button" role="radio" aria-checked={method === option} className={`t-chip${method === option ? " t-chip--lime" : ""}`} onClick={() => setMethod(option)}>
            {option === "courier" ? "Courier" : option === "collection" ? "School collects" : "Hub delivers"}
          </button>
        ))}
      </div>
      {method === "courier" ? (
        <>
          <div className="t-field">
            <label className="t-label" htmlFor="dispatch-tracking">Tracking reference</label>
            <input id="dispatch-tracking" className="t-input" placeholder="TRK-NEX-20261123" value={tracking} onChange={(e) => setTracking(e.target.value)} required />
          </div>
          <div className="t-field">
            <label className="t-label" htmlFor="dispatch-eta">Expected delivery <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
            <input id="dispatch-eta" className="t-input" type="datetime-local" value={eta} onChange={(e) => setEta(e.target.value)} />
          </div>
        </>
      ) : null}
      <button type="submit" className="t-btn" disabled={busy}>{busy ? "Recording…" : "Record dispatch →"}</button>
    </form>
  );
}

/* ── Inspection panel ── */
function InspectionPanel({ busy, kitId, bookingId, onInspected }: { busy: boolean; kitId: string; bookingId: string; onInspected: () => void }) {
  const [outcome, setOutcome] = useState<"passed" | "failed" | "needs_maintenance">("passed");
  const [damage, setDamage] = useState("");
  const [missing, setMissing] = useState("");
  const [cleaning, setCleaning] = useState<"clean" | "needs_cleaning" | "in_progress">("clean");
  const [checklist, setChecklist] = useState([
    { label: "All expected components returned", ok: true },
    { label: "Safety-critical components intact", ok: true },
    { label: "Instruments calibrated / zeroed", ok: true },
  ]);
  const [localBusy, setLocalBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setLocalBusy(true);
    try {
      await inspectKit(kitId, {
        inspection_type: "return",
        outcome,
        checklist,
        damage_notes: damage.trim() || null,
        missing_component_notes: missing.trim() || null,
        cleaning_status: cleaning,
        booking_id: bookingId,
      });
      onInspected();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Inspection could not be recorded.");
    } finally {
      setLocalBusy(false);
    }
  };

  return (
    <form className="t-card" style={{ gap: 10 }} onSubmit={submit}>
      <span className="subject-pill">Return inspection</span>

      <div className="t-chip-row" role="radiogroup" aria-label="Outcome">
        {(["passed", "needs_maintenance", "failed"] as const).map((option) => (
          <button key={option} type="button" role="radio" aria-checked={outcome === option} className={`t-chip${outcome === option ? (option === "passed" ? " t-chip--lime" : "") : ""}`} style={outcome === option && option !== "passed" ? { borderColor: "#dc2626", color: "#dc2626" } : undefined} onClick={() => setOutcome(option)}>
            {option === "passed" ? "Passed" : option === "needs_maintenance" ? "Needs maintenance" : "Failed"}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {checklist.map((item, index) => (
          <label key={index} style={{ display: "flex", gap: 10, alignItems: "center", fontSize: 13, padding: "7px 10px", border: "1px solid rgba(22,22,22,0.12)", borderRadius: 8, cursor: "pointer" }}>
            <input type="checkbox" checked={item.ok} onChange={(e) => setChecklist(checklist.map((it, i) => i === index ? { ...it, ok: e.target.checked } : it))} />
            {item.label}
          </label>
        ))}
      </div>

      <label className="t-label" htmlFor="inspection-damage" style={{ marginTop: 4 }}>Damage notes <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
      <input id="inspection-damage" className="t-input" maxLength={400} placeholder="Vernier slider stiff; bob dented…" value={damage} onChange={(e) => setDamage(e.target.value)} />
      <label className="t-label" htmlFor="inspection-missing">Missing components <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
      <input id="inspection-missing" className="t-input" maxLength={400} placeholder="One stopwatch not returned…" value={missing} onChange={(e) => setMissing(e.target.value)} />

      <div className="t-field">
        <span className="t-label">Cleaning</span>
        <div className="t-chip-row" role="radiogroup" aria-label="Cleaning status">
          {(["clean", "needs_cleaning", "in_progress"] as const).map((option) => (
            <button key={option} type="button" role="radio" aria-checked={cleaning === option} className={`t-chip${cleaning === option ? " t-chip--lime" : ""}`} onClick={() => setCleaning(option)}>
              {option.replaceAll("_", " ")}
            </button>
          ))}
        </div>
      </div>

      {error ? <p role="alert" style={{ color: "#b00020", fontSize: 13, margin: 0 }}>{error}</p> : null}
      <button type="submit" className="t-btn" disabled={localBusy || busy}>{localBusy ? "Recording…" : "Record inspection →"}</button>
    </form>
  );
}
