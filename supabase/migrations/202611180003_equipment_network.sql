-- PRITHVI LAB
-- Shared Equipment Resource Network
--
-- A catalogue product and a physical kit are DIFFERENT assets:
--   * equipment_kits row = one physical kit (kit_code), placed at one hub.
--   * catalogue_code groups equivalent physical kits for browsing.
--
-- Identity rules (unchanged platform patterns):
--   * School identity derives from authenticated membership (school_memberships).
--   * Hub access derives from authenticated hub membership (hub_memberships).
--   * No authentication system is duplicated; actors are the existing
--     public.actors rows, resolved with the same Supabase bearer flow.
--   * No booking state change ever happens without an immutable event row.
--   * Confirmed inventory is protected by a database exclusion constraint
--     (no two confirmed reservations may overlap on the same kit).

BEGIN;

CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ============================================================
-- 1. GEOGRAPHIC CLUSTERS + HUBS
-- ============================================================

CREATE TABLE public.hub_clusters (
    cluster_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    region TEXT NOT NULL CHECK (length(trim(region)) > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE public.equipment_hubs (
    hub_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    cluster_id UUID
        REFERENCES public.hub_clusters(cluster_id) ON DELETE SET NULL,

    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    address JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX equipment_hubs_cluster_idx ON public.equipment_hubs (cluster_id);
CREATE INDEX equipment_hubs_active_idx ON public.equipment_hubs (is_active);

-- ============================================================
-- 2. SCHOOLS + MEMBERSHIPS + LOCATIONS
-- ============================================================

CREATE TABLE public.schools (
    school_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    cluster_id UUID
        REFERENCES public.hub_clusters(cluster_id) ON DELETE SET NULL,

    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    address JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX schools_cluster_idx ON public.schools (cluster_id);
CREATE INDEX schools_active_idx ON public.schools (is_active);

CREATE TABLE public.school_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    school_id UUID NOT NULL
        REFERENCES public.schools(school_id) ON DELETE CASCADE,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE CASCADE,

    role TEXT NOT NULL DEFAULT 'teacher'
        CHECK (role IN ('teacher', 'admin')),

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'removed')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT school_memberships_school_actor_unique
        UNIQUE (school_id, actor_id)
);

CREATE INDEX school_memberships_actor_idx ON public.school_memberships (actor_id, status);
CREATE INDEX school_memberships_school_idx ON public.school_memberships (school_id, status);

CREATE TABLE public.school_locations (
    location_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    school_id UUID NOT NULL
        REFERENCES public.schools(school_id) ON DELETE CASCADE,

    label TEXT NOT NULL CHECK (length(trim(label)) > 0),
    address JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX school_locations_school_idx ON public.school_locations (school_id, is_active);

-- ============================================================
-- 3. HUB MEMBERSHIPS
-- ============================================================

CREATE TABLE public.hub_memberships (
    membership_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    hub_id UUID NOT NULL
        REFERENCES public.equipment_hubs(hub_id) ON DELETE CASCADE,

    actor_id UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE CASCADE,

    role TEXT NOT NULL DEFAULT 'operator'
        CHECK (role IN ('operator', 'manager')),

    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'removed')),

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT hub_memberships_hub_actor_unique
        UNIQUE (hub_id, actor_id)
);

CREATE INDEX hub_memberships_actor_idx ON public.hub_memberships (actor_id, status);
CREATE INDEX hub_memberships_hub_idx ON public.hub_memberships (hub_id, status);

-- ============================================================
-- 4. PHYSICAL KITS + COMPONENTS
-- ============================================================

CREATE TABLE public.equipment_kits (
    kit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_code TEXT NOT NULL UNIQUE
        CHECK (length(trim(kit_code)) > 0),

    catalogue_code TEXT NOT NULL
        CHECK (length(trim(catalogue_code)) > 0),

    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT '',

    subject TEXT NOT NULL
        CHECK (subject IN ('physics', 'chemistry', 'mathematics')),

    grade_min SMALLINT CHECK (grade_min IS NULL OR grade_min BETWEEN 6 AND 12),
    grade_max SMALLINT CHECK (grade_max IS NULL OR grade_max BETWEEN 6 AND 12),

    supported_experiments JSONB NOT NULL DEFAULT '[]'::jsonb,
    safety_requirements JSONB NOT NULL DEFAULT '[]'::jsonb,
    operating_instructions JSONB NOT NULL DEFAULT '[]'::jsonb,
    tags JSONB NOT NULL DEFAULT '[]'::jsonb,

    hub_id UUID NOT NULL
        REFERENCES public.equipment_hubs(hub_id) ON DELETE RESTRICT,

    condition TEXT NOT NULL DEFAULT 'good'
        CHECK (condition IN ('new', 'good', 'fair', 'damaged', 'unsafe')),

    inspection_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (inspection_status IN ('pending', 'passed', 'failed', 'expired')),

    operational_status TEXT NOT NULL DEFAULT 'active'
        CHECK (operational_status IN ('active', 'maintenance', 'retired')),

    next_available_at TIMESTAMPTZ,

    is_demo BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT equipment_kits_grade_range CHECK (
        grade_min IS NULL OR grade_max IS NULL OR grade_max >= grade_min
    )
);

CREATE INDEX equipment_kits_subject_idx ON public.equipment_kits (subject, operational_status);
CREATE INDEX equipment_kits_hub_idx ON public.equipment_kits (hub_id, operational_status);
CREATE INDEX equipment_kits_catalogue_idx ON public.equipment_kits (catalogue_code);
CREATE INDEX equipment_kits_demo_idx ON public.equipment_kits (is_demo);

CREATE TABLE public.equipment_components (
    component_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE CASCADE,

    component_code TEXT NOT NULL
        CHECK (length(trim(component_code)) > 0),

    name TEXT NOT NULL CHECK (length(trim(name)) > 0),

    quantity_expected INTEGER NOT NULL CHECK (quantity_expected >= 0),
    quantity_present INTEGER NOT NULL CHECK (quantity_present >= 0),

    condition TEXT NOT NULL DEFAULT 'good'
        CHECK (condition IN ('new', 'good', 'fair', 'damaged', 'unsafe')),

    is_safety_critical BOOLEAN NOT NULL DEFAULT FALSE,
    notes TEXT,

    CONSTRAINT equipment_components_kit_code_unique
        UNIQUE (kit_id, component_code)
);

CREATE INDEX equipment_components_kit_idx ON public.equipment_components (kit_id);

-- ============================================================
-- 5. AVAILABILITY BLOCKS
-- ============================================================

CREATE TABLE public.kit_availability_blocks (
    block_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE CASCADE,

    reason TEXT NOT NULL
        CHECK (reason IN ('maintenance', 'closure', 'hold')),

    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    notes TEXT,

    created_by UUID NOT NULL REFERENCES public.actors(actor_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT kit_availability_blocks_order CHECK (ends_at > starts_at)
);

CREATE INDEX kit_availability_blocks_kit_idx
    ON public.kit_availability_blocks (kit_id, starts_at, ends_at);

-- ============================================================
-- 6. BOOKINGS
-- ============================================================

CREATE TABLE public.equipment_bookings (
    booking_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    booking_reference TEXT NOT NULL UNIQUE
        CHECK (length(trim(booking_reference)) > 0),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE RESTRICT,

    school_id UUID NOT NULL
        REFERENCES public.schools(school_id) ON DELETE RESTRICT,

    requested_by UUID NOT NULL
        REFERENCES public.actors(actor_id) ON DELETE RESTRICT,

    assigned_teacher_id UUID
        REFERENCES public.actors(actor_id) ON DELETE SET NULL,

    experiment_id TEXT,
    purpose TEXT NOT NULL DEFAULT '',

    start_at TIMESTAMPTZ NOT NULL,
    end_at TIMESTAMPTZ NOT NULL,

    groups_count SMALLINT NOT NULL DEFAULT 1 CHECK (groups_count >= 1),

    delivery_method TEXT NOT NULL
        CHECK (delivery_method IN ('delivery', 'collection')),

    delivery_location_id UUID
        REFERENCES public.school_locations(location_id) ON DELETE SET NULL,

    contact_person TEXT NOT NULL DEFAULT '',
    special_requirements TEXT,
    safety_acknowledged BOOLEAN NOT NULL DEFAULT FALSE,

    status TEXT NOT NULL DEFAULT 'requested'
        CHECK (status IN (
            'requested', 'under_review', 'alternative_proposed',
            'approved', 'rejected',
            'preparing', 'ready_for_collection',
            'dispatched', 'received', 'in_use',
            'return_requested', 'return_in_transit', 'returned',
            'inspection_pending', 'completed',
            'cancelled', 'exception'
        )),

    hub_notes TEXT,
    cancellation_reason TEXT,

    version INTEGER NOT NULL DEFAULT 1,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT equipment_bookings_order CHECK (end_at > start_at)
);

CREATE INDEX equipment_bookings_kit_idx ON public.equipment_bookings (kit_id, status);
CREATE INDEX equipment_bookings_school_idx ON public.equipment_bookings (school_id, created_at DESC);
CREATE INDEX equipment_bookings_status_idx ON public.equipment_bookings (status, start_at);

-- No two confirmed reservations may overlap on the same physical kit.
-- Waiting requests (requested / under_review / alternative_proposed)
-- deliberately do NOT reserve inventory. Enforced at database level with
-- an exclusion constraint; the application also checks transactionally.
ALTER TABLE public.equipment_bookings
    ADD CONSTRAINT equipment_bookings_confirmed_no_overlap
    EXCLUDE USING gist (
        kit_id WITH =,
        tstzrange(start_at, end_at) WITH &&
    ) WHERE (
        status IN (
            'approved', 'preparing', 'ready_for_collection', 'dispatched',
            'received', 'in_use', 'return_requested', 'return_in_transit'
        )
    );

CREATE TABLE public.equipment_booking_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    booking_id UUID NOT NULL
        REFERENCES public.equipment_bookings(booking_id) ON DELETE CASCADE,

    actor_id UUID NOT NULL REFERENCES public.actors(actor_id),
    actor_role TEXT NOT NULL,

    previous_status TEXT,
    new_status TEXT NOT NULL,

    reason TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX equipment_booking_events_booking_idx
    ON public.equipment_booking_events (booking_id, created_at);

-- ============================================================
-- 7. PREPARATION / DISPATCH / RETURN
-- ============================================================

CREATE TABLE public.kit_preparation_records (
    preparation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE RESTRICT,

    booking_id UUID NOT NULL UNIQUE
        REFERENCES public.equipment_bookings(booking_id) ON DELETE CASCADE,

    prepared_by UUID NOT NULL REFERENCES public.actors(actor_id),

    checklist JSONB NOT NULL DEFAULT '[]'::jsonb,
    outcome TEXT NOT NULL CHECK (outcome IN ('passed', 'needs_attention')),
    notes TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE public.equipment_dispatches (
    dispatch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    booking_id UUID NOT NULL UNIQUE
        REFERENCES public.equipment_bookings(booking_id) ON DELETE CASCADE,

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE RESTRICT,

    dispatched_by UUID NOT NULL REFERENCES public.actors(actor_id),

    method TEXT NOT NULL
        CHECK (method IN ('courier', 'collection', 'self')),

    tracking_reference TEXT,
    dispatched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expected_delivery_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE public.equipment_returns (
    return_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    booking_id UUID NOT NULL UNIQUE
        REFERENCES public.equipment_bookings(booking_id) ON DELETE CASCADE,

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE RESTRICT,

    requested_by UUID NOT NULL REFERENCES public.actors(actor_id),
    receipt_method TEXT NOT NULL
        CHECK (receipt_method IN ('collection', 'drop_off')),

    issues_reported TEXT,

    requested_at TIMESTAMPTZ NOT NULL DEFAULT now(),

    received_by UUID REFERENCES public.actors(actor_id),
    received_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ============================================================
-- 8. INSPECTIONS / MAINTENANCE / EXCEPTIONS / EVENTS / NOTIFICATIONS
-- ============================================================

CREATE TABLE public.kit_inspections (
    inspection_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE CASCADE,

    booking_id UUID
        REFERENCES public.equipment_bookings(booking_id) ON DELETE SET NULL,

    inspector_id UUID NOT NULL REFERENCES public.actors(actor_id),

    inspection_type TEXT NOT NULL
        CHECK (inspection_type IN ('pre_dispatch', 'return', 'periodic')),

    outcome TEXT NOT NULL
        CHECK (outcome IN ('passed', 'failed', 'needs_maintenance')),

    checklist JSONB NOT NULL DEFAULT '[]'::jsonb,
    damage_notes TEXT,
    missing_component_notes TEXT,

    cleaning_status TEXT NOT NULL DEFAULT 'clean'
        CHECK (cleaning_status IN ('clean', 'needs_cleaning', 'in_progress')),

    inspected_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX kit_inspections_kit_idx ON public.kit_inspections (kit_id, inspected_at DESC);

CREATE TABLE public.kit_maintenance_records (
    maintenance_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE CASCADE,

    created_by UUID NOT NULL REFERENCES public.actors(actor_id),

    maintenance_type TEXT NOT NULL
        CHECK (maintenance_type IN ('cleaning', 'repair', 'replacement', 'inspection_fix', 'other')),

    description TEXT NOT NULL CHECK (length(trim(description)) > 0),

    status TEXT NOT NULL DEFAULT 'planned'
        CHECK (status IN ('planned', 'in_progress', 'completed')),

    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    next_review_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX kit_maintenance_kit_idx ON public.kit_maintenance_records (kit_id, created_at DESC);

CREATE TABLE public.equipment_exceptions (
    exception_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID REFERENCES public.equipment_kits(kit_id) ON DELETE SET NULL,
    booking_id UUID REFERENCES public.equipment_bookings(booking_id) ON DELETE SET NULL,

    exception_type TEXT NOT NULL
        CHECK (exception_type IN (
            'kit_unavailable', 'kit_damaged', 'missing_component',
            'late_return', 'lost_kit', 'failed_inspection',
            'delivery_delay', 'school_cancellation', 'unsafe_material', 'hub_closure'
        )),

    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),

    description TEXT NOT NULL CHECK (length(trim(description)) > 0),

    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'acknowledged', 'resolved')),

    reported_by UUID NOT NULL REFERENCES public.actors(actor_id),
    assigned_to UUID REFERENCES public.actors(actor_id),

    resolution TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX equipment_exceptions_status_idx ON public.equipment_exceptions (status, severity);
CREATE INDEX equipment_exceptions_kit_idx ON public.equipment_exceptions (kit_id);

CREATE TABLE public.kit_inventory_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    kit_id UUID NOT NULL
        REFERENCES public.equipment_kits(kit_id) ON DELETE CASCADE,

    actor_id UUID REFERENCES public.actors(actor_id),

    event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0),
    details JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX kit_inventory_events_kit_idx ON public.kit_inventory_events (kit_id, created_at DESC);

CREATE TABLE public.equipment_notifications (
    notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    recipient_actor_id UUID NOT NULL REFERENCES public.actors(actor_id),

    school_id UUID REFERENCES public.schools(school_id) ON DELETE CASCADE,
    hub_id UUID REFERENCES public.equipment_hubs(hub_id) ON DELETE CASCADE,

    kind TEXT NOT NULL CHECK (length(trim(kind)) > 0),
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    body TEXT,

    booking_id UUID REFERENCES public.equipment_bookings(booking_id) ON DELETE SET NULL,
    kit_id UUID REFERENCES public.equipment_kits(kit_id) ON DELETE SET NULL,

    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX equipment_notifications_recipient_idx
    ON public.equipment_notifications (recipient_actor_id, created_at DESC);
CREATE INDEX equipment_notifications_unread_idx
    ON public.equipment_notifications (recipient_actor_id) WHERE read_at IS NULL;

-- ============================================================
-- 9. ROW LEVEL SECURITY (backend-mediated, consistent with the rest of the schema)
-- ============================================================

ALTER TABLE public.hub_clusters ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_hubs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.schools ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.school_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.school_locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.hub_memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_kits ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_components ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kit_availability_blocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_booking_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kit_preparation_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_dispatches ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_returns ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kit_inspections ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kit_maintenance_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_exceptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.kit_inventory_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.equipment_notifications ENABLE ROW LEVEL SECURITY;

COMMIT;
