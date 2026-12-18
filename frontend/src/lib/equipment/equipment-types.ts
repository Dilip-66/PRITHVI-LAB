export type EquipmentSubject = "physics" | "chemistry" | "mathematics";
export type KitCondition = "new" | "good" | "fair" | "damaged" | "unsafe";
export type InspectionStatus = "pending" | "passed" | "failed" | "expired";
export type OperationalStatus = "active" | "maintenance" | "retired";

export type BookingStatus =
  | "requested" | "under_review" | "alternative_proposed"
  | "approved" | "rejected"
  | "preparing" | "ready_for_collection"
  | "dispatched" | "received" | "in_use"
  | "return_requested" | "return_in_transit" | "returned"
  | "inspection_pending" | "completed"
  | "cancelled" | "exception";

export interface CatalogueKit {
  kit_id: string;
  kit_code: string;
  catalogue_code: string;
  name: string;
  description: string;
  subject: EquipmentSubject;
  grade_min: number | null;
  grade_max: number | null;
  supported_experiments: string[];
  tags: string[];
  hub_id: string;
  hub_name: string | null;
  cluster_name: string | null;
  cluster_region: string | null;
  is_available: boolean;
  availability_reason: string | null;
  next_available_at: string | null;
  condition: KitCondition;
  inspection_status: InspectionStatus;
  operational_status: OperationalStatus;
  component_count: number;
  missing_critical_count: number;
  is_demo: boolean;
}

export interface CatalogueResponse {
  items: CatalogueKit[];
  total: number;
  page: number;
  page_size: number;
}

export interface KitComponent {
  component_id: string;
  component_code: string;
  name: string;
  quantity_expected: number;
  quantity_present: number;
  condition: KitCondition;
  is_safety_critical: boolean;
  notes: string | null;
}

export interface KitInspection {
  inspection_id: string;
  inspector_name: string | null;
  inspection_type: string;
  outcome: string;
  cleaning_status: string;
  damage_notes: string | null;
  missing_component_notes: string | null;
  inspected_at: string | null;
}

export interface KitDetail extends Omit<CatalogueKit, "component_count" | "missing_critical_count"> {
  safety_requirements: string[];
  operating_instructions: string[];
  components: KitComponent[];
  inspections: KitInspection[];
  blocking_booking_status: string | null;
}

export interface KitMaintenance {
  maintenance_id: string;
  maintenance_type: string;
  description: string;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  next_review_at: string | null;
  created_at: string;
}

export interface KitPassport extends KitDetail {
  hub_role: string | null;
  blocking_reason: string | null;
  maintenance: KitMaintenance[];
  bookings: EquipmentBooking[];
  total_bookings: number;
}

export interface BookingEvent {
  event_id: string;
  actor_role: string;
  actor_name: string | null;
  previous_status: string | null;
  new_status: string;
  reason: string | null;
  created_at: string | null;
}

export interface EquipmentBooking {
  booking_id: string;
  booking_reference: string;
  kit_id: string;
  kit_name: string | null;
  kit_code: string | null;
  kit_subject: string | null;
  kit_condition: string | null;
  kit_inspection_status: string | null;
  hub_name: string | null;
  school_name: string | null;
  experiment_id: string | null;
  purpose: string;
  start_at: string | null;
  end_at: string | null;
  groups_count: number;
  delivery_method: "delivery" | "collection";
  delivery_location_id: string | null;
  delivery_location_label: string | null;
  contact_person: string;
  special_requirements: string | null;
  safety_acknowledged: boolean;
  status: BookingStatus;
  hub_notes: string | null;
  cancellation_reason: string | null;
  version: number;
  created_at: string | null;
  updated_at: string | null;
  is_overdue: boolean;
}

export interface BookingDetail extends EquipmentBooking {
  events: BookingEvent[];
  preparation: {
    preparation_id: string;
    outcome: string;
    checklist: Array<{ label: string; ok: boolean }>;
    notes: string | null;
    created_at: string | null;
  } | null;
  dispatch: {
    dispatch_id: string;
    method: string;
    tracking_reference: string | null;
    dispatched_at: string | null;
    expected_delivery_at: string | null;
  } | null;
  return_record: {
    return_id: string;
    receipt_method: string;
    issues_reported: string | null;
    requested_at: string | null;
    received_by: string | null;
    received_at: string | null;
  } | null;
}

export interface SchoolOverview {
  metrics: {
    active_bookings: number;
    awaiting_confirmation: number;
    in_transit: number;
    due_for_return: number;
    overdue: number;
    alternative_proposed: number;
    open_exceptions: number;
  };
  current_bookings: EquipmentBooking[];
  recent_bookings: EquipmentBooking[];
  recommended_kits: Array<{
    kit_id: string;
    kit_code: string;
    name: string;
    subject: string;
    supported_experiments: string[];
    is_available: boolean;
    hub_name: string | null;
  }>;
}

export interface HubOverview {
  hubs: Array<{ hub_id: string; hub_name: string | null; role: string | null }>;
  metrics: {
    total_kits: number;
    available: number;
    overdue_returns: number;
    open_exceptions: number;
    operational: Record<string, number>;
    inspection: Record<string, number>;
    pending_requests: number;
  };
  pending_requests: EquipmentBooking[];
}

export interface EquipmentException {
  exception_id: string;
  kit_id: string | null;
  kit_code: string | null;
  booking_id: string | null;
  exception_type: string;
  severity: "low" | "medium" | "high" | "critical";
  description: string;
  status: string;
  reporter_name: string | null;
  assigned_to: string | null;
  resolution: string | null;
  created_at: string | null;
  resolved_at: string | null;
}

export interface EquipmentNotification {
  notification_id: string;
  kind: string;
  title: string;
  body: string | null;
  booking_id: string | null;
  booking_reference: string | null;
  kit_name: string | null;
  read_at: string | null;
  created_at: string | null;
}

export interface AdminOverview {
  school_name: string;
  staff: Array<{
    membership_id: string;
    actor_id: string;
    display_name: string | null;
    role: string;
    created_at: string | null;
  }>;
  locations: Array<{
    location_id: string;
    label: string;
    address: Record<string, unknown>;
    is_default: boolean;
  }>;
  utilisation: {
    total_bookings: number;
    by_status: Record<string, number>;
  };
}
