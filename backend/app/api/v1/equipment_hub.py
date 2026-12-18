"""Hub operator workspace — inventory, booking review, inspections, exceptions."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import (
    HubMemberContext,
    get_current_hub_member,
    get_unit_of_work,
)
from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.services.equipment_application import EquipmentApplicationService

router = APIRouter(tags=["Equipment Hub"])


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


class RejectRequest(BaseModel):
    reason: str = Field(min_length=4, max_length=1000)


class AlternativeProposalRequest(BaseModel):
    start_at: datetime
    end_at: datetime
    kit_id: UUID | None = None
    note: str | None = Field(default=None, max_length=500)


class PreparationCompleteRequest(BaseModel):
    checklist: list[dict] = Field(min_length=1)
    notes: str | None = Field(default=None, max_length=1000)


class DispatchRequest(BaseModel):
    method: Literal["courier", "collection", "self"]
    tracking_reference: str | None = Field(default=None, max_length=120)
    expected_delivery_at: datetime | None = None


class InspectionRequest(BaseModel):
    inspection_type: Literal["pre_dispatch", "return", "periodic"] = "return"
    outcome: Literal["passed", "failed", "needs_maintenance"]
    checklist: list[dict] = Field(default_factory=list)
    damage_notes: str | None = Field(default=None, max_length=2000)
    missing_component_notes: str | None = Field(default=None, max_length=2000)
    cleaning_status: Literal["clean", "needs_cleaning", "in_progress"] = "clean"
    booking_id: UUID | None = None


class MaintenanceRequest(BaseModel):
    maintenance_type: Literal["cleaning", "repair", "replacement", "inspection_fix", "other"]
    description: str = Field(min_length=4, max_length=2000)
    status: Literal["planned", "in_progress", "completed"] = "planned"
    next_review_at: datetime | None = None


class ExceptionResolveRequest(BaseModel):
    resolution: str = Field(min_length=4, max_length=2000)


@router.get("/overview")
def hub_overview(
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    return EquipmentApplicationService(unit_of_work).hub_overview(ctx)


@router.get("/inventory")
def hub_inventory(
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return EquipmentApplicationService(unit_of_work).list_hub_inventory(ctx)


@router.get("/inventory/{kit_id}")
def kit_passport(
    kit_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).kit_passport(ctx, kit_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/booking-requests")
def hub_booking_requests(
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return EquipmentApplicationService(unit_of_work).list_hub_requests(ctx)


@router.get("/bookings/{booking_id}")
def hub_booking_detail(
    booking_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).hub_booking_detail(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/approve")
def approve_booking(
    booking_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).approve_booking(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/reject")
def reject_booking(
    booking_id: UUID,
    payload: RejectRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).reject_booking(ctx, booking_id, reason=payload.reason)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/propose-alternative")
def propose_alternative(
    booking_id: UUID,
    payload: AlternativeProposalRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).propose_alternative(
            ctx, booking_id,
            start_at=payload.start_at,
            end_at=payload.end_at,
            kit_id=payload.kit_id,
            note=payload.note,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/start-preparation")
def start_preparation(
    booking_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).start_preparation(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/complete-preparation")
def complete_preparation(
    booking_id: UUID,
    payload: PreparationCompleteRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).complete_preparation(
            ctx, booking_id, checklist=payload.checklist, notes=payload.notes,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/dispatch")
def dispatch_booking(
    booking_id: UUID,
    payload: DispatchRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).dispatch(
            ctx, booking_id,
            method=payload.method,
            tracking_reference=payload.tracking_reference,
            expected_delivery_at=payload.expected_delivery_at,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/return-in-transit")
def return_in_transit(
    booking_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).mark_return_in_transit(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/bookings/{booking_id}/confirm-return")
def confirm_return(
    booking_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).confirm_return(ctx, booking_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/kits/{kit_id}/inspections")
def inspect_kit(
    kit_id: UUID,
    payload: InspectionRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).inspect_kit(
            ctx, kit_id,
            inspection_type=payload.inspection_type,
            outcome=payload.outcome,
            checklist=payload.checklist,
            damage_notes=payload.damage_notes,
            missing_component_notes=payload.missing_component_notes,
            cleaning_status=payload.cleaning_status,
            booking_id=payload.booking_id,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/kits/{kit_id}/maintenance")
def record_maintenance(
    kit_id: UUID,
    payload: MaintenanceRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).record_maintenance(
            ctx, kit_id,
            maintenance_type=payload.maintenance_type,
            description=payload.description,
            status=payload.status,
            next_review_at=payload.next_review_at,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/exceptions")
def list_exceptions(
    status_filter: str | None = Query(default=None, alias="status"),
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return EquipmentApplicationService(unit_of_work).list_exceptions(ctx, status=status_filter)


@router.post("/exceptions/{exception_id}/resolve")
def resolve_exception(
    exception_id: UUID,
    payload: ExceptionResolveRequest,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        return EquipmentApplicationService(unit_of_work).resolve_exception(ctx, exception_id, resolution=payload.resolution)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/notifications")
def notifications(
    unread_only: bool = Query(default=False),
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    return EquipmentApplicationService(unit_of_work).list_notifications(ctx, unread_only=unread_only)


@router.post("/notifications/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_notification_read(
    notification_id: UUID,
    ctx: HubMemberContext = Depends(get_current_hub_member),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> None:
    EquipmentApplicationService(unit_of_work).mark_notification_read(ctx, notification_id)
