"""Shared Equipment Resource Network — application service.

Every booking transition is authenticated, role-checked, transactionally
locked, validated against the centralised state machine, and written
with an immutable event. Availability is checked server-side under row
lock; the database additionally forbids overlapping confirmed bookings.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.equipment import (
    CONFIRMED_STATUSES,
    BookingStatus,
    ensure_booking_transition,
)

_BOOKING_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
_REQUESTED = BookingStatus.REQUESTED.value
_RESERVED = frozenset(s.value for s in CONFIRMED_STATUSES)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _fmt_ts(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _booking_view(booking: dict, hub_name: str | None = None, school_name: str | None = None) -> dict:
    return {
        "booking_id": str(booking["booking_id"]),
        "booking_reference": booking["booking_reference"],
        "kit_id": str(booking["kit_id"]),
        "kit_name": booking.get("kit_name"),
        "kit_code": booking.get("kit_code"),
        "kit_subject": booking.get("kit_subject"),
        "kit_condition": booking.get("kit_condition"),
        "kit_inspection_status": booking.get("kit_inspection_status"),
        "hub_name": booking.get("hub_name", hub_name),
        "school_name": booking.get("school_name", school_name),
        "experiment_id": booking.get("experiment_id"),
        "purpose": booking.get("purpose", ""),
        "start_at": _fmt_ts(booking.get("start_at")),
        "end_at": _fmt_ts(booking.get("end_at")),
        "groups_count": booking.get("groups_count", 1),
        "delivery_method": booking.get("delivery_method"),
        "delivery_location_id": str(booking["delivery_location_id"]) if booking.get("delivery_location_id") else None,
        "delivery_location_label": booking.get("delivery_location_label"),
        "contact_person": booking.get("contact_person", ""),
        "special_requirements": booking.get("special_requirements"),
        "safety_acknowledged": bool(booking.get("safety_acknowledged")),
        "status": booking.get("status"),
        "hub_notes": booking.get("hub_notes"),
        "cancellation_reason": booking.get("cancellation_reason"),
        "version": booking.get("version", 1),
        "created_at": _fmt_ts(booking.get("created_at")),
        "updated_at": _fmt_ts(booking.get("updated_at")),
        "is_overdue": (
            booking.get("end_at") is not None
            and (booking["end_at"]) < _now()
            and booking.get("status") in {
                "received", "in_use", "return_requested", "return_in_transit",
            }
        ),
    }


class EquipmentApplicationService:
    def __init__(self, unit_of_work) -> None:
        self._uow = unit_of_work

    # ================= catalogue ================= #
    def catalogue(self, *, subject: str | None, grade: int | None, search: str | None,
                  hub_id: UUID | None, condition: str | None, operational_status: str | None,
                  page: int, page_size: int) -> dict:
        uow = self._uow
        page_size = max(1, min(page_size, 50))
        page = max(1, min(page, 1000))
        rows, total = uow.equipment.list_kits(
            subject=subject, grade=grade, search=search, hub_id=hub_id,
            condition=condition, operational_status=operational_status,
            page=page, page_size=page_size,
        )
        now = _now()
        probe_end = now + timedelta(days=1)
        items = []
        for kit in rows:
            availability = self._availability(kit, now, probe_end, check_now=True)
            items.append({
                "kit_id": str(kit["kit_id"]),
                "kit_code": kit["kit_code"],
                "catalogue_code": kit["catalogue_code"],
                "name": kit["name"],
                "description": kit["description"],
                "subject": kit["subject"],
                "grade_min": kit["grade_min"],
                "grade_max": kit["grade_max"],
                "supported_experiments": list(kit["supported_experiments"] or []),
                "tags": list(kit["tags"] or []),
                "hub_id": str(kit["hub_id"]),
                "hub_name": kit.get("hub_name"),
                "cluster_name": kit.get("cluster_name"),
                "cluster_region": kit.get("cluster_region"),
                "is_available": availability["available"],
                "availability_reason": availability.get("reason"),
                "next_available_at": _fmt_ts(kit.get("next_available_at")),
                "condition": kit["condition"],
                "inspection_status": kit["inspection_status"],
                "operational_status": kit["operational_status"],
                "component_count": kit.get("component_count", 0),
                "missing_critical_count": kit.get("missing_critical_count", 0),
                "is_demo": bool(kit["is_demo"]),
            })
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }

    def kit_detail(self, kit_id: UUID) -> dict:
        uow = self._uow
        kit = uow.equipment.get_kit(kit_id)
        if kit is None:
            raise NotFoundError("That kit does not exist.")
        components = uow.equipment.list_components(kit_id)
        inspections = uow.equipment.list_inspections(kit_id, limit=10)
        availability = self._availability(kit, _now(), _now() + timedelta(days=1), check_now=True)
        blocking = uow.equipment.blocking_booking_reason(kit_id)

        return {
            "kit_id": str(kit["kit_id"]),
            "kit_code": kit["kit_code"],
            "catalogue_code": kit["catalogue_code"],
            "name": kit["name"],
            "description": kit["description"],
            "subject": kit["subject"],
            "grade_min": kit["grade_min"],
            "grade_max": kit["grade_max"],
            "supported_experiments": list(kit["supported_experiments"] or []),
            "safety_requirements": list(kit["safety_requirements"] or []),
            "operating_instructions": list(kit["operating_instructions"] or []),
            "tags": list(kit["tags"] or []),
            "hub_id": str(kit["hub_id"]),
            "hub_name": kit.get("hub_name"),
            "cluster_name": kit.get("cluster_name"),
            "cluster_region": kit.get("cluster_region"),
            "condition": kit["condition"],
            "inspection_status": kit["inspection_status"],
            "operational_status": kit["operational_status"],
            "is_available": availability["available"],
            "availability_reason": availability.get("reason"),
            "blocking_booking_status": blocking,
            "next_available_at": _fmt_ts(kit.get("next_available_at")),
            "is_demo": bool(kit["is_demo"]),
            "components": [
                {
                    "component_id": str(c["component_id"]),
                    "component_code": c["component_code"],
                    "name": c["name"],
                    "quantity_expected": c["quantity_expected"],
                    "quantity_present": c["quantity_present"],
                    "condition": c["condition"],
                    "is_safety_critical": c["is_safety_critical"],
                    "notes": c["notes"],
                }
                for c in components
            ],
            "inspections": [
                {
                    "inspection_id": str(i["inspection_id"]),
                    "inspector_name": i.get("inspector_name"),
                    "inspection_type": i["inspection_type"],
                    "outcome": i["outcome"],
                    "cleaning_status": i["cleaning_status"],
                    "damage_notes": i["damage_notes"],
                    "missing_component_notes": i["missing_component_notes"],
                    "inspected_at": _fmt_ts(i["inspected_at"]),
                }
                for i in inspections
            ],
        }

    def check_availability(self, kit_id: UUID, start_at: datetime, end_at: datetime) -> dict:
        kit = self._uow.equipment.get_kit(kit_id)
        if kit is None:
            raise NotFoundError("That kit does not exist.")
        return self._availability(kit, start_at, end_at)

    def _availability(self, kit: dict, start_at: datetime, end_at: datetime, *, check_now: bool = False) -> dict:
        if end_at <= start_at:
            return {"available": False, "reason": "INVALID_PERIOD"}

        if kit["operational_status"] != "active":
            return {"available": False, "reason": "KIT_NOT_ACTIVE"}

        hub = self._uow.equipment.get_hub(kit["hub_id"])
        if hub is None or not hub["is_active"]:
            return {"available": False, "reason": "HUB_CLOSED"}

        if kit["inspection_status"] != "passed":
            return {"available": False, "reason": "INSPECTION_REQUIRED"}

        if kit["condition"] in ("damaged", "unsafe"):
            return {"available": False, "reason": "KIT_UNSAFE"}

        components = self._uow.equipment.list_components(kit["kit_id"])
        missing_critical = [
            c for c in components
            if c["is_safety_critical"] and c["quantity_present"] < c["quantity_expected"]
        ]
        if missing_critical:
            return {
                "available": False,
                "reason": "COMPONENTS_MISSING",
                "missing": [c["name"] for c in missing_critical],
            }

        if self._uow.equipment.maintenance_overlap(kit["kit_id"], start_at, end_at):
            return {"available": False, "reason": "MAINTENANCE_BLOCK"}

        if self._uow.equipment.confirmed_overlap(kit["kit_id"], start_at, end_at):
            return {"available": False, "reason": "ALREADY_RESERVED"}

        return {"available": True}

    # ================= schools ================= #
    def school_overview(self, ctx) -> dict:
        uow = self._uow
        overview = uow.equipment.school_overview(ctx.school_id)
        by_status = overview["by_status"]

        def count(*statuses) -> int:
            return sum(by_status.get(s, 0) for s in statuses)

        bookings = uow.equipment.list_bookings(
            school_id=ctx.school_id, page=1, page_size=100,
        )
        recommended = []
        for kit in uow.equipment.list_kits(
            subject=None, grade=None, search=None, hub_id=None,
            condition=None, operational_status="active", page=1, page_size=12,
        )[0]:
            supported = list(kit["supported_experiments"] or [])
            if not supported:
                continue
            availability = self._availability(kit, _now(), _now() + timedelta(days=1), check_now=True)
            recommended.append({
                "kit_id": str(kit["kit_id"]),
                "kit_code": kit["kit_code"],
                "name": kit["name"],
                "subject": kit["subject"],
                "supported_experiments": supported,
                "is_available": availability["available"],
                "hub_name": kit.get("hub_name"),
            })
            if len(recommended) >= 6:
                break

        return {
            "metrics": {
                "active_bookings": count(*_RESERVED),
                "awaiting_confirmation": count("requested", "under_review"),
                "in_transit": count("dispatched"),
                "due_for_return": count("received", "in_use", "return_requested"),
                "overdue": overview["overdue"],
                "alternative_proposed": count("alternative_proposed"),
                "open_exceptions": len(uow.equipment.list_exceptions(school_id=ctx.school_id, status="open", limit=50))
                + len(uow.equipment.list_exceptions(school_id=ctx.school_id, status="acknowledged", limit=50)),
            },
            "current_bookings": [
                _booking_view(b) for b in bookings if b["status"] in _RESERVED
            ][:6],
            "recent_bookings": [_booking_view(b) for b in bookings[:8]],
            "recommended_kits": recommended,
        }

    # ================= bookings ================= #
    def create_booking(
        self, ctx, *, kit_id: UUID, start_at: datetime, end_at: datetime,
        experiment_id: str | None, purpose: str, groups_count: int,
        delivery_method: str, delivery_location_id: UUID | None,
        contact_person: str, special_requirements: str | None,
        safety_acknowledged: bool,
    ) -> dict:
        uow = self._uow
        if not safety_acknowledged:
            raise ConflictError("You must acknowledge the safety and return conditions.")
        if end_at <= start_at:
            raise ConflictError("The return date must be after the start date.")
        if start_at < _now().replace(hour=0, minute=0, second=0, microsecond=0):
            raise ConflictError("The start date cannot be in the past.")
        if delivery_method not in ("delivery", "collection"):
            raise ConflictError("Choose delivery or collection.")

        if delivery_location_id is not None:
            location = uow.equipment.get_location(delivery_location_id)
            if location is None or location["school_id"] != ctx.school_id:
                raise PermissionDeniedError("That delivery location does not belong to your school.")
            delivery_location_id = location["location_id"]

        kit = uow.equipment.get_kit(kit_id, for_update=True)
        if kit is None:
            raise NotFoundError("That kit does not exist.")

        availability = self._availability(kit, start_at, end_at)
        if not availability["available"]:
            reason = availability.get("reason", "KIT_UNAVAILABLE")
            if reason == "MAINTENANCE_BLOCK":
                raise ConflictError("That kit is blocked for maintenance during the requested period.")
            if reason == "ALREADY_RESERVED":
                raise ConflictError("That kit is already reserved for the requested period.")
            if reason == "INSPECTION_REQUIRED":
                raise ConflictError("That kit has not passed its inspection and cannot be booked.")
            if reason == "KIT_UNSAFE":
                raise ConflictError("That kit is flagged unsafe and cannot be booked.")
            if reason == "KIT_NOT_ACTIVE":
                raise ConflictError("That kit is not available for booking.")
            if reason == "HUB_CLOSED":
                raise ConflictError("The hub for that kit is not operational.")
            if reason == "COMPONENTS_MISSING":
                raise ConflictError(
                    "Mandatory components are missing: " + ", ".join(availability.get("missing", []))
                )
            raise ConflictError("That kit is not available for the requested period.")

        reference = None
        for _ in range(4):
            candidate = "BK-" + "".join(_BOOKING_ALPHABET[uuid4().int % 32] for _ in range(6))
            if uow.equipment.get_booking_by_reference(candidate) is None:
                reference = candidate
                break
        if reference is None:
            raise ConflictError("Could not allocate a booking reference. Try again.")

        booking = uow.equipment.create_booking({
            "booking_reference": reference,
            "kit_id": kit_id,
            "school_id": ctx.school_id,
            "requested_by": ctx.actor.actor_id,
            "assigned_teacher_id": ctx.actor.actor_id,
            "experiment_id": experiment_id,
            "purpose": purpose,
            "start_at": start_at,
            "end_at": end_at,
            "groups_count": max(1, int(groups_count)),
            "delivery_method": delivery_method,
            "delivery_location_id": delivery_location_id,
            "contact_person": contact_person,
            "special_requirements": special_requirements,
            "safety_acknowledged": True,
        })

        uow.equipment.append_booking_event(
            booking_id=booking["booking_id"], actor_id=ctx.actor.actor_id,
            actor_role=ctx.role, previous_status=None, new_status=_REQUESTED,
            reason=None, metadata={"purpose": purpose or None},
        )
        uow.equipment.record_inventory_event(
            kit_id=kit_id, actor_id=ctx.actor.actor_id,
            event_type="booking_requested",
            details={"booking_reference": reference, "school_id": str(ctx.school_id)},
        )

        if ctx.role == "admin":
            actor_role_note = "school admin"
        else:
            actor_role_note = "school teacher"
        uow.equipment.notify_actors(
            actor_ids=uow.equipment.hub_member_actor_ids(kit["hub_id"]),
            kind="booking_request",
            title=f"New booking request — {kit['name']}",
            body=f"{ctx.school_name} requested {kit['kit_code']} ({actor_role_note}) for {start_at.date()} to {end_at.date()}.",
            booking_id=booking["booking_id"], kit_id=kit_id, hub_id=kit["hub_id"],
        )

        full = uow.equipment.get_booking(booking["booking_id"])
        return _booking_view(full)

    def list_school_bookings(self, ctx, *, page: int, page_size: int, status: str | None = None) -> dict:
        bookings = self._uow.equipment.list_bookings(
            school_id=ctx.school_id,
            statuses=[status] if status else None,
            page=page, page_size=page_size,
        )
        return {"items": [_booking_view(b) for b in bookings]}

    def school_booking_detail(self, ctx, booking_id: UUID) -> dict:
        booking = self._uow.equipment.get_booking(booking_id)
        if booking is None or booking["school_id"] != ctx.school_id:
            raise NotFoundError("Booking not found.")
        events = self._uow.equipment.list_booking_events(booking_id)
        return {
            **_booking_view(booking),
            "events": [
                {
                    "event_id": str(e["event_id"]),
                    "actor_role": e["actor_role"],
                    "actor_name": e.get("actor_name"),
                    "previous_status": e["previous_status"],
                    "new_status": e["new_status"],
                    "reason": e["reason"],
                    "created_at": _fmt_ts(e["created_at"]),
                }
                for e in events
            ],
            "preparation": self._preparation_view(booking_id),
            "dispatch": self._dispatch_view(booking_id),
            "return_record": self._return_view(booking_id),
        }

    def _begin_review(self, booking: dict, current: BookingStatus, *,
                      actor_id: UUID, actor_role: str) -> BookingStatus:
        """Move a requested booking into review (implicit first hub step)."""
        if current is not BookingStatus.REQUESTED:
            return current
        self._uow.equipment.set_booking_status(booking["booking_id"], BookingStatus.UNDER_REVIEW.value)
        self._uow.equipment.append_booking_event(
            booking_id=booking["booking_id"], actor_id=actor_id, actor_role=actor_role,
            previous_status=BookingStatus.REQUESTED.value,
            new_status=BookingStatus.UNDER_REVIEW.value,
        )
        return BookingStatus.UNDER_REVIEW

    def _transition(self, booking_id: UUID, target: BookingStatus, *,
                    actor_id: UUID, actor_role: str, reason: str | None = None,
                    allowed_from: set[str] | None = None) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        current = BookingStatus(booking["status"])
        if allowed_from is not None and current.value not in allowed_from:
            raise ConflictError(
                f"This action is not possible while the booking is '{current.value}'."
            )
        try:
            ensure_booking_transition(current, target)
        except ValueError as exc:
            raise ConflictError(str(exc)) from exc
        uow.equipment.set_booking_status(booking_id, target.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=actor_id, actor_role=actor_role,
            previous_status=current.value, new_status=target.value, reason=reason,
        )
        return booking

    def cancel_booking(self, ctx, booking_id: UUID, *, reason: str | None) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None or booking["school_id"] != ctx.school_id:
            raise NotFoundError("Booking not found.")
        current = BookingStatus(booking["status"])
        try:
            ensure_booking_transition(current, BookingStatus.CANCELLED)
        except ValueError as exc:
            raise ConflictError(str(exc)) from exc
        uow.equipment.set_booking_status(
            booking_id, BookingStatus.CANCELLED.value, cancellation_reason=reason,
        )
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            previous_status=current.value, new_status=BookingStatus.CANCELLED.value,
            reason=reason, metadata={"cancelled_by": "school"},
        )
        uow.equipment.notify_actors(
            actor_ids=uow.equipment.hub_member_actor_ids(booking["kit_hub_id"]),
            kind="booking_cancelled",
            title=f"Booking {booking['booking_reference']} cancelled",
            body=f"{ctx.school_name} cancelled its booking for {booking['kit_name']}.",
            booking_id=booking_id, kit_id=booking["kit_id"], hub_id=booking["kit_hub_id"],
        )
        return self.school_booking_detail(ctx, booking_id)

    def accept_alternative(self, ctx, booking_id: UUID) -> dict:
        import json as _json
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None or booking["school_id"] != ctx.school_id:
            raise NotFoundError("Booking not found.")
        if booking["status"] != BookingStatus.ALTERNATIVE_PROPOSED.value:
            raise ConflictError("There is no alternative proposal waiting for you.")

        proposal = {}
        raw = booking.get("hub_notes")
        if raw:
            try:
                parsed = _json.loads(raw)
                if isinstance(parsed, dict):
                    proposal = parsed.get("alternative") or {}
            except ValueError:
                proposal = {}

        if proposal:
            start = proposal.get("start_at")
            end = proposal.get("end_at")
            kit_id = proposal.get("kit_id")
            if start and end:
                try:
                    start_dt = datetime.fromisoformat(start)
                    end_dt = datetime.fromisoformat(end)
                    uow.equipment.set_booking_dates(booking_id, start_dt, end_dt)
                except ValueError:
                    pass
            if kit_id:
                try:
                    new_kit = uow.equipment.get_kit(UUID(str(kit_id)))
                    if new_kit:
                        uow.equipment._connection.execute(
                            "UPDATE public.equipment_bookings SET kit_id = %s, version = version + 1, updated_at = now() WHERE booking_id = %s",
                            (new_kit["kit_id"], booking_id),
                        )
                except (ValueError, TypeError):
                    pass

        uow.equipment.set_booking_status(booking_id, BookingStatus.REQUESTED.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            previous_status=BookingStatus.ALTERNATIVE_PROPOSED.value,
            new_status=BookingStatus.REQUESTED.value,
            reason="School accepted the proposed alternative.",
        )
        uow.equipment.notify_actors(
            actor_ids=uow.equipment.hub_member_actor_ids(booking["kit_hub_id"]),
            kind="booking_request",
            title=f"Alternative accepted — {booking['booking_reference']}",
            body=f"{ctx.school_name} accepted the proposed alternative for {booking['kit_name']}.",
            booking_id=booking_id, kit_id=booking["kit_id"], hub_id=booking["kit_hub_id"],
        )
        return self.school_booking_detail(ctx, booking_id)

    def confirm_receipt(self, ctx, booking_id: UUID) -> dict:
        booking = self._transition(
            booking_id, BookingStatus.RECEIVED,
            actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            allowed_from={"dispatched", "ready_for_collection"},
        )
        self._notify_hub_for_booking(booking, kind="booking_received",
                                     title=f"{ctx.school_name} confirmed receipt",
                                     body=f"Booking {booking['booking_reference']} — {booking['kit_name']} received.")
        return self.school_booking_detail(ctx, booking_id)

    def start_use(self, ctx, booking_id: UUID) -> dict:
        self._transition(
            booking_id, BookingStatus.IN_USE,
            actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            allowed_from={"received"},
        )
        return self.school_booking_detail(ctx, booking_id)

    def return_request(self, ctx, booking_id: UUID, *, receipt_method: str, issues_reported: str | None) -> dict:
        uow = self._uow
        if receipt_method not in ("collection", "drop_off"):
            raise ConflictError("Choose collection or drop-off.")

        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None or booking["school_id"] != ctx.school_id:
            raise NotFoundError("Booking not found.")

        current = BookingStatus(booking["status"])
        target = BookingStatus.RETURN_REQUESTED
        allowed = {BookingStatus.RECEIVED.value, BookingStatus.IN_USE.value}
        if current.value not in allowed:
            raise ConflictError(f"A return cannot be requested while the booking is '{current.value}'.")
        try:
            ensure_booking_transition(current, target)
        except ValueError as exc:
            raise ConflictError(str(exc)) from exc

        uow.equipment.create_return(
            booking_id=booking_id, kit_id=booking["kit_id"],
            requested_by=ctx.actor.actor_id,
            receipt_method=receipt_method,
            issues_reported=issues_reported,
        )
        uow.equipment.set_booking_status(booking_id, target.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            previous_status=current.value, new_status=target.value,
            reason=issues_reported, metadata={"receipt_method": receipt_method},
        )
        uow.equipment.record_inventory_event(
            kit_id=booking["kit_id"], actor_id=ctx.actor.actor_id,
            event_type="return_requested",
            details={"booking_reference": booking["booking_reference"], "receipt_method": receipt_method},
        )
        self._notify_hub_for_booking(
            booking, kind="return_requested",
            title=f"Return requested — {booking['kit_name']}",
            body=f"{ctx.school_name} requested return of {booking['kit_code']} ({receipt_method})." + (f" Issues: {issues_reported}" if issues_reported else ""),
        )
        return self.school_booking_detail(ctx, booking_id)

    def report_issue(self, ctx, booking_id: UUID, *, exception_type: str, severity: str, description: str) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id)
        if booking is None or booking["school_id"] != ctx.school_id:
            raise NotFoundError("Booking not found.")
        allowed_types = {
            "missing_component", "kit_damaged", "unsafe_material",
            "delivery_delay", "kit_unavailable", "school_cancellation",
        }
        if exception_type not in allowed_types:
            raise ConflictError("Choose a valid issue type.")
        if severity not in ("low", "medium", "high", "critical"):
            raise ConflictError("Choose a valid severity.")
        if not description or len(description.strip()) < 4:
            raise ConflictError("Describe the issue briefly.")

        exception = uow.equipment.create_exception(
            kit_id=booking["kit_id"], booking_id=booking_id,
            exception_type=exception_type, severity=severity,
            description=description.strip(), reported_by=ctx.actor.actor_id,
        )
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id, actor_role=ctx.role,
            previous_status=booking["status"], new_status=booking["status"],
            reason=f"Issue reported: {exception_type} ({severity})",
            metadata={"exception_id": str(exception["exception_id"])},
        )
        self._notify_hub_for_booking(
            booking, kind="issue_reported",
            title=f"Issue reported — {booking['kit_name']}",
            body=f"{ctx.school_name} reported: {description.strip()}",
        )
        return {
            "exception_id": str(exception["exception_id"]),
            "status": "open",
            "severity": exception["severity"],
        }

    # ================= hub ================= #
    def hub_overview(self, ctx) -> dict:
        uow = self._uow
        hub_ids = ctx.hub_ids
        per_hub = [uow.equipment.hub_overview(hub_id) for hub_id in hub_ids]

        def total(key):
            return sum(item[key] for item in per_hub)

        pending = [b for b in (
            self._hub_requests(hub_id, ctx, page=1, page_size=20) for hub_id in hub_ids
        ) for b in b]

        return {
            "hubs": [
                {
                    "hub_id": str(hub_id),
                    "hub_name": (uow.equipment.get_hub(hub_id) or {}).get("name"),
                    "role": ctx.role_for(hub_id),
                }
                for hub_id in hub_ids
            ],
            "metrics": {
                "total_kits": total("total_kits"),
                "available": sum(item["operational"].get("active", 0) for item in per_hub),
                "operational": {k: sum(item["operational"].get(k, 0) for item in per_hub) for k in ("active", "maintenance", "retired")},
                "inspection": {k: sum(item["inspection"].get(k, 0) for item in per_hub) for k in ("pending", "passed", "failed", "expired")},
                "pending_requests": total("pending_requests"),
                "overdue_returns": total("overdue_returns"),
                "open_exceptions": total("open_exceptions"),
            },
            "pending_requests": pending,
        }

    def _hub_requests(self, hub_id: UUID, ctx, *, page: int, page_size: int) -> list[dict]:
        bookings = self._uow.equipment.list_bookings(
            hub_id=hub_id,
            statuses=["requested", "under_review", "alternative_proposed"],
            page=page, page_size=page_size,
        )
        return [self._hub_booking_view(b) for b in bookings]

    def list_hub_requests(self, ctx, *, page: int = 1, page_size: int = 50) -> list[dict]:
        result = []
        for hub_id in ctx.hub_ids:
            result.extend(self._hub_requests(hub_id, ctx, page=page, page_size=page_size))
        return result

    def _check_hub_kit(self, ctx, kit_hub_id: UUID | None) -> None:
        if kit_hub_id is None or kit_hub_id not in ctx.hub_ids:
            raise PermissionDeniedError("That kit belongs to a hub you do not operate.")

    def _hub_booking_view(self, booking: dict) -> dict:
        return {
            **_booking_view(booking),
            "school_name": booking.get("school_name"),
        }

    def hub_booking_detail(self, ctx, booking_id: UUID) -> dict:
        booking = self._uow.equipment.get_booking(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        events = self._uow.equipment.list_booking_events(booking_id)
        return {
            **self._hub_booking_view(booking),
            "events": [
                {
                    "event_id": str(e["event_id"]),
                    "actor_role": e["actor_role"],
                    "actor_name": e.get("actor_name"),
                    "previous_status": e["previous_status"],
                    "new_status": e["new_status"],
                    "reason": e["reason"],
                    "created_at": _fmt_ts(e["created_at"]),
                }
                for e in events
            ],
            "preparation": self._preparation_view(booking_id),
            "dispatch": self._dispatch_view(booking_id),
            "return_record": self._return_view(booking_id),
        }

    def _preparation_view(self, booking_id: UUID) -> dict | None:
        record = self._uow.equipment.get_preparation(booking_id)
        if record is None:
            return None
        return {
            "preparation_id": str(record["preparation_id"]),
            "outcome": record["outcome"],
            "checklist": list(record["checklist"] or []),
            "notes": record["notes"],
            "created_at": _fmt_ts(record["created_at"]),
        }

    def _dispatch_view(self, booking_id: UUID) -> dict | None:
        dispatch = self._uow.equipment.get_dispatch(booking_id)
        if dispatch is None:
            return None
        return {
            "dispatch_id": str(dispatch["dispatch_id"]),
            "method": dispatch["method"],
            "tracking_reference": dispatch["tracking_reference"],
            "dispatched_at": _fmt_ts(dispatch["dispatched_at"]),
            "expected_delivery_at": _fmt_ts(dispatch.get("expected_delivery_at")),
        }

    def _return_view(self, booking_id: UUID) -> dict | None:
        record = self._uow.equipment.get_return(booking_id)
        if record is None:
            return None
        return {
            "return_id": str(record["return_id"]),
            "receipt_method": record["receipt_method"],
            "issues_reported": record["issues_reported"],
            "requested_at": _fmt_ts(record["requested_at"]),
            "received_by": str(record["received_by"]) if record.get("received_by") else None,
            "received_at": _fmt_ts(record.get("received_at")),
        }

    def _notify_requester(self, booking: dict, *, kind: str, title: str, body: str | None) -> None:
        self._uow.equipment.notify_actors(
            actor_ids=[booking["requested_by"]],
            kind=kind, title=title, body=body,
            booking_id=booking["booking_id"], kit_id=booking["kit_id"],
        )

    def _notify_hub_for_booking(self, booking: dict, *, kind: str, title: str, body: str | None) -> None:
        self._uow.equipment.notify_actors(
            actor_ids=self._uow.equipment.hub_member_actor_ids(booking["kit_hub_id"]),
            kind=kind, title=title, body=body,
            booking_id=booking["booking_id"], kit_id=booking["kit_id"], hub_id=booking["kit_hub_id"],
        )

    def _actor_role(self, hub_role: str) -> str:
        return "hub_manager" if hub_role == "manager" else "hub_operator"

    def list_hub_inventory(self, ctx) -> list[dict]:
        kits = []
        for hub_id in ctx.hub_ids:
            kits.extend(self._uow.equipment.list_kits_for_hub(hub_id))
        return [
            {
                "kit_id": str(k["kit_id"]),
                "kit_code": k["kit_code"],
                "catalogue_code": k["catalogue_code"],
                "name": k["name"],
                "subject": k["subject"],
                "condition": k["condition"],
                "inspection_status": k["inspection_status"],
                "operational_status": k["operational_status"],
                "hub_id": str(k["hub_id"]),
                "is_demo": bool(k["is_demo"]),
                "component_count": k.get("component_count", 0),
            }
            for k in kits
        ]

    def kit_passport(self, ctx, kit_id: UUID) -> dict:
        kit = self._uow.equipment.get_kit(kit_id)
        if kit is None:
            raise NotFoundError("That kit does not exist.")
        self._check_hub_kit(ctx, kit["hub_id"])

        components = self._uow.equipment.list_components(kit_id)
        inspections = self._uow.equipment.list_inspections(kit_id, limit=20)
        maintenance = self._uow.equipment.list_maintenance(kit_id, limit=20)
        bookings = self._uow.equipment.list_bookings(kit_id=kit_id, page=1, page_size=20)
        maintenance_open = any(m["status"] != "completed" for m in maintenance)

        availability = self._availability(kit, _now(), _now() + timedelta(days=1), check_now=True)
        blocking_booking = self._uow.equipment.blocking_booking_reason(kit_id)

        blocking_reason = None
        if not availability["available"]:
            blocking_reason = availability.get("reason")
        elif maintenance_open:
            blocking_reason = "MAINTENANCE_OPEN"
        elif blocking_booking:
            blocking_reason = f"BOOKING_{blocking_booking.upper()}"

        return {
            **self.kit_detail(kit_id),
            "hub_role": ctx.role_for(kit["hub_id"]),
            "blocking_reason": blocking_reason,
            "maintenance": [
                {
                    "maintenance_id": str(m["maintenance_id"]),
                    "maintenance_type": m["maintenance_type"],
                    "description": m["description"],
                    "status": m["status"],
                    "started_at": _fmt_ts(m.get("started_at")),
                    "completed_at": _fmt_ts(m.get("completed_at")),
                    "next_review_at": _fmt_ts(m.get("next_review_at")),
                    "created_at": _fmt_ts(m["created_at"]),
                }
                for m in maintenance
            ],
            "bookings": [
                {
                    **_booking_view(b),
                }
                for b in bookings
            ],
            "total_bookings": len(bookings),
            "components": [
                {
                    "component_id": str(c["component_id"]),
                    "component_code": c["component_code"],
                    "name": c["name"],
                    "quantity_expected": c["quantity_expected"],
                    "quantity_present": c["quantity_present"],
                    "condition": c["condition"],
                    "is_safety_critical": c["is_safety_critical"],
                    "notes": c["notes"],
                }
                for c in components
            ],
        }

    def approve_booking(self, ctx, booking_id: UUID) -> dict:
        uow = self._uow
        kit = None
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        current = BookingStatus(booking["status"])
        if current.value not in ("requested", "under_review"):
            raise ConflictError(f"This booking cannot be approved while it is '{current.value}'.")
        hub_role = self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator")
        current = self._begin_review(booking, current, actor_id=ctx.actor.actor_id, actor_role=hub_role)

        kit = uow.equipment.get_kit(booking["kit_id"], for_update=True)
        availability = self._availability(kit, booking["start_at"], booking["end_at"])
        if not availability["available"]:
            if availability.get("reason") == "ALREADY_RESERVED":
                raise ConflictError("Another confirmed booking now overlaps this period.")
            raise ConflictError(f"Kit is no longer bookable: {availability.get('reason')}.")

        ensure_booking_transition(current, BookingStatus.APPROVED)
        uow.equipment.set_booking_status(booking_id, BookingStatus.APPROVED.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=hub_role,
            previous_status=current.value, new_status=BookingStatus.APPROVED.value,
        )
        self._notify_requester(
            booking, kind="booking_approved",
            title="Booking approved",
            body=f"{booking['kit_name']} is reserved for {booking['start_at'].date()} → {booking['end_at'].date()} ({booking['booking_reference']}).",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def reject_booking(self, ctx, booking_id: UUID, *, reason: str) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        if not reason or len(reason.strip()) < 4:
            raise ConflictError("Give the school a short reason for the rejection.")
        current = BookingStatus(booking["status"])
        if current.value not in ("requested", "under_review"):
            raise ConflictError(f"This booking cannot be rejected while it is '{current.value}'.")
        hub_role = self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator")
        current = self._begin_review(booking, current, actor_id=ctx.actor.actor_id, actor_role=hub_role)
        ensure_booking_transition(current, BookingStatus.REJECTED)
        uow.equipment.set_booking_status(booking_id, BookingStatus.REJECTED.value, hub_notes=reason.strip())
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=hub_role,
            previous_status=current.value, new_status=BookingStatus.REJECTED.value,
            reason=reason.strip(),
        )
        self._notify_requester(
            booking, kind="booking_rejected",
            title="Booking not accepted",
            body=f"{booking['kit_name']} was rejected: {reason.strip()}",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def propose_alternative(self, ctx, booking_id: UUID, *, start_at: datetime, end_at: datetime, kit_id: UUID | None, note: str | None) -> dict:
        import json as _json
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        if end_at <= start_at:
            raise ConflictError("The proposed return date must be after the proposed start date.")
        current = BookingStatus(booking["status"])
        if current.value not in ("requested", "under_review"):
            raise ConflictError(f"An alternative can only be proposed while the booking is '{current.value}'.")
        hub_role = self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator")
        current = self._begin_review(booking, current, actor_id=ctx.actor.actor_id, actor_role=hub_role)
        ensure_booking_transition(current, BookingStatus.ALTERNATIVE_PROPOSED)

        proposal = {"start_at": start_at.isoformat(), "end_at": end_at.isoformat()}
        if kit_id is not None:
            new_kit = uow.equipment.get_kit(kit_id)
            if new_kit is None:
                raise NotFoundError("The proposed alternative kit does not exist.")
            self._check_hub_kit(ctx, new_kit["hub_id"])
            proposal["kit_id"] = str(kit_id)
        if note:
            proposal["note"] = note.strip()

        uow.equipment.set_booking_status(
            booking_id, BookingStatus.ALTERNATIVE_PROPOSED.value,
            hub_notes=_json.dumps({"alternative": proposal}),
        )
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator"),
            previous_status=current.value,
            new_status=BookingStatus.ALTERNATIVE_PROPOSED.value,
            reason=note, metadata={"alternative": proposal},
        )
        self._notify_requester(
            booking, kind="alternative_proposed",
            title="Alternative proposed",
            body=f"The hub proposed different dates for {booking['kit_name']} ({start_at.date()} → {end_at.date()}).",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def start_preparation(self, ctx, booking_id: UUID) -> dict:
        booking = self._transition(
            booking_id, BookingStatus.PREPARING,
            actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(
                (self._uow.equipment.get_booking(booking_id) or {}).get("kit_hub_id")) or "operator"),
            allowed_from={"approved"},
        )
        self._notify_requester(
            booking, kind="preparation_started",
            title="Kit being prepared",
            body=f"The hub started preparing {booking['kit_name']} ({booking['booking_reference']}).",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def complete_preparation(self, ctx, booking_id: UUID, *, checklist: list[dict], notes: str | None) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        current = BookingStatus(booking["status"])
        if current is not BookingStatus.PREPARING:
            raise ConflictError(f"Preparation can only be completed while the booking is '{current.value}'.")

        if not isinstance(checklist, list) or not checklist:
            raise ConflictError("Complete the preparation checklist.")
        if any(not isinstance(item, dict) or item.get("ok") is not True for item in checklist):
            raise ConflictError("Every checklist item must be confirmed before the kit can be released.")

        uow.equipment.create_preparation(
            kit_id=booking["kit_id"], booking_id=booking_id,
            prepared_by=ctx.actor.actor_id,
            checklist=checklist, outcome="passed", notes=notes,
        )
        uow.equipment.set_booking_status(booking_id, BookingStatus.READY_FOR_COLLECTION.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator"),
            previous_status=current.value, new_status=BookingStatus.READY_FOR_COLLECTION.value,
            reason=notes,
        )
        uow.equipment.record_inventory_event(
            kit_id=booking["kit_id"], actor_id=ctx.actor.actor_id,
            event_type="preparation_completed",
            details={"booking_reference": booking["booking_reference"]},
        )
        self._notify_requester(
            booking, kind="ready_for_collection",
            title="Kit ready",
            body=f"{booking['kit_name']} is prepared and ready.",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def dispatch(self, ctx, booking_id: UUID, *, method: str, tracking_reference: str | None,
                 expected_delivery_at: datetime | None) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        if method not in ("courier", "collection", "self"):
            raise ConflictError("Choose courier, collection or self-delivery.")

        preparation = uow.equipment.get_preparation(booking_id)
        if preparation is None or preparation["outcome"] != "passed":
            raise ConflictError("Complete the preparation checklist before dispatch.")

        current = BookingStatus(booking["status"])
        if current is not BookingStatus.READY_FOR_COLLECTION:
            raise ConflictError(f"Dispatch is only possible while the booking is '{current.value}'.")

        uow.equipment.create_dispatch(
            booking_id=booking_id, kit_id=booking["kit_id"],
            dispatched_by=ctx.actor.actor_id,
            method=method, tracking_reference=tracking_reference,
            expected_delivery_at=expected_delivery_at,
        )
        uow.equipment.set_booking_status(booking_id, BookingStatus.DISPATCHED.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator"),
            previous_status=current.value, new_status=BookingStatus.DISPATCHED.value,
            reason=None, metadata={"method": method, "tracking_reference": tracking_reference},
        )
        uow.equipment.record_inventory_event(
            kit_id=booking["kit_id"], actor_id=ctx.actor.actor_id,
            event_type="dispatched",
            details={"booking_reference": booking["booking_reference"], "method": method},
        )
        self._notify_requester(
            booking, kind="dispatched",
            title="Kit dispatched",
            body=f"{booking['kit_name']} is on its way ({method})." + (f" Tracking: {tracking_reference}." if tracking_reference else ""),
        )
        return self.hub_booking_detail(ctx, booking_id)

    def mark_return_in_transit(self, ctx, booking_id: UUID) -> dict:
        booking = self._transition(
            booking_id, BookingStatus.RETURN_IN_TRANSIT,
            actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(
                (self._uow.equipment.get_booking(booking_id) or {}).get("kit_hub_id")) or "operator"),
            allowed_from={"return_requested"},
        )
        self._notify_requester(
            booking, kind="return_in_transit",
            title="Return in transit",
            body=f"{booking['kit_name']} is being returned to the hub.",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def confirm_return(self, ctx, booking_id: UUID) -> dict:
        uow = self._uow
        booking = uow.equipment.get_booking(booking_id, for_update=True)
        if booking is None:
            raise NotFoundError("Booking not found.")
        self._check_hub_kit(ctx, booking["kit_hub_id"])
        current = BookingStatus(booking["status"])
        if current.value not in ("return_requested", "return_in_transit"):
            raise ConflictError(f"A return cannot be confirmed while the booking is '{current.value}'.")

        uow.equipment.confirm_return_received(booking_id, received_by=ctx.actor.actor_id)

        uow.equipment.set_booking_status(booking_id, BookingStatus.RETURNED.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator"),
            previous_status=current.value, new_status=BookingStatus.RETURNED.value,
        )
        # Automatic next step: await inspection.
        uow.equipment.set_booking_status(booking_id, BookingStatus.INSPECTION_PENDING.value)
        uow.equipment.append_booking_event(
            booking_id=booking_id, actor_id=ctx.actor.actor_id,
            actor_role=self._actor_role(ctx.role_for(booking["kit_hub_id"]) or "operator"),
            previous_status=BookingStatus.RETURNED.value,
            new_status=BookingStatus.INSPECTION_PENDING.value,
            reason="Awaiting inspection before the kit can be rebooked.",
        )
        uow.equipment.record_inventory_event(
            kit_id=booking["kit_id"], actor_id=ctx.actor.actor_id,
            event_type="returned",
            details={"booking_reference": booking["booking_reference"]},
        )
        self._notify_requester(
            booking, kind="returned",
            title="Kit received by hub",
            body=f"The hub received {booking['kit_name']} and will inspect it before re-releasing it.",
        )
        return self.hub_booking_detail(ctx, booking_id)

    def inspect_kit(self, ctx, kit_id: UUID, *, inspection_type: str, outcome: str,
                    checklist: list[dict] | None, damage_notes: str | None,
                    missing_component_notes: str | None, cleaning_status: str,
                    booking_id: UUID | None) -> dict:
        uow = self._uow
        kit = uow.equipment.get_kit(kit_id, for_update=True)
        if kit is None:
            raise NotFoundError("That kit does not exist.")
        self._check_hub_kit(ctx, kit["hub_id"])

        if outcome not in ("passed", "failed", "needs_maintenance"):
            raise ConflictError("Outcome must be passed, failed or needs_maintenance.")
        if inspection_type not in ("pre_dispatch", "return", "periodic"):
            raise ConflictError("Invalid inspection type.")
        if cleaning_status not in ("clean", "needs_cleaning", "in_progress"):
            raise ConflictError("Invalid cleaning status.")

        booking = None
        if booking_id is not None:
            booking = uow.equipment.get_booking(booking_id, for_update=True)
            if booking is None or booking["kit_id"] != kit_id:
                raise NotFoundError("Booking not found for this kit.")

        uow.equipment.create_inspection(
            kit_id=kit_id, booking_id=booking_id,
            inspector_id=ctx.actor.actor_id,
            inspection_type=inspection_type,
            outcome=outcome,
            checklist=checklist or [],
            damage_notes=damage_notes,
            missing_component_notes=missing_component_notes,
            cleaning_status=cleaning_status,
        )

        if outcome == "passed":
            uow.equipment.update_kit_status(
                kit_id, inspection_status="passed", operational_status="active",
                condition="good", next_available_at=_now(),
            )
        elif outcome == "needs_maintenance":
            uow.equipment.update_kit_status(
                kit_id, inspection_status="failed", operational_status="maintenance",
            )
        else:
            uow.equipment.update_kit_status(
                kit_id, inspection_status="failed", operational_status="maintenance",
            )

        if booking is not None and booking["status"] == BookingStatus.INSPECTION_PENDING.value:
            if outcome == "passed":
                uow.equipment.set_booking_status(booking_id, BookingStatus.COMPLETED.value)
                uow.equipment.append_booking_event(
                    booking_id=booking_id, actor_id=ctx.actor.actor_id,
                    actor_role=self._actor_role(ctx.role_for(kit["hub_id"]) or "operator"),
                    previous_status=BookingStatus.INSPECTION_PENDING.value,
                    new_status=BookingStatus.COMPLETED.value,
                    reason="Inspection passed; booking completed.",
                )
            else:
                uow.equipment.set_booking_status(booking_id, BookingStatus.EXCEPTION.value)
                uow.equipment.append_booking_event(
                    booking_id=booking_id, actor_id=ctx.actor.actor_id,
                    actor_role=self._actor_role(ctx.role_for(kit["hub_id"]) or "operator"),
                    previous_status=BookingStatus.INSPECTION_PENDING.value,
                    new_status=BookingStatus.EXCEPTION.value,
                    reason=(damage_notes or missing_component_notes or "Inspection failed."),
                )
                uow.equipment.create_exception(
                    kit_id=kit_id, booking_id=booking_id,
                    exception_type="failed_inspection" if outcome == "failed" else "missing_component",
                    severity="high",
                    description=(damage_notes or missing_component_notes or "Kit failed inspection."),
                    reported_by=ctx.actor.actor_id,
                )

        uow.equipment.record_inventory_event(
            kit_id=kit_id, actor_id=ctx.actor.actor_id,
            event_type=f"inspection_{outcome}",
            details={"inspection_type": inspection_type, "booking_id": str(booking_id) if booking_id else None},
        )
        if booking is not None:
            self._notify_requester(
                booking, kind="inspection_completed" if outcome == "passed" else "inspection_issue",
                title="Inspection passed" if outcome == "passed" else "Inspection issue",
                body=(f"{kit['name']} passed inspection and is available again." if outcome == "passed"
                      else f"{kit['name']} did not pass inspection: {(damage_notes or missing_component_notes or outcome)}"),
            )
        return self.kit_passport(ctx, kit_id)

    def record_maintenance(self, ctx, kit_id: UUID, *, maintenance_type: str, description: str,
                           status: str, next_review_at: datetime | None) -> dict:
        uow = self._uow
        kit = uow.equipment.get_kit(kit_id, for_update=True)
        if kit is None:
            raise NotFoundError("That kit does not exist.")
        self._check_hub_kit(ctx, kit["hub_id"])
        if maintenance_type not in ("cleaning", "repair", "replacement", "inspection_fix", "other"):
            raise ConflictError("Choose a valid maintenance type.")
        if status not in ("planned", "in_progress", "completed"):
            raise ConflictError("Choose planned, in_progress or completed.")
        if not description or len(description.strip()) < 4:
            raise ConflictError("Describe the maintenance briefly.")

        started = _now() if status == "in_progress" else None
        completed = _now() if status == "completed" else None
        record = uow.equipment.create_maintenance(
            kit_id=kit_id, created_by=ctx.actor.actor_id,
            maintenance_type=maintenance_type, description=description.strip(),
            status=status, started_at=started, completed_at=completed,
            next_review_at=next_review_at,
        )

        if status == "in_progress":
            uow.equipment.update_kit_status(kit_id, operational_status="maintenance")
        elif status == "completed":
            if kit["inspection_status"] == "passed":
                uow.equipment.update_kit_status(kit_id, operational_status="active")

        uow.equipment.record_inventory_event(
            kit_id=kit_id, actor_id=ctx.actor.actor_id,
            event_type=f"maintenance_{status}",
            details={"maintenance_type": maintenance_type},
        )
        return {
            "maintenance_id": str(record["maintenance_id"]),
            "status": record["status"],
        }

    def list_exceptions(self, ctx, *, status: str | None) -> list[dict]:
        uow = self._uow
        rows = []
        for hub_id in ctx.hub_ids:
            rows.extend(uow.equipment.list_exceptions(hub_id=hub_id, status=status))
        rows.sort(key=lambda row: (
            {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(row["severity"], 4),
        ))
        return [
            {
                "exception_id": str(row["exception_id"]),
                "kit_id": str(row["kit_id"]) if row.get("kit_id") else None,
                "kit_code": row.get("kit_code"),
                "booking_id": str(row["booking_id"]) if row.get("booking_id") else None,
                "exception_type": row["exception_type"],
                "severity": row["severity"],
                "description": row["description"],
                "status": row["status"],
                "reporter_name": row.get("reporter_name"),
                "assigned_to": str(row["assigned_to"]) if row.get("assigned_to") else None,
                "resolution": row.get("resolution"),
                "created_at": _fmt_ts(row["created_at"]),
                "resolved_at": _fmt_ts(row.get("resolved_at")),
            }
            for row in rows
        ]

    def resolve_exception(self, ctx, exception_id: UUID, *, resolution: str) -> dict:
        uow = self._uow
        if not resolution or len(resolution.strip()) < 4:
            raise ConflictError("Describe how the exception was resolved.")
        resolved = uow.equipment.resolve_exception(exception_id, resolution=resolution.strip(), resolved_at=_now())
        if resolved is None:
            raise NotFoundError("Exception not found or already resolved.")
        uow.equipment.record_inventory_event(
            kit_id=resolved["kit_id"], actor_id=ctx.actor.actor_id,
            event_type="exception_resolved",
            details={"exception_id": str(exception_id)},
        ) if resolved.get("kit_id") else None
        return {
            "exception_id": str(resolved["exception_id"]),
            "status": resolved["status"],
        }

    # ================= notifications ================= #
    def list_notifications(self, ctx, *, unread_only: bool) -> list[dict]:
        uow = self._uow
        actor_id = ctx.actor.actor_id
        rows = uow.equipment.list_notifications(actor_id, unread_only=unread_only)
        return [
            {
                "notification_id": str(row["notification_id"]),
                "kind": row["kind"],
                "title": row["title"],
                "body": row.get("body"),
                "booking_id": str(row["booking_id"]) if row.get("booking_id") else None,
                "booking_reference": row.get("booking_reference"),
                "kit_name": row.get("kit_name"),
                "read_at": _fmt_ts(row.get("read_at")),
                "created_at": _fmt_ts(row["created_at"]),
            }
            for row in rows
        ]

    def mark_notification_read(self, ctx, notification_id: UUID) -> None:
        self._uow.equipment.mark_notification_read(notification_id, ctx.actor.actor_id)
