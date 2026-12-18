"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ApiError } from "@/lib/api";
import { listMyBookings } from "@/lib/equipment/equipment-api";
import type { BookingStatus, EquipmentBooking } from "@/lib/equipment/equipment-types";
import { EmptyState, ErrorState, LoadingState, StatusBadge } from "@/components/common/States";

const STATUS_FILTERS: Array<{ key: "all" | BookingStatus; label: string }> = [
  { key: "all", label: "All" },
  { key: "requested", label: "Requested" },
  { key: "under_review", label: "Under review" },
  { key: "alternative_proposed", label: "Alternative" },
  { key: "approved", label: "Approved" },
  { key: "dispatched", label: "Dispatched" },
  { key: "return_requested", label: "Return requested" },
  { key: "completed", label: "Completed" },
];

export default function MyBookingsPage() {
  const [bookings, setBookings] = useState<EquipmentBooking[] | null>(null);
  const [filter, setFilter] = useState<(typeof STATUS_FILTERS)[number]["key"]>("all");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setError(null);
    listMyBookings(filter === "all" ? undefined : filter)
      .then((data) => setBookings(data.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load your bookings."));
  }, [filter]);

  useEffect(load, [load]);

  return (
    <div className="t-content" style={{ maxWidth: 1100 }}>
      <div className="t-section-head" style={{ marginBottom: 10 }}>
        <div>
          <span className="subject-pill">My bookings</span>
          <h1 className="subject-title" style={{ fontSize: "clamp(28px, 4vw, 42px)", marginTop: 8 }}>
            YOUR <span className="accent">BOOKINGS</span>
          </h1>
          <p className="t-help" style={{ margin: "8px 0 0" }}>Every request you have made and where it stands — from submission to inspection.</p>
        </div>
        <Link className="t-btn" href="/school/equipment/catalogue">+ New booking</Link>
      </div>

      <div className="t-chip-row" role="group" aria-label="Filter by status" style={{ marginBottom: 14 }}>
        {STATUS_FILTERS.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`t-chip${filter === item.key ? " t-chip--lime" : ""}`}
            aria-pressed={filter === item.key}
            onClick={() => setFilter(item.key)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error ? (
        <ErrorState title="Bookings unavailable" message={error} onRetry={load} />
      ) : !bookings ? (
        <LoadingState label="Loading your bookings…" />
      ) : bookings.length === 0 ? (
        <EmptyState
          title="Nothing here yet"
          sub="When you request a kit, it lands here with its full lifecycle status."
          action={<Link className="t-btn" href="/school/equipment/catalogue">Browse the catalogue →</Link>}
        />
      ) : (
        <div className="t-table-wrap">
          <table className="t-table">
            <thead>
              <tr><th>Reference</th><th>Kit</th><th>Dates</th><th>Status</th><th>Method</th><th></th></tr>
            </thead>
            <tbody>
              {bookings.map((booking) => (
                <tr key={booking.booking_id}>
                  <td><strong>{booking.booking_reference}</strong>{booking.is_overdue ? <div className="t-help" style={{ color: "#b91c1c" }}>OVERDUE</div> : null}</td>
                  <td>{booking.kit_name}<div className="t-help">{booking.kit_code}</div></td>
                  <td style={{ whiteSpace: "nowrap" }}>{booking.start_at ? new Date(booking.start_at).toLocaleDateString() : "—"} → {booking.end_at ? new Date(booking.end_at).toLocaleDateString() : "—"}</td>
                  <td><StatusBadge status={booking.status} /></td>
                  <td>{booking.delivery_method}</td>
                  <td><Link className="t-btn t-btn--ghost t-btn--sm" href={`/school/equipment/bookings/${booking.booking_id}`}>Timeline →</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
