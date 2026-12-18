"use client";

import { use, useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import {
  acceptAlternative,
  cancelMyBooking,
  confirmReceipt,
  getMyBooking,
  reportIssue,
  requestReturn,
  startUse,
} from "@/lib/equipment/equipment-api";
import type { BookingDetail, BookingStatus } from "@/lib/equipment/equipment-types";
import { ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const STATUS_COPY: Record<string, string> = {
  requested: "Sent to the hub — waiting for a human to review it.",
  under_review: "The hub is checking availability and kit readiness.",
  alternative_proposed: "The hub proposed different dates or kit — accept to proceed.",
  approved: "Approved and reserved. The hub is preparing your kit.",
  preparing: "The hub is running pre-dispatch checks.",
  ready_for_collection: "Prepared and ready — collect from the hub or wait for dispatch.",
  dispatched: "On the way. Track it with the hub if delayed.",
  received: "With you. Use it for the investigation this booking was made for.",
  in_use: "In use. Return it by the agreed date with all components.",
  return_requested: "Return requested. The hub will inspect on receipt.",
  return_in_transit: "On its way back to the hub.",
  returned: "Received by the hub — pending inspection.",
  inspection_pending: "Hub inspection in progress — kit cannot be rebooked until it passes.",
  completed: "Inspection passed. Kit is available for the next school.",
  rejected: "Declined by the hub. See the hub notes for the reason.",
  cancelled: "Cancelled.",
  exception: "Open issue — the hub is dealing with it.",
};

const STATUS_ORDER: BookingStatus[] = [
  "requested", "under_review", "approved", "preparing", "ready_for_collection",
  "dispatched", "received", "in_use", "return_requested", "returned", "inspection_pending", "completed",
];

export default function SchoolBookingDetailPage({ params }: { params: Promise<{ bookingId: string }> }) {
  const { bookingId } = use(params);
  const [booking, setBooking] = useState<BookingDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [returnOpen, setReturnOpen] = useState(false);
  const [issueOpen, setIssueOpen] = useState(false);

  const load = useCallback(() => {
    setError(null);
    getMyBooking(bookingId)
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
    return <div className="t-content"><LoadingState label="Reading the booking timeline…" /></div>;
  }

  const status = booking.status;

  return (
    <div className="t-content" style={{ maxWidth: 920 }}>
      <Link href="/school/equipment/bookings" className="t-help" style={{ textDecoration: "none" }}>← All bookings</Link>

      {/* ── Header ─────────────────────────────────── */}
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
            {booking.booking_reference} · {booking.hub_name}
          </span>
          <h1 style={{ fontFamily: "var(--font-display)", fontWeight: 400, fontSize: "clamp(28px, 4vw, 44px)", color: "var(--cream)", margin: "10px 0 0", lineHeight: 0.95, textTransform: "uppercase" }}>
            {booking.kit_name}
          </h1>
          <p style={{ color: "rgba(247,246,240,0.78)", margin: "10px 0 0", fontSize: 13.5 }}>
            {booking.start_at ? new Date(booking.start_at).toLocaleString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleString() : "—"}{" "}
            · {booking.delivery_method === "delivery" ? "Deliver to school" : "Collect from hub"} · {booking.groups_count} group{booking.groups_count === 1 ? "" : "s"}
          </p>
        </div>
        <StatusBadge status={status} />
      </section>

      <p className="t-help" style={{ margin: "0 0 16px", fontSize: 13 }}>{STATUS_COPY[status] ?? ""}</p>

      {banner ? <div className="lab-banner lab-banner--ok" role="status" style={{ marginBottom: 14 }}>{banner}</div> : null}
      {error ? <div className="t-error" role="alert" style={{ padding: "10px 14px", marginBottom: 14 }}><p className="t-error-sub" style={{ margin: 0 }}>{error}</p></div> : null}

      {/* ── Action panel ───────────────────────────── */}
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 20 }}>
        {(status === "requested" || status === "under_review") && (
          <button className="t-btn t-btn--ghost" disabled={busy} onClick={() => act(() => cancelMyBooking(booking.booking_id), "Booking cancelled.")}>Cancel request</button>
        )}
        {status === "alternative_proposed" && (
          <>
            <button className="t-btn" disabled={busy} onClick={() => act(() => acceptAlternative(booking.booking_id), "Alternative accepted — the hub will re-review your booking.")}>Accept proposed dates</button>
            <button className="t-btn t-btn--ghost" disabled={busy} onClick={() => act(() => cancelMyBooking(booking.booking_id), "Booking cancelled.")}>Cancel request</button>
          </>
        )}
        {(status === "dispatched" || status === "ready_for_collection") && (
          <button className="t-btn" disabled={busy} onClick={() => act(() => confirmReceipt(booking.booking_id), "Receipt confirmed. Enjoy the investigation!")}>Confirm receipt</button>
        )}
        {status === "received" && (
          <>
            <button className="t-btn" disabled={busy} onClick={() => act(() => startUse(booking.booking_id), "Marked as in use.")}>Start using kit</button>
            <button className="t-btn t-btn--ghost" onClick={() => setReturnOpen(true)}>Request return</button>
          </>
        )}
        {status === "in_use" && (
          <button className="t-btn" onClick={() => setReturnOpen(true)}>Request return</button>
        )}
        {status !== "completed" && status !== "cancelled" && (
          <button className="t-btn t-btn--ghost" onClick={() => setIssueOpen(true)}>Report an issue</button>
        )}
      </div>

      {/* ── Return form ─────────────────────────────── */}
      {returnOpen ? (
        <ReturnForm
          busy={busy}
          onCancel={() => setReturnOpen(false)}
          onSubmit={(method, issues) => {
            setReturnOpen(false);
            void act(() => requestReturn(booking.booking_id, { receipt_method: method, issues_reported: issues || null }), "Return requested. The hub will inspect the kit on receipt.");
          }}
        />
      ) : null}

      {/* ── Issue form ──────────────────────────────── */}
      {issueOpen ? (
        <IssueReportForm
          busy={busy}
          onCancel={() => setIssueOpen(false)}
          onSubmit={(payload) => {
            setIssueOpen(false);
            setBusy(true);
            reportIssue(booking.booking_id, payload)
              .then((result) => setBanner(`Issue reported to the hub (${result.severity}). They will get back to you.`))
              .catch((err) => setError(err instanceof ApiError ? err.message : "Could not report the issue."))
              .finally(() => setBusy(false));
          }}
        />
      ) : null}

      <div className="t-grid-2" style={{ alignItems: "start" }}>
        {/* ── Timeline ─────────────────────────────── */}
        <section className="t-card" aria-label="Booking timeline">
          <span className="subject-pill">Lifecycle timeline</span>
          <ol style={{ listStyle: "none", margin: "16px 0 0", padding: 0, display: "flex", flexDirection: "column" }}>
            {booking.events.map((event, index) => {
              const last = index === booking.events.length - 1;
              return (
                <li key={event.event_id} style={{ display: "flex", gap: 12, position: "relative", paddingBottom: last ? 0 : 18 }}>
                  <span aria-hidden="true" style={{ width: 12, height: 12, borderRadius: "50%", background: last ? "var(--lime)" : "rgba(22,22,22,0.25)", border: "1.5px solid var(--ink)", marginTop: 4, flex: "0 0 auto" }} />
                  {!last ? <span aria-hidden="true" style={{ position: "absolute", left: 5.25, top: 18, bottom: 0, width: 1.5, background: "rgba(22,22,22,0.15)" }} /> : null}
                  <span style={{ minWidth: 0 }}>
                    <span style={{ fontWeight: 800, fontSize: 13 }}>{event.new_status.replaceAll("_", " ")}</span>
                    <span className="t-help" style={{ display: "block", fontSize: 11.5 }}>
                      {event.actor_name ? `${event.actor_name} · ` : ""}{event.actor_role}{event.created_at ? ` · ${new Date(event.created_at).toLocaleString()}` : ""}
                    </span>
                    {event.reason ? <span className="t-help" style={{ display: "block", fontSize: 11.5, fontStyle: "italic" }}>“{event.reason}”</span> : null}
                  </span>
                </li>
              );
            })}
          </ol>
        </section>

        {/* ── Sidebar details ───────────────────────── */}
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          <div className="t-card">
            <div className="t-label">Booking details</div>
            <dl style={{ margin: "10px 0 0", fontSize: 13.5, display: "grid", gridTemplateColumns: "auto 1fr", gap: "6px 14px" }}>
              <dt className="t-help">Reference</dt><dd style={{ margin: 0 }}>{booking.booking_reference}</dd>
              <dt className="t-help">Experiment</dt><dd style={{ margin: 0 }}>{booking.experiment_id ?? "—"}</dd>
              <dt className="t-help">Purpose</dt><dd style={{ margin: 0 }}>{booking.purpose || "—"}</dd>
              <dt className="t-help">Contact</dt><dd style={{ margin: 0 }}>{booking.contact_person || "—"}</dd>
              <dt className="t-help">Method</dt><dd style={{ margin: 0 }}>{booking.delivery_method}{booking.delivery_location_label ? ` · ${booking.delivery_location_label}` : ""}</dd>
            </dl>
          </div>

          {booking.return_record?.issues_reported ? (
            <div className="t-card">
              <div className="t-label">Issues reported on return</div>
              <p style={{ margin: "8px 0 0", fontSize: 13.5 }}>{booking.return_record.issues_reported}</p>
            </div>
          ) : null}

          {booking.preparation ? (
            <div className="t-card">
              <div className="t-label">Preparation checklist · {booking.preparation.outcome}</div>
              <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13, lineHeight: 1.8 }}>
                {booking.preparation.checklist.map((item, i) => <li key={i}>{item.ok ? "✓" : "✗"} {item.label}</li>)}
              </ul>
              {booking.preparation.notes ? <p className="t-help" style={{ margin: "8px 0 0" }}>{booking.preparation.notes}</p> : null}
            </div>
          ) : null}

          {booking.dispatch ? (
            <div className="t-card">
              <div className="t-label">Dispatch</div>
              <p style={{ margin: "8px 0 0", fontSize: 13.5 }}>
                {booking.dispatch.method}{booking.dispatch.tracking_reference ? <> · <strong>{booking.dispatch.tracking_reference}</strong></> : null}
                {booking.dispatch.dispatched_at ? <> · {new Date(booking.dispatch.dispatched_at).toLocaleString()}</> : null}
              </p>
            </div>
          ) : null}

          {booking.hub_notes ? (
            <div className="t-card">
              <div className="t-label">Hub notes</div>
              <pre style={{ whiteSpace: "pre-wrap", margin: "8px 0 0", fontSize: 12.5, fontFamily: "var(--font-body)" }}>{booking.hub_notes}</pre>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function ReturnForm({ busy, onCancel, onSubmit }: { busy: boolean; onCancel: () => void; onSubmit: (method: string, issues: string) => void }) {
  const [method, setMethod] = useState<"collection" | "drop_off">("collection");
  const [issues, setIssues] = useState("");
  return (
    <form className="t-card" style={{ gap: 12, marginBottom: 18 }} onSubmit={(e: FormEvent) => { e.preventDefault(); onSubmit(method, issues.trim()); }}>
      <div className="t-label">Request return</div>
      <div className="t-chip-row" role="radiogroup" aria-label="Return method">
        {(["collection", "drop_off"] as const).map((option) => (
          <button key={option} type="button" role="radio" aria-checked={method === option} className={`t-chip${method === option ? " t-chip--lime" : ""}`} onClick={() => setMethod(option)}>
            {option === "collection" ? "Hub collects" : "We drop it off"}
          </button>
        ))}
      </div>
      <div className="t-field">
        <label className="t-label" htmlFor="return-issues">Known issues <span className="t-help" style={{ display: "inline" }}>(optional)</span></label>
        <input id="return-issues" className="t-input" maxLength={300} placeholder="All components returned; one stopwatch battery weak" value={issues} onChange={(e) => setIssues(e.target.value)} />
      </div>
      <div style={{ display: "flex", gap: 10 }}>
        <button type="submit" className="t-btn" disabled={busy}>Request return →</button>
        <button type="button" className="t-btn t-btn--ghost" onClick={onCancel}>Never mind</button>
      </div>
    </form>
  );
}

function IssueReportForm({ busy, onCancel, onSubmit }: { busy: boolean; onCancel: () => void; onSubmit: (payload: { exception_type: string; severity: string; description: string }) => void }) {
  const [type, setType] = useState("missing_component");
  const [severity, setSeverity] = useState("medium");
  const [description, setDescription] = useState("");
  return (
    <form className="t-card" style={{ gap: 12, marginBottom: 18 }} onSubmit={(e: FormEvent) => { e.preventDefault(); onSubmit({ exception_type: type, severity, description: description.trim() }); }}>
      <div className="t-label">Report an issue</div>
      <div className="t-grid-2" style={{ gap: 10 }}>
        <div className="t-field">
          <label className="t-label" htmlFor="issue-type">Type</label>
          <select id="issue-type" className="t-input" value={type} onChange={(e) => setType(e.target.value)}>
            <option value="missing_component">Missing component</option>
            <option value="kit_damaged">Kit damaged</option>
            <option value="unsafe_material">Unsafe material</option>
            <option value="delivery_delay">Delivery delayed</option>
            <option value="kit_unavailable">Kit unavailable</option>
          </select>
        </div>
        <div className="t-field">
          <label className="t-label" htmlFor="issue-severity">Severity</label>
          <select id="issue-severity" className="t-input" value={severity} onChange={(e) => setSeverity(e.target.value)}>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
        </div>
      </div>
      <div className="t-field">
        <label className="t-label" htmlFor="issue-desc">What happened</label>
        <input id="issue-desc" className="t-input" required minLength={4} maxLength={400} placeholder="Bob set arrived with 2 of 3 masses" value={description} onChange={(e) => setDescription(e.target.value)} />
      </div>
      <div style={{ display: "flex", gap: 10 }}>
        <button type="submit" className="t-btn" disabled={busy}>Send to hub →</button>
        <button type="button" className="t-btn t-btn--ghost" onClick={onCancel}>Close</button>
      </div>
    </form>
  );
}
