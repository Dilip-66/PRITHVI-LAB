"""School equipment workspace — read + booking lifecycle endpoints."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import (
    SchoolMemberContext,
    get_current_school_admin,
    get_current_school_member,
    get_unit_of_work,
)
from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.services.equipment_application import EquipmentApplicationService

router = APIRouter(tags=["School Equipment"])


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, ConflictError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


class BookingCreateRequest(BaseModel):
    kit_id: UUID
    start_at: datetime
    end_at: datetime
    experiment_id: str | None = Field(default=None, max_length=120)
    purpose: str = Field(default="", max_length=500)
    groups_count: int = Field(default=1, ge=1, le=40)
    delivery_method: Literal["delivery", "collection"]
    delivery_location_id: UUID | None = None
    contact_person: str = Field(default="", max_length=120)
    special_requirements: str | None = Field(default=None, max_length=1000)
    safety_acknowledged: bool = False


class CancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)


class ReturnRequest(BaseModel):
    receipt_method: Literal["collection", "drop_off"]
    issues_reported: str | None = Field(default=None, max_length=1000)


class IssueReportRequest(BaseModel):
    exception_type: Literal[
        "missing_component", "kit_damaged", "unsafe_material",
        "delivery_delay", "kit_unavailable", "school_cancellation",
    ]
    severity: Literal["low", "medium", "high", "critical"]
    description: str = Field(min_length=4, max_length=1000)


class LocationCreateRequest(BaseModel):
    label: str = Field(min_length=2, max_length=120)
    address: dict = Field(default_factory=dict)
    is_default: bool = False


@router.get("/overview")
def school_overview(
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    return EquipmentApplicationService(unit_of_work).school_overview(ctx)


@router.get("/catalogue")
def catalogue(
    subject: Literal["physics", "chemistry", "mathematics"] | None = Query(default=None),
    grade: int | None = Query(default=None, ge=6, le=12),
    search: str | None = Query(default=None, max_length=120),
    hub_id: UUID | None = Query(default=None),
    condition: Literal["new", "good", "fair", "damaged", "unsafe"] | None = Query(default=None),
    operational_status: Literal["active", "maintenance", "retired"] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    return EquipmentApplicationService(unit_of_work).catalogue(
        subject=subject, grade=grade, search=search, hub_id=hub_id,
        condition=condition, operational_status=operational_status,
        page=page, page_size=page_size,
    )


@router.get("/kits/{kit_id}")
def kit_detail(
    kit_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).kit_detail(kit_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/kits/{kit_id}/availability")
def kit_availability(
    kit_id: UUID,
    start_at: datetime = Query(...),
    end_at: datetime = Query(...),
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).check_availability(kit_id, start_at, end_at)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreateRequest,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).create_booking(
            ctx,
            kit_id=payload.kit_id,
            start_at=payload.start_at,
            end_at=payload.end_at,
            experiment_id=payload.experiment_id,
            purpose=payload.purpose,
            groups_count=payload.groups_count,
            delivery_method=payload.delivery_method,
            delivery_location_id=payload.delivery_location_id,
            contact_person=payload.contact_person,
            special_requirements=payload.special_requirements,
            safety_acknowledged=payload.safety_acknowledged,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/bookings")
def list_bookings(
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    return EquipmentApplicationService(unit_of_work).list_school_bookings(
        ctx, page=page, page_size=page_size, status=status_filter,
    )


@router.get("/bookings/{booking_id}")
def booking_detail(
    booking_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).school_booking_detail(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/accept-alternative")
def accept_alternative(
    booking_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).accept_alternative(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(
    booking_id: UUID,
    payload: CancelRequest | None = Body(default=None),
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).cancel_booking(
            ctx, booking_id, reason=(payload.reason if payload else None),
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/confirm-receipt")
def confirm_receipt(
    booking_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).confirm_receipt(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/start-use")
def start_use(
    booking_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).start_use(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/return-request")
def return_request(
    booking_id: UUID,
    payload: ReturnRequest,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).return_request(
            ctx, booking_id,
            receipt_method=payload.receipt_method,
            issues_reported=payload.issues_reported,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/report-issue")
def report_issue(
    booking_id: UUID,
    payload: IssueReportRequest,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).report_issue(
            ctx, booking_id,
            exception_type=payload.exception_type,
            severity=payload.severity,
            description=payload.description,
        )
    except Exception as exc:
        raise _handle(exc) from exc


# ---------- administrator controls ---------- #
@router.get("/admin/overview")
def admin_overview(
    ctx: SchoolMemberContext = Depends(get_current_school_admin),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    uow = unit_of_work
    members = uow.equipment.school_memberships(ctx.school_id)
    locations = uow.equipment.school_locations(ctx.school_id)
    bookings = uow.equipment.list_bookings(school_id=ctx.school_id, page=1, page_size=100)
    by_status: dict[str, int] = {}
    for booking in bookings:
        by_status[booking["status"]] = by_status.get(booking["status"], 0) + 1

    return {
        "school_name": ctx.school_name,
        "staff": [
            {
                "membership_id": str(m["membership_id"]),
                "actor_id": str(m["actor_id"]),
                "display_name": m["display_name"],
                "role": m["role"],
                "created_at": m["created_at"].isoformat() if m.get("created_at") else None,
            }
            for m in members
        ],
        "locations": [
            {
                "location_id": str(l["location_id"]),
                "label": l["label"],
                "address": l["address"],
                "is_default": l["is_default"],
            }
            for l in locations
        ],
        "utilisation": {
            "total_bookings": len(bookings),
            "by_status": by_status,
        },
    }


@router.post("/admin/locations", status_code=status.HTTP_201_CREATED)
def admin_add_location(
    payload: LocationCreateRequest,
    ctx: SchoolMemberContext = Depends(get_current_school_admin),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    location = unit_of_work.equipment.insert_location(
        school_id=ctx.school_id,
        label=payload.label.strip(),
        address=payload.address,
        is_default=payload.is_default,
    )
    return {
        "location_id": str(location["location_id"]),
        "label": location["label"],
        "address": location["address"],
        "is_default": location["is_default"],
    }


@router.get("/notifications")
def notifications(
    unread_only: bool = Query(default=False),
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return EquipmentApplicationService(unit_of_work).list_notifications(ctx, unread_only=unread_only)


@router.post("/notifications/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_notification_read(
    notification_id: UUID,
    ctx: SchoolMemberContext = Depends(get_current_school_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> None:
    EquipmentApplicationService(unit_of_work).mark_notification_read(ctx, notification_id)
