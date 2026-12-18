"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { approveBooking, hubBookingRequests, rejectBooking } from "@/lib/equipment/equipment-api";
import type { EquipmentBooking } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

export default function HubRequestsPage() {
  const [requests, setRequests] = useState<EquipmentBooking[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [rejectingId, setRejectingId] = useState<string | null>(null);
  const [reason, setReason] = useState("");

  const load = () => {
    setError(null);
    hubBookingRequests()
      .then(setRequests)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load requests."));
  };

  useEffect(load, []);

  const approve = async (id: string) => {
    setBusyId(id);
    try {
      await approveBooking(id);
      setRequests((current) => (current ?? []).filter((r) => r.booking_id !== id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Approval failed.");
    } finally {
      setBusyId(null);
    }
  };

  const reject = async (id: string) => {
    if (reason.trim().length < 4) return;
    setBusyId(id);
    try {
      await rejectBooking(id, reason.trim());
      setRequests((current) => (current ?? []).filter((r) => r.booking_id !== id));
      setRejectingId(null);
      setReason("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Rejection failed.");
    } finally {
      setBusyId(null);
    }
  };

  if (error && !requests) {
    return <div className="t-content"><ErrorState title="Requests unavailable" message={error} onRetry={load} /></div>;
  }
  if (!requests) {
    return <div className="t-content"><LoadingState label="Opening the request queue…" /></div>;
  }

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <div className="t-section-head" style={{ marginBottom: 14 }}>
        <div>
          <span className="subject-pill">Booking requests</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            REVIEW THE <span className="accent">QUEUE</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>Approve, reject or propose alternative dates. Availability is re-checked at approval — never from the frontend alone.</p>
        </div>
      </div>

      {error ? (
        <div className="t-error" role="alert" style={{ padding: "10px 14px", marginBottom: 14 }}><p className="t-error-sub" style={{ margin: 0 }}>{error}</p></div>
      ) : null}

      {requests.length === 0 ? (
        <EmptyState
          title="Inbox zero"
          sub="No pending requests. Kits and their statuses live in Inventory."
          action={<Link className="t-btn" href="/hub/inventory">Review inventory →</Link>}
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
          {requests.map((booking) => (
            <article key={booking.booking_id} className="t-card" aria-label={booking.booking_reference}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                    <strong style={{ fontSize: 15 }}>{booking.booking_reference}</strong>
                    <StatusBadge status={booking.status} />
                    {booking.is_overdue ? <span className="t-chip" style={{ borderColor: "#dc2626", color: "#dc2626", fontSize: 10.5 }}>OVERDUE</span> : null}
                  </div>
                  <h2 className="t-card-title" style={{ fontSize: 18, marginTop: 6 }}>{booking.kit_name} <span className="t-help" style={{ fontWeight: 400 }}>({booking.kit_code})</span></h2>
                  <p className="t-help" style={{ margin: "4px 0 0" }}>
                    {booking.school_name} · {booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"} · {booking.groups_count} group{booking.groups_count === 1 ? "" : "s"} · {booking.delivery_method === "delivery" ? "Delivery to school" : "School collects"}
                  </p>
                  {booking.purpose ? <p className="t-help" style={{ margin: "4px 0 0" }}>Purpose: {booking.purpose}</p> : null}
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button type="button" className="t-btn t-btn--sm" disabled={busyId === booking.booking_id} onClick={() => approve(booking.booking_id)}>
                    {busyId === booking.booking_id ? "Working…" : "Approve"}
                  </button>
                  <button type="button" className="t-btn t-btn--ghost t-btn--sm" onClick={() => setRejectingId(rejectingId === booking.booking_id ? null : booking.booking_id)}>
                    Reject
                  </button>
                  <Link href={`/hub/requests/${booking.booking_id}`} className="t-btn t-btn--ghost t-btn--sm">Full review →</Link>
                </div>
              </div>
              {rejectingId === booking.booking_id ? (
                <div style={{ display: "flex", gap: 8, marginTop: 12, alignItems: "center", flexWrap: "wrap" }}>
                  <label className="t-label" htmlFor={`reject-${booking.booking_id}`} style={{ margin: 0 }}>Reason</label>
                  <input
                    id={`reject-${booking.booking_id}`}
                    className="t-input"
                    style={{ flex: "1 1 240px" }}
                    placeholder="Already reserved by another school…"
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    minLength={4}
                  />
                  <button type="button" className="t-btn t-btn--sm" disabled={reason.trim().length < 4 || busyId === booking.booking_id} onClick={() => reject(booking.booking_id)}>
                    Send rejection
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
