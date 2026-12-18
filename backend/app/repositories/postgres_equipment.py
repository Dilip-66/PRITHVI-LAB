"""PostgreSQL persistence for the Shared Equipment Resource Network.

Rows are returned as plain dicts — the equipment domain is read-heavy
and aggregation-shaped; the domain invariants (state machine, availability
rules) live in app.models.equipment and app.services.equipment_application.
"""

from collections.abc import Sequence
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb


def _rows(cursor) -> list[dict[str, Any]]:
    columns = [col.name for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(f"{field_name} must be a UUID.")
    return value


def _json(value: Any) -> Jsonb:
    if value is None:
        return Jsonb(None)
    return Jsonb(value)


CONFIRMED_STATUSES = (
    "approved", "preparing", "ready_for_collection", "dispatched",
    "received", "in_use", "return_requested", "return_in_transit",
)


class PostgresEquipmentRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    # ---------------- schools / hubs / memberships ---------------- #
    def get_school(self, school_id: UUID) -> dict | None:
        _require_uuid(school_id, "school_id")
        cursor = self._connection.execute(
            "SELECT * FROM public.schools WHERE school_id = %s",
            (school_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def get_hub(self, hub_id: UUID) -> dict | None:
        _require_uuid(hub_id, "hub_id")
        cursor = self._connection.execute(
            """
            SELECT h.*, c.name AS cluster_name, c.region AS cluster_region
              FROM public.equipment_hubs h
              LEFT JOIN public.hub_clusters c ON c.cluster_id = h.cluster_id
             WHERE h.hub_id = %s
            """,
            (hub_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def school_membership_for(self, actor_id: UUID) -> dict | None:
        _require_uuid(actor_id, "actor_id")
        cursor = self._connection.execute(
            """
            SELECT m.*, s.name AS school_name, s.cluster_id AS school_cluster_id
              FROM public.school_memberships m
              JOIN public.schools s ON s.school_id = m.school_id
             WHERE m.actor_id = %s AND m.status = 'active' AND s.is_active
             ORDER BY CASE m.role WHEN 'admin' THEN 0 ELSE 1 END, m.created_at ASC
             LIMIT 1
            """,
            (actor_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def school_memberships(self, school_id: UUID) -> list[dict[str, Any]]:
        _require_uuid(school_id, "school_id")
        cursor = self._connection.execute(
            """
            SELECT m.*, a.display_name, a.actor_type
              FROM public.school_memberships m
              JOIN public.actors a ON a.actor_id = m.actor_id
             WHERE m.school_id = %s AND m.status = 'active'
             ORDER BY CASE m.role WHEN 'admin' THEN 0 ELSE 1 END, m.created_at ASC
            """,
            (school_id,),
        )
        return _rows(cursor)

    def hub_memberships_for(self, actor_id: UUID) -> list[dict[str, Any]]:
        _require_uuid(actor_id, "actor_id")
        cursor = self._connection.execute(
            """
            SELECT m.*, h.name AS hub_name, h.is_active AS hub_is_active
              FROM public.hub_memberships m
              JOIN public.equipment_hubs h ON h.hub_id = m.hub_id
             WHERE m.actor_id = %s AND m.status = 'active'
             ORDER BY m.created_at ASC
            """,
            (actor_id,),
        )
        return _rows(cursor)

    def hub_member_actor_ids(self, hub_id: UUID) -> list[UUID]:
        _require_uuid(hub_id, "hub_id")
        cursor = self._connection.execute(
            """
            SELECT actor_id FROM public.hub_memberships
             WHERE hub_id = %s AND status = 'active'
            """,
            (hub_id,),
        )
        return [row[0] for row in cursor.fetchall()]

    def school_locations(self, school_id: UUID) -> list[dict[str, Any]]:
        _require_uuid(school_id, "school_id")
        cursor = self._connection.execute(
            """
            SELECT * FROM public.school_locations
             WHERE school_id = %s AND is_active
             ORDER BY is_default DESC, created_at ASC
            """,
            (school_id,),
        )
        return _rows(cursor)

    def get_location(self, location_id: UUID) -> dict | None:
        cursor = self._connection.execute(
            "SELECT * FROM public.school_locations WHERE location_id = %s",
            (location_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def insert_location(self, *, school_id: UUID, label: str, address: dict, is_default: bool) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.school_locations (school_id, label, address, is_default)
            VALUES (%s, %s, %s, %s)
            RETURNING *
            """,
            (school_id, label, _json(address), is_default),
        )
        return _rows(cursor)[0]

    # ---------------- kits ---------------- #
    def list_kits(
        self,
        *,
        subject: str | None,
        grade: int | None,
        search: str | None,
        hub_id: UUID | None,
        condition: str | None,
        operational_status: str | None,
        page: int,
        page_size: int,
    ) -> tuple[list[dict[str, Any]], int]:
        clauses = ["1 = 1"]
        params: list[Any] = []

        if subject:
            clauses.append("k.subject = %s")
            params.append(subject)
        if grade is not None:
            clauses.append("(k.grade_min IS NULL OR k.grade_min <= %s) AND (k.grade_max IS NULL OR k.grade_max >= %s)")
            params.extend([grade, grade])
        if search:
            clauses.append(
                "(k.name ILIKE %s OR k.description ILIKE %s OR k.kit_code ILIKE %s OR k.catalogue_code ILIKE %s OR k.tags::text ILIKE %s)"
            )
            needle = f"%{search}%"
            params.extend([needle, needle, needle, needle, needle])
        if hub_id:
            clauses.append("k.hub_id = %s")
            params.append(hub_id)
        if condition:
            clauses.append("k.condition = %s")
            params.append(condition)
        if operational_status:
            clauses.append("k.operational_status = %s")
            params.append(operational_status)

        where = " AND ".join(clauses)

        cursor = self._connection.execute(
            f"SELECT count(*) FROM public.equipment_kits k WHERE {where}",
            params,
        )
        total = int(cursor.fetchone()[0])

        offset = (max(page, 1) - 1) * page_size
        cursor = self._connection.execute(
            f"""
            SELECT k.*,
                   h.name AS hub_name,
                   h.cluster_id AS hub_cluster_id,
                   c.name AS cluster_name,
                   c.region AS cluster_region,
                   (SELECT count(*) FROM public.equipment_components ec WHERE ec.kit_id = k.kit_id) AS component_count,
                   (SELECT count(*) FROM public.equipment_components ec
                     WHERE ec.kit_id = k.kit_id
                       AND ec.is_safety_critical
                       AND ec.quantity_present < ec.quantity_expected) AS missing_critical_count
              FROM public.equipment_kits k
              JOIN public.equipment_hubs h ON h.hub_id = k.hub_id
              LEFT JOIN public.hub_clusters c ON c.cluster_id = h.cluster_id
             WHERE {where}
             ORDER BY k.subject, k.name, k.kit_code
             LIMIT %s OFFSET %s
            """,
            (*params, page_size, offset),
        )
        return _rows(cursor), total

    def get_kit(self, kit_id: UUID, *, for_update: bool = False) -> dict | None:
        _require_uuid(kit_id, "kit_id")
        sql = """
            SELECT k.*,
                   h.name AS hub_name,
                   h.cluster_id AS hub_cluster_id,
                   c.name AS cluster_name,
                   c.region AS cluster_region
              FROM public.equipment_kits k
              JOIN public.equipment_hubs h ON h.hub_id = k.hub_id
              LEFT JOIN public.hub_clusters c ON c.cluster_id = h.cluster_id
             WHERE k.kit_id = %s
        """
        if for_update:
            sql += " FOR UPDATE OF k"
        cursor = self._connection.execute(sql, (kit_id,))
        rows = _rows(cursor)
        return rows[0] if rows else None

    def list_components(self, kit_id: UUID) -> list[dict[str, Any]]:
        _require_uuid(kit_id, "kit_id")
        cursor = self._connection.execute(
            """
            SELECT * FROM public.equipment_components
             WHERE kit_id = %s
             ORDER BY is_safety_critical DESC, component_code
            """,
            (kit_id,),
        )
        return _rows(cursor)

    def update_kit_status(
        self,
        kit_id: UUID,
        *,
        condition: str | None = None,
        inspection_status: str | None = None,
        operational_status: str | None = None,
        next_available_at: datetime | None = None,
    ) -> None:
        sets, params = [], []
        if condition is not None:
            sets.append("condition = %s")
            params.append(condition)
        if inspection_status is not None:
            sets.append("inspection_status = %s")
            params.append(inspection_status)
        if operational_status is not None:
            sets.append("operational_status = %s")
            params.append(operational_status)
        if next_available_at is not None:
            sets.append("next_available_at = %s")
            params.append(next_available_at)
        if not sets:
            return
        sets.append("updated_at = now()")
        params.append(kit_id)
        self._connection.execute(
            f"UPDATE public.equipment_kits SET {', '.join(sets)} WHERE kit_id = %s",
            params,
        )

    def list_kits_for_hub(self, hub_id: UUID) -> list[dict[str, Any]]:
        _require_uuid(hub_id, "hub_id")
        cursor = self._connection.execute(
            """
            SELECT k.*,
                   (SELECT count(*) FROM public.equipment_components ec WHERE ec.kit_id = k.kit_id) AS component_count
              FROM public.equipment_kits k
             WHERE k.hub_id = %s
             ORDER BY k.operational_status, k.subject, k.name
            """,
            (hub_id,),
        )
        return _rows(cursor)

    # ---------------- availability ---------------- #
    def maintenance_overlap(
        self,
        kit_id: UUID,
        start_at: datetime,
        end_at: datetime,
    ) -> bool:
        _require_uuid(kit_id, "kit_id")
        cursor = self._connection.execute(
            """
            SELECT 1 FROM public.kit_availability_blocks
             WHERE kit_id = %s
               AND tstzrange(starts_at, ends_at) && tstzrange(%s, %s)
             LIMIT 1
            """,
            (kit_id, start_at, end_at),
        )
        return cursor.fetchone() is not None

    def confirmed_overlap(
        self,
        kit_id: UUID,
        start_at: datetime,
        end_at: datetime,
        *,
        exclude_booking_id: UUID | None = None,
    ) -> bool:
        _require_uuid(kit_id, "kit_id")
        sql = """
            SELECT 1 FROM public.equipment_bookings
             WHERE kit_id = %s
               AND status = ANY(%s)
               AND tstzrange(start_at, end_at) && tstzrange(%s, %s)
        """
        params: list[Any] = [kit_id, list(CONFIRMED_STATUSES), start_at, end_at]
        if exclude_booking_id is not None:
            sql += " AND booking_id <> %s"
            params.append(exclude_booking_id)
        sql += " LIMIT 1"
        cursor = self._connection.execute(sql, params)
        return cursor.fetchone() is not None

    def blocking_booking_reason(self, kit_id: UUID) -> str | None:
        cursor = self._connection.execute(
            """
            SELECT status FROM public.equipment_bookings
             WHERE kit_id = %s AND status = ANY(%s)
             ORDER BY start_at ASC LIMIT 1
            """,
            (kit_id, list(CONFIRMED_STATUSES)),
        )
        row = cursor.fetchone()
        return row[0] if row else None

    # ---------------- bookings ---------------- #
    def create_booking(self, booking: dict[str, Any]) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.equipment_bookings (
                booking_reference, kit_id, school_id, requested_by, assigned_teacher_id,
                experiment_id, purpose, start_at, end_at, groups_count,
                delivery_method, delivery_location_id, contact_person,
                special_requirements, safety_acknowledged, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                booking["booking_reference"], booking["kit_id"], booking["school_id"],
                booking["requested_by"], booking.get("assigned_teacher_id"),
                booking.get("experiment_id"), booking.get("purpose", ""),
                booking["start_at"], booking["end_at"], booking.get("groups_count", 1),
                booking["delivery_method"], booking.get("delivery_location_id"),
                booking.get("contact_person", ""),
                booking.get("special_requirements"), booking.get("safety_acknowledged", False),
                booking.get("status", "requested"),
            ),
        )
        return _rows(cursor)[0]

    def get_booking(self, booking_id: UUID, *, for_update: bool = False) -> dict | None:
        _require_uuid(booking_id, "booking_id")
        sql = """
            SELECT b.*,
                   k.name AS kit_name, k.kit_code, k.catalogue_code, k.subject AS kit_subject,
                   k.hub_id AS kit_hub_id, k.condition AS kit_condition,
                   k.inspection_status AS kit_inspection_status,
                   k.operational_status AS kit_operational_status,
                   h.name AS hub_name,
                   s.name AS school_name,
                   sl.label AS delivery_location_label
              FROM public.equipment_bookings b
              JOIN public.equipment_kits k ON k.kit_id = b.kit_id
              JOIN public.equipment_hubs h ON h.hub_id = k.hub_id
              JOIN public.schools s ON s.school_id = b.school_id
              LEFT JOIN public.school_locations sl ON sl.location_id = b.delivery_location_id
             WHERE b.booking_id = %s
        """
        if for_update:
            sql += " FOR UPDATE OF b"
        cursor = self._connection.execute(sql, (booking_id,))
        rows = _rows(cursor)
        return rows[0] if rows else None

    def get_booking_by_reference(self, booking_reference: str) -> dict | None:
        cursor = self._connection.execute(
            "SELECT * FROM public.equipment_bookings WHERE booking_reference = %s",
            (booking_reference,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def append_booking_event(
        self,
        *,
        booking_id: UUID,
        actor_id: UUID,
        actor_role: str,
        previous_status: str | None,
        new_status: str,
        reason: str | None = None,
        metadata: dict | None = None,
    ) -> None:
        self._connection.execute(
            """
            INSERT INTO public.equipment_booking_events (
                booking_id, actor_id, actor_role, previous_status, new_status, reason, metadata
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                booking_id, actor_id, actor_role, previous_status, new_status,
                reason, _json(metadata or {}),
            ),
        )

    def list_booking_events(self, booking_id: UUID) -> list[dict[str, Any]]:
        cursor = self._connection.execute(
            """
            SELECT e.*, a.display_name AS actor_name
              FROM public.equipment_booking_events e
              JOIN public.actors a ON a.actor_id = e.actor_id
             WHERE e.booking_id = %s
             ORDER BY e.created_at, e.event_id
            """,
            (booking_id,),
        )
        return _rows(cursor)

    def set_booking_status(self, booking_id: UUID, status: str, *, hub_notes: str | None = None, cancellation_reason: str | None = None) -> None:
        sets = ["status = %s", "version = version + 1", "updated_at = now()"]
        params: list[Any] = [status]
        if hub_notes is not None:
            sets.append("hub_notes = %s")
            params.append(hub_notes)
        if cancellation_reason is not None:
            sets.append("cancellation_reason = %s")
            params.append(cancellation_reason)
        params.append(booking_id)
        self._connection.execute(
            f"UPDATE public.equipment_bookings SET {', '.join(sets)} WHERE booking_id = %s",
            params,
        )

    def set_booking_dates(self, booking_id: UUID, start_at: datetime, end_at: datetime) -> None:
        self._connection.execute(
            """
            UPDATE public.equipment_bookings
               SET start_at = %s, end_at = %s, version = version + 1, updated_at = now()
             WHERE booking_id = %s
            """,
            (start_at, end_at, booking_id),
        )

    def list_bookings(
        self,
        *,
        school_id: UUID | None = None,
        kit_id: UUID | None = None,
        hub_id: UUID | None = None,
        statuses: Sequence[str] | None = None,
        overdue_before: datetime | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> list[dict[str, Any]]:
        clauses = ["1 = 1"]
        params: list[Any] = []
        if school_id:
            clauses.append("b.school_id = %s")
            params.append(school_id)
        if kit_id:
            clauses.append("b.kit_id = %s")
            params.append(kit_id)
        if hub_id:
            clauses.append("k.hub_id = %s")
            params.append(hub_id)
        if statuses:
            clauses.append("b.status = ANY(%s)")
            params.append(list(statuses))
        if overdue_before is not None:
            clauses.append("b.end_at < %s")
            params.append(overdue_before)

        where = " AND ".join(clauses)
        offset = (max(page, 1) - 1) * page_size
        cursor = self._connection.execute(
            f"""
            SELECT b.*, k.name AS kit_name, k.kit_code, k.subject AS kit_subject,
                   k.condition AS kit_condition, k.inspection_status AS kit_inspection_status,
                   k.operational_status AS kit_operational_status,
                   h.name AS hub_name, s.name AS school_name
              FROM public.equipment_bookings b
              JOIN public.equipment_kits k ON k.kit_id = b.kit_id
              JOIN public.equipment_hubs h ON h.hub_id = k.hub_id
              JOIN public.schools s ON s.school_id = b.school_id
             WHERE {where}
             ORDER BY b.created_at DESC
             LIMIT %s OFFSET %s
            """,
            (*params, page_size, offset),
        )
        return _rows(cursor)

    # ---------------- preparation / dispatch / return ---------------- #
    def create_preparation(self, **fields) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.kit_preparation_records (
                kit_id, booking_id, prepared_by, checklist, outcome, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (booking_id) DO UPDATE
               SET checklist = EXCLUDED.checklist,
                   outcome = EXCLUDED.outcome,
                   notes = EXCLUDED.notes,
                   prepared_by = EXCLUDED.prepared_by,
                   created_at = now()
            RETURNING *
            """,
            (
                fields["kit_id"], fields["booking_id"], fields["prepared_by"],
                _json(fields.get("checklist", [])), fields["outcome"], fields.get("notes"),
            ),
        )
        return _rows(cursor)[0]

    def get_preparation(self, booking_id: UUID) -> dict | None:
        cursor = self._connection.execute(
            "SELECT * FROM public.kit_preparation_records WHERE booking_id = %s",
            (booking_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def create_dispatch(self, **fields) -> dict:
        self._connection.execute(
            """
            INSERT INTO public.equipment_dispatches (
                booking_id, kit_id, dispatched_by, method, tracking_reference, expected_delivery_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (booking_id) DO NOTHING
            """,
            (
                fields["booking_id"], fields["kit_id"], fields["dispatched_by"],
                fields.get("method", "courier"), fields.get("tracking_reference"),
                fields.get("expected_delivery_at"),
            ),
        )
        return self.get_dispatch(fields["booking_id"])

    def get_dispatch(self, booking_id: UUID) -> dict | None:
        cursor = self._connection.execute(
            "SELECT * FROM public.equipment_dispatches WHERE booking_id = %s",
            (booking_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    def create_return(self, **fields) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.equipment_returns (
                booking_id, kit_id, requested_by, receipt_method, issues_reported
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (booking_id) DO UPDATE
               SET receipt_method = EXCLUDED.receipt_method,
                   issues_reported = EXCLUDED.issues_reported,
                   updated_at = now()
            RETURNING *
            """,
            (
                fields["booking_id"], fields["kit_id"], fields["requested_by"],
                fields.get("receipt_method", "collection"), fields.get("issues_reported"),
            ),
        )
        return _rows(cursor)[0]

    def confirm_return_received(self, booking_id: UUID, *, received_by: UUID) -> dict:
        cursor = self._connection.execute(
            """
            UPDATE public.equipment_returns
               SET received_by = %s, received_at = now(), updated_at = now()
             WHERE booking_id = %s
             RETURNING *
            """,
            (received_by, booking_id),
        )
        rows = _rows(cursor)
        if rows:
            return rows[0]

        row = self._connection.execute(
            "SELECT kit_id FROM public.equipment_bookings WHERE booking_id = %s",
            (booking_id,),
        ).fetchone()
        return self.create_return(
            booking_id=booking_id,
            kit_id=row[0],
            requested_by=received_by,
            receipt_method="collection",
            issues_reported=None,
        )

    def get_return(self, booking_id: UUID) -> dict | None:
        cursor = self._connection.execute(
            "SELECT * FROM public.equipment_returns WHERE booking_id = %s",
            (booking_id,),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    # ---------------- inspections / maintenance / exceptions ---------------- #
    def create_inspection(self, **fields) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.kit_inspections (
                kit_id, booking_id, inspector_id, inspection_type, outcome,
                checklist, damage_notes, missing_component_notes, cleaning_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                fields["kit_id"], fields.get("booking_id"), fields["inspector_id"],
                fields.get("inspection_type", "return"), fields["outcome"],
                _json(fields.get("checklist", [])), fields.get("damage_notes"),
                fields.get("missing_component_notes"),
                fields.get("cleaning_status", "clean"),
            ),
        )
        return _rows(cursor)[0]

    def list_inspections(self, kit_id: UUID, limit: int = 10) -> list[dict[str, Any]]:
        cursor = self._connection.execute(
            """
            SELECT i.*, a.display_name AS inspector_name
              FROM public.kit_inspections i
              JOIN public.actors a ON a.actor_id = i.inspector_id
             WHERE i.kit_id = %s
             ORDER BY i.inspected_at DESC
             LIMIT %s
            """,
            (kit_id, limit),
        )
        return _rows(cursor)

    def create_maintenance(self, **fields) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.kit_maintenance_records (
                kit_id, created_by, maintenance_type, description, status,
                started_at, completed_at, next_review_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                fields["kit_id"], fields["created_by"], fields["maintenance_type"],
                fields["description"], fields.get("status", "planned"),
                fields.get("started_at"), fields.get("completed_at"), fields.get("next_review_at"),
            ),
        )
        return _rows(cursor)[0]

    def list_maintenance(self, kit_id: UUID, limit: int = 10) -> list[dict[str, Any]]:
        cursor = self._connection.execute(
            """
            SELECT * FROM public.kit_maintenance_records
             WHERE kit_id = %s
             ORDER BY created_at DESC
             LIMIT %s
            """,
            (kit_id, limit),
        )
        return _rows(cursor)

    def create_exception(self, **fields) -> dict:
        cursor = self._connection.execute(
            """
            INSERT INTO public.equipment_exceptions (
                kit_id, booking_id, exception_type, severity, description,
                status, reported_by, assigned_to
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (
                fields.get("kit_id"), fields.get("booking_id"), fields["exception_type"],
                fields["severity"], fields["description"], fields.get("status", "open"),
                fields["reported_by"], fields.get("assigned_to"),
            ),
        )
        return _rows(cursor)[0]

    def list_exceptions(
        self,
        *,
        hub_id: UUID | None = None,
        school_id: UUID | None = None,
        status: str | None = None,
        booking_id: UUID | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        clauses = ["1 = 1"]
        params: list[Any] = []
        if hub_id:
            clauses.append("(x.kit_id IN (SELECT kit_id FROM public.equipment_kits WHERE hub_id = %s) OR x.booking_id IN (SELECT booking_id FROM public.equipment_bookings b JOIN public.equipment_kits k ON k.kit_id = b.kit_id WHERE k.hub_id = %s))")
            params.extend([hub_id, hub_id])
        if school_id:
            clauses.append("x.booking_id IN (SELECT booking_id FROM public.equipment_bookings WHERE school_id = %s)")
            params.append(school_id)
        if status:
            clauses.append("x.status = %s")
            params.append(status)
        if booking_id:
            clauses.append("x.booking_id = %s")
            params.append(booking_id)
        where = " AND ".join(clauses)
        cursor = self._connection.execute(
            f"""
            SELECT x.*, a.display_name AS reporter_name, k.kit_code
              FROM public.equipment_exceptions x
              JOIN public.actors a ON a.actor_id = x.reported_by
              LEFT JOIN public.equipment_kits k ON k.kit_id = x.kit_id
             WHERE {where}
             ORDER BY CASE x.severity WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, x.created_at DESC
             LIMIT %s
            """,
            (*params, limit),
        )
        return _rows(cursor)

    def resolve_exception(self, exception_id: UUID, *, resolution: str, resolved_at: datetime) -> dict | None:
        cursor = self._connection.execute(
            """
            UPDATE public.equipment_exceptions
               SET status = 'resolved', resolution = %s, resolved_at = %s
             WHERE exception_id = %s AND status <> 'resolved'
             RETURNING *
            """,
            (resolution, resolved_at, exception_id),
        )
        rows = _rows(cursor)
        return rows[0] if rows else None

    # ---------------- inventory events / notifications ---------------- #
    def record_inventory_event(self, *, kit_id: UUID, actor_id: UUID | None, event_type: str, details: dict) -> None:
        self._connection.execute(
            """
            INSERT INTO public.kit_inventory_events (kit_id, actor_id, event_type, details)
            VALUES (%s, %s, %s, %s)
            """,
            (kit_id, actor_id, event_type, _json(details)),
        )

    def notify_actors(self, *, actor_ids: Sequence[UUID], kind: str, title: str, body: str | None,
                      booking_id: UUID | None, kit_id: UUID | None,
                      school_id: UUID | None = None, hub_id: UUID | None = None) -> None:
        for actor_id in actor_ids:
            self._connection.execute(
                """
                INSERT INTO public.equipment_notifications (
                    recipient_actor_id, school_id, hub_id, kind, title, body, booking_id, kit_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (actor_id, school_id, hub_id, kind, title, body, booking_id, kit_id),
            )

    def list_notifications(self, recipient_actor_id: UUID, *, unread_only: bool = False, limit: int = 30) -> list[dict[str, Any]]:
        sql = """
            SELECT n.*, b.booking_reference, k.name AS kit_name
              FROM public.equipment_notifications n
              LEFT JOIN public.equipment_bookings b ON b.booking_id = n.booking_id
              LEFT JOIN public.equipment_kits k ON k.kit_id = n.kit_id
             WHERE n.recipient_actor_id = %s
        """
        params: list[Any] = [recipient_actor_id]
        if unread_only:
            sql += " AND n.read_at IS NULL"
        sql += " ORDER BY n.created_at DESC LIMIT %s"
        params.append(limit)
        cursor = self._connection.execute(sql, params)
        return _rows(cursor)

    def mark_notification_read(self, notification_id: UUID, recipient_actor_id: UUID) -> None:
        self._connection.execute(
            """
            UPDATE public.equipment_notifications
               SET read_at = now()
             WHERE notification_id = %s AND recipient_actor_id = %s AND read_at IS NULL
            """,
            (notification_id, recipient_actor_id),
        )

    # ---------------- aggregates ---------------- #
    def school_overview(self, school_id: UUID) -> dict[str, Any]:
        _require_uuid(school_id, "school_id")
        cursor = self._connection.execute(
            """
            SELECT status, count(*) AS count,
                   count(*) FILTER (WHERE end_at < now() AND status IN ('received','in_use','return_requested','return_in_transit')) AS overdue_count
              FROM public.equipment_bookings
             WHERE school_id = %s
             GROUP BY status
            """,
            (school_id,),
        )
        counts: dict[str, int] = {}
        overdue = 0
        for row in cursor.fetchall():
            counts[row[0]] = row[1]
            overdue += row[2]
        return {"by_status": counts, "overdue": overdue}

    def hub_overview(self, hub_id: UUID) -> dict[str, Any]:
        _require_uuid(hub_id, "hub_id")
        cursor = self._connection.execute(
            """
            SELECT operational_status, count(*) FROM public.equipment_kits WHERE hub_id = %s GROUP BY operational_status
            """,
            (hub_id,),
        )
        operational = dict(cursor.fetchall())

        cursor = self._connection.execute(
            """
            SELECT inspection_status, count(*) FROM public.equipment_kits WHERE hub_id = %s GROUP BY inspection_status
            """,
            (hub_id,),
        )
        inspections = dict(cursor.fetchall())

        cursor = self._connection.execute(
            """
            SELECT count(*) FROM public.equipment_bookings b
             JOIN public.equipment_kits k ON k.kit_id = b.kit_id
             WHERE k.hub_id = %s AND b.status IN ('requested','under_review','alternative_proposed')
            """,
            (hub_id,),
        )
        pending_requests = int(cursor.fetchone()[0])

        cursor = self._connection.execute(
            """
            SELECT count(*) FROM public.equipment_bookings b
             JOIN public.equipment_kits k ON k.kit_id = b.kit_id
             WHERE k.hub_id = %s
               AND b.end_at < now()
               AND b.status IN ('received','in_use','return_requested','return_in_transit')
            """,
            (hub_id,),
        )
        overdue_returns = int(cursor.fetchone()[0])

        cursor = self._connection.execute(
            """
            SELECT count(*) FROM public.equipment_exceptions x
             WHERE x.status <> 'resolved'
               AND (x.kit_id IN (SELECT kit_id FROM public.equipment_kits WHERE hub_id = %s)
                    OR x.booking_id IN (SELECT b.booking_id FROM public.equipment_bookings b JOIN public.equipment_kits k ON k.kit_id = b.kit_id WHERE k.hub_id = %s))
            """,
            (hub_id, hub_id),
        )
        open_exceptions = int(cursor.fetchone()[0])

        cursor = self._connection.execute(
            "SELECT count(*) FROM public.equipment_kits WHERE hub_id = %s",
            (hub_id,),
        )
        total_kits = int(cursor.fetchone()[0])

        return {
            "total_kits": total_kits,
            "operational": operational,
            "inspection": inspections,
            "pending_requests": pending_requests,
            "overdue_returns": overdue_returns,
            "open_exceptions": open_exceptions,
        }
