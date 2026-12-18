import { request } from "@/lib/api";
import type {
  AdminOverview,
  BookingDetail,
  CatalogueResponse,
  EquipmentBooking,
  EquipmentException,
  EquipmentNotification,
  HubOverview,
  KitDetail,
  KitPassport,
  SchoolOverview,
} from "./equipment-types";

const SCH = "/api/v1/school/equipment";
const HUB = "/api/v1/hub";

function query(params: Record<string, string | number | undefined>): string {
  const sp = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") sp.set(key, String(value));
  }
  const out = sp.toString();
  return out ? `?${out}` : "";
}

// ---------- school ---------- //
export function schoolOverview() {
  return request<SchoolOverview>("GET", `${SCH}/overview`);
}

export function catalogue(filters: {
  subject?: string;
  grade?: number;
  search?: string;
  condition?: string;
  operational_status?: string;
  page?: number;
  page_size?: number;
} = {}) {
  return request<CatalogueResponse>(
    "GET",
    `${SCH}/catalogue${query({
      subject: filters.subject,
      grade: filters.grade,
      search: filters.search,
      condition: filters.condition,
      operational_status: filters.operational_status,
      page: filters.page,
      page_size: filters.page_size,
    })}`,
  );
}

export function getKit(kitId: string) {
  return request<KitDetail>("GET", `${SCH}/kits/${encodeURIComponent(kitId)}`);
}

export function checkKitAvailability(kitId: string, startAt: string, endAt: string) {
  return request<{ available: boolean; reason?: string; missing?: string[] }>(
    "GET",
    `${SCH}/kits/${encodeURIComponent(kitId)}/availability${query({ start_at: startAt, end_at: endAt })}`,
  );
}

export function createBooking(payload: {
  kit_id: string;
  start_at: string;
  end_at: string;
  experiment_id?: string | null;
  purpose: string;
  groups_count: number;
  delivery_method: "delivery" | "collection";
  delivery_location_id?: string | null;
  contact_person: string;
  special_requirements?: string | null;
  safety_acknowledged: boolean;
}) {
  return request<BookingDetail>("POST", `${SCH}/bookings`, payload);
}

export function listMyBookings(status?: string) {
  return request<{ items: EquipmentBooking[] }>(
    "GET",
    `${SCH}/bookings${query({ status })}`,
  );
}

export function getMyBooking(bookingId: string) {
  return request<BookingDetail>("GET", `${SCH}/bookings/${encodeURIComponent(bookingId)}`);
}

export function cancelMyBooking(bookingId: string, reason?: string) {
  return request<BookingDetail>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/cancel`,
    { reason: reason ?? null },
  );
}

export function acceptAlternative(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/accept-alternative`,
  );
}

export function confirmReceipt(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/confirm-receipt`,
  );
}

export function startUse(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/start-use`,
  );
}

export function requestReturn(bookingId: string, payload: { receipt_method: string; issues_reported?: string | null }) {
  return request<BookingDetail>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/return-request`,
    payload,
  );
}

export function reportIssue(
  bookingId: string,
  payload: { exception_type: string; severity: string; description: string },
) {
  return request<{ exception_id: string; status: string; severity: string }>(
    "POST",
    `${SCH}/bookings/${encodeURIComponent(bookingId)}/report-issue`,
    payload,
  );
}

export function schoolNotifications(unreadOnly = false) {
  return request<EquipmentNotification[]>(
    "GET",
    `${SCH}/notifications${query({ unread_only: unreadOnly ? "true" : undefined })}`,
  );
}

export function markSchoolNotificationRead(id: string) {
  return request<void>("POST", `${SCH}/notifications/${encodeURIComponent(id)}/read`);
}

export function adminOverview() {
  return request<AdminOverview>("GET", `${SCH}/admin/overview`);
}

export function adminAddLocation(payload: { label: string; address: Record<string, unknown>; is_default: boolean }) {
  return request<{ location_id: string; label: string; address: Record<string, unknown>; is_default: boolean }>(
    "POST",
    `${SCH}/admin/locations`,
    payload,
  );
}

// ---------- hub ---------- //
export function hubOverview() {
  return request<HubOverview>("GET", `${HUB}/overview`);
}

export function hubInventory() {
  return request<Array<{
    kit_id: string;
    kit_code: string;
    catalogue_code: string;
    name: string;
    subject: string;
    condition: string;
    inspection_status: string;
    operational_status: string;
    hub_id: string;
    is_demo: boolean;
    component_count: number;
  }>>("GET", `${HUB}/inventory`);
}

export function hubKitPassport(kitId: string) {
  return request<KitPassport>("GET", `${HUB}/inventory/${encodeURIComponent(kitId)}`);
}

export function hubBookingRequests() {
  return request<EquipmentBooking[]>("GET", `${HUB}/booking-requests`);
}

export function getHubBooking(bookingId: string) {
  return request<BookingDetail>("GET", `${HUB}/bookings/${encodeURIComponent(bookingId)}`);
}

export function approveBooking(bookingId: string) {
  return request<BookingDetail>("POST", `${HUB}/bookings/${encodeURIComponent(bookingId)}/approve`);
}

export function rejectBooking(bookingId: string, reason: string) {
  return request<BookingDetail>("POST", `${HUB}/bookings/${encodeURIComponent(bookingId)}/reject`, { reason });
}

export function proposeAlternative(
  bookingId: string,
  payload: { start_at: string; end_at: string; kit_id?: string | null; note?: string | null },
) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/propose-alternative`,
    payload,
  );
}

export function startPreparation(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/start-preparation`,
  );
}

export function completePreparation(
  bookingId: string,
  checklist: Array<{ label: string; ok: boolean }>,
  notes?: string,
) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/complete-preparation`,
    { checklist, notes: notes ?? null },
  );
}

export function dispatchBooking(
  bookingId: string,
  payload: { method: "courier" | "collection" | "self"; tracking_reference?: string | null; expected_delivery_at?: string | null },
) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/dispatch`,
    payload,
  );
}

export function markReturnInTransit(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/return-in-transit`,
  );
}

export function confirmReturn(bookingId: string) {
  return request<BookingDetail>(
    "POST",
    `${HUB}/bookings/${encodeURIComponent(bookingId)}/confirm-return`,
  );
}

export function inspectKit(
  kitId: string,
  payload: {
    inspection_type: "pre_dispatch" | "return" | "periodic";
    outcome: "passed" | "failed" | "needs_maintenance";
    checklist?: Array<{ label: string; ok: boolean }>;
    damage_notes?: string | null;
    missing_component_notes?: string | null;
    cleaning_status?: "clean" | "needs_cleaning" | "in_progress";
    booking_id?: string | null;
  },
) {
  return request<KitPassport>("POST", `${HUB}/kits/${encodeURIComponent(kitId)}/inspections`, payload);
}

export function recordMaintenance(
  kitId: string,
  payload: {
    maintenance_type: "cleaning" | "repair" | "replacement" | "inspection_fix" | "other";
    description: string;
    status: "planned" | "in_progress" | "completed";
    next_review_at?: string | null;
  },
) {
  return request<{ maintenance_id: string; status: string }>(
    "POST",
    `${HUB}/kits/${encodeURIComponent(kitId)}/maintenance`,
    payload,
  );
}

export function listExceptions(status?: string) {
  return request<EquipmentException[]>(
    "GET",
    `${HUB}/exceptions${query({ status })}`,
  );
}

export function resolveException(exceptionId: string, resolution: string) {
  return request<{ exception_id: string; status: string }>(
    "POST",
    `${HUB}/exceptions/${encodeURIComponent(exceptionId)}/resolve`,
    { resolution },
  );
}

export function hubNotifications(unreadOnly = false) {
  return request<EquipmentNotification[]>(
    "GET",
    `${HUB}/notifications${query({ unread_only: unreadOnly ? "true" : undefined })}`,
  );
}
