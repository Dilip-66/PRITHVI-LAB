"""Investigation session routes: lifecycle, groups, roles, credentials,
shared-device control, progress and results."""

from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from app.api.dependencies import (
    get_current_teacher,
    get_unit_of_work,
)
from app.core.config import get_settings
from app.core.domain_errors import (
    ConflictError,
    InvalidStateTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor
from app.schemas.investigation import (
    DistributeStudentsRequest,
    GroupBulkCreateRequest,
    GroupCreateRequest,
    GroupRenameRequest,
    InvestigationSessionCreateRequest,
    InvestigationSessionUpdateRequest,
    InvestigationSessionView,
    MemberAddRequest,
    RoleAssignRequest,
    RoleRotateRequest,
    SharedDeviceActivateRequest,
)
from app.services.classroom_results_application import (
    ClassroomResultsApplicationService,
)
from app.services.investigation_groups_application import (
    InvestigationGroupApplicationService,
)
from app.services.investigation_session_application import (
    InvestigationSessionApplicationService,
)
from app.services.investigation_support import (
    require_owned_session,
)
from app.services.shared_device_application import (
    SharedDeviceApplicationService,
)

router = APIRouter(tags=["Investigation Sessions"])


# --------------------------------------------------------------- #
# Error mapping
# --------------------------------------------------------------- #


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, PermissionDeniedError):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))
    if isinstance(exc, (ConflictError, InvalidStateTransitionError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        )
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
    )


def _session_view(session, classroom_name=None, counts=None) -> InvestigationSessionView:
    counts = counts or {}
    return InvestigationSessionView(
        session_id=session.session_id,
        classroom_id=session.classroom_id,
        classroom_name=classroom_name,
        title=session.title,
        experiment_key=session.experiment_key,
        experiment_version=session.experiment_version,
        access_mode=session.access_mode.value,
        status=session.status.value,
        created_at=session.created_at,
        expires_at=session.expires_at,
        started_at=session.started_at,
        paused_at=session.paused_at,
        closed_at=session.closed_at,
        group_count=counts.get("group_count", 0),
        submitted_count=counts.get("submitted_count", 0),
        reviewed_count=counts.get("reviewed_count", 0),
    )


def _counts(unit_of_work: UnitOfWork, session) -> dict:
    groups = unit_of_work.groups.list_by_session(session.session_id)
    experiments = unit_of_work.investigation.list_experiments_by_session(
        session.session_id
    )
    active_groups = [g for g in groups if g.status.value == "active"]
    submitted = sum(
        1 for e in experiments if e.status.value in ("submitted", "reviewed")
    )
    reviewed = sum(1 for e in experiments if e.status.value == "reviewed")
    return {
        "group_count": len(active_groups),
        "submitted_count": submitted,
        "reviewed_count": reviewed,
    }


def _classroom_name(unit_of_work: UnitOfWork, session) -> str | None:
    if session.classroom_id is None:
        return None
    classroom = unit_of_work.investigation.get_classroom_by_id(
        session.classroom_id
    )
    return classroom.name if classroom else None


# --------------------------------------------------------------- #
# Session CRUD
# --------------------------------------------------------------- #


@router.post("", status_code=status.HTTP_201_CREATED)
def create_session(
    payload: InvestigationSessionCreateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session, group_count = service.create_session(
            actor,
            classroom_id=payload.classroom_id,
            title=payload.title,
            access_mode=payload.access_mode,
            experiment_key=payload.experiment_key,
            experiment_version=payload.experiment_version,
            groups=payload.groups,
        )
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


@router.get("")
def list_sessions(
    classroom_id: UUID | None = Query(default=None),
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    sessions = (
        unit_of_work.investigation.list_sessions_by_classroom(classroom_id)
        if classroom_id
        else unit_of_work.investigation.list_sessions_by_owner(actor.actor_id)
    )
    # Classroom filter must still enforce ownership.
    views = []
    for session in sessions:
        if session.owner_actor_id != actor.actor_id:
            continue
        views.append(
            _session_view(
                session,
                classroom_name=_classroom_name(unit_of_work, session),
                counts=_counts(unit_of_work, session),
            ).model_dump(mode="json")
        )
    return views


@router.get("/{session_id}")
def get_session(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    try:
        session = require_owned_session(unit_of_work, session_id, actor)
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


@router.patch("/{session_id}")
def update_session(
    session_id: UUID,
    payload: InvestigationSessionUpdateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session = service.update_session(
            actor,
            session_id,
            title=payload.title,
            access_mode=payload.access_mode,
        )
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


# --------------------------------------------------------------- #
# Lifecycle
# --------------------------------------------------------------- #


@router.post("/{session_id}/start")
def start_session(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure code generation is not configured.",
        )

    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session, join_code, group_codes = service.start_session(
            actor,
            session_id,
            settings.JOIN_CODE_PEPPER,
        )
    except Exception as exc:
        raise _handle(exc) from exc

    group_names = {
        str(group.group_id): group.name
        for group in unit_of_work.groups.list_by_session(session_id)
    }

    view = _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    )
    return {
        **view.model_dump(mode="json"),
        "join_code": join_code,
        "group_codes": {
            group_names.get(group_id, group_id): code
            for group_id, code in group_codes.items()
        },
    }


@router.post("/{session_id}/pause")
def pause_session(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session = service.pause_session(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


@router.post("/{session_id}/resume")
def resume_session(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session, _, _ = service.resume_session(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


@router.post("/{session_id}/close")
def close_session(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        session = service.close_session(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc

    return _session_view(
        session,
        classroom_name=_classroom_name(unit_of_work, session),
        counts=_counts(unit_of_work, session),
    ).model_dump(mode="json")


# --------------------------------------------------------------- #
# Groups & members
# --------------------------------------------------------------- #


@router.get("/{session_id}/groups")
def list_groups(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[dict]:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.list_groups(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups", status_code=status.HTTP_201_CREATED)
def create_group(
    session_id: UUID,
    payload: GroupCreateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.create_group(actor, session_id, payload.name)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups/bulk", status_code=status.HTTP_201_CREATED)
def bulk_create_groups(
    session_id: UUID,
    payload: GroupBulkCreateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        created = service.bulk_create_groups(
            actor,
            session_id,
            payload.count,
            payload.prefix,
        )
    except Exception as exc:
        raise _handle(exc) from exc
    return {"created": created}


@router.patch("/{session_id}/groups/{group_id}")
def rename_group(
    session_id: UUID,
    group_id: UUID,
    payload: GroupRenameRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.rename_group(actor, session_id, group_id, payload.name)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups/{group_id}/archive")
def archive_group(
    session_id: UUID,
    group_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.archive_group(actor, session_id, group_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups/{group_id}/members", status_code=status.HTTP_201_CREATED)
def add_member(
    session_id: UUID,
    group_id: UUID,
    payload: MemberAddRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.add_member_by_name(
            actor,
            session_id,
            group_id,
            payload.display_name,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.delete("/{session_id}/groups/{group_id}/members/{student_actor_id}")
def remove_member(
    session_id: UUID,
    group_id: UUID,
    student_actor_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.remove_member(
            actor,
            session_id,
            group_id,
            student_actor_id,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups/{group_id}/members/{student_actor_id}/move")
def move_member(
    session_id: UUID,
    group_id: UUID,
    student_actor_id: UUID,
    target_group_id: UUID = Body(..., embed=True),
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.move_member(
            actor,
            session_id,
            group_id,
            student_actor_id,
            target_group_id,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/members/distribute")
def distribute_students(
    session_id: UUID,
    payload: DistributeStudentsRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.distribute_students(
            actor,
            session_id,
            payload.names,
            payload.group_size,
        )
    except Exception as exc:
        raise _handle(exc) from exc


# --------------------------------------------------------------- #
# Roles
# --------------------------------------------------------------- #


@router.post("/{session_id}/groups/{group_id}/roles")
def assign_roles(
    session_id: UUID,
    group_id: UUID,
    payload: RoleAssignRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        assignments = [
            (assignment.actor_id, assignment.role)
            for assignment in payload.assignments
        ]
        return {
            "assignments": service.set_roles(
                actor,
                session_id,
                group_id,
                assignments,
            )
        }
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/groups/{group_id}/roles/rotate")
def rotate_roles(
    session_id: UUID,
    group_id: UUID,
    payload: RoleRotateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return {
            "assignments": service.rotate_roles(
                actor,
                session_id,
                group_id,
                payload.steps,
            )
        }
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/{session_id}/roles")
def list_roles(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.list_roles(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


# --------------------------------------------------------------- #
# Access credentials
# --------------------------------------------------------------- #


@router.get("/{session_id}/access-codes")
def get_access_codes(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        return {
            "session_id": str(session_id),
            "credentials": service.get_credential_state(actor, session_id),
        }
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/access-codes")
def regenerate_access_codes(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure code generation is not configured.",
        )

    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        join_code, group_codes = service.regenerate_credentials(
            actor,
            session_id,
            settings.JOIN_CODE_PEPPER,
        )
    except Exception as exc:
        raise _handle(exc) from exc

    group_names = {
        str(group.group_id): group.name
        for group in unit_of_work.groups.list_by_session(session_id)
    }
    return {
        "session_id": str(session_id),
        "join_code": join_code,
        "group_codes": {
            group_names.get(group_id, group_id): code
            for group_id, code in group_codes.items()
        },
    }


@router.post("/{session_id}/access-codes/revoke")
def revoke_access_codes(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationSessionApplicationService(unit_of_work)
    try:
        revoked = service.revoke_credentials(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc
    return {
        "session_id": str(session_id),
        "revoked": revoked,
    }


# --------------------------------------------------------------- #
# Shared device
# --------------------------------------------------------------- #


@router.post("/{session_id}/shared-device/activate")
def shared_device_activate(
    session_id: UUID,
    payload: SharedDeviceActivateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure token generation is not configured.",
        )

    service = SharedDeviceApplicationService(unit_of_work)
    try:
        return service.activate_group(
            actor,
            session_id,
            payload.group_id,
            settings.JOIN_CODE_PEPPER,
        )
    except Exception as exc:
        raise _handle(exc) from exc


# Switching groups is the same server-authoritative operation as
# activating the next group: the previous pass is revoked by the epoch
# bump. A separate path keeps the client honest about the handover.
@router.post("/{session_id}/shared-device/switch")
def shared_device_switch(
    session_id: UUID,
    payload: SharedDeviceActivateRequest,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    settings = get_settings()
    if not settings.JOIN_CODE_PEPPER.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Secure token generation is not configured.",
        )

    service = SharedDeviceApplicationService(unit_of_work)
    try:
        return service.activate_group(
            actor,
            session_id,
            payload.group_id,
            settings.JOIN_CODE_PEPPER,
        )
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/shared-device/lock")
def shared_device_lock(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = SharedDeviceApplicationService(unit_of_work)
    try:
        return service.lock(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.post("/{session_id}/shared-device/unlock")
def shared_device_unlock(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = SharedDeviceApplicationService(unit_of_work)
    try:
        return service.unlock(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/{session_id}/shared-device/state")
def shared_device_state(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = SharedDeviceApplicationService(unit_of_work)
    try:
        return service.state(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


# --------------------------------------------------------------- #
# Progress / results
# --------------------------------------------------------------- #


@router.get("/{session_id}/progress")
def session_progress(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = InvestigationGroupApplicationService(unit_of_work)
    try:
        return service.get_progress(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc


@router.get("/{session_id}/results")
def session_results(
    session_id: UUID,
    actor: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> dict:
    service = ClassroomResultsApplicationService(unit_of_work)
    try:
        return service.session_results(actor, session_id)
    except Exception as exc:
        raise _handle(exc) from exc
