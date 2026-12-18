"""Shared FastAPI dependencies for PRITHVI LAB."""

import hmac
from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import InvestigationStatus
from app.security.group_tokens import (
    TOKEN_TYPE_GROUP,
    TOKEN_TYPE_SHARED_DEVICE,
    GroupTokenError,
    decode_group_token,
)

bearer_scheme = HTTPBearer(auto_error=False)


def get_unit_of_work(request: Request) -> Iterator[UnitOfWork]:
    """Provide one transactional Unit of Work per request."""
    database = getattr(request.app.state, "database", None)

    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured or available.",
        )

    with UnitOfWork(database) as unit_of_work:
        yield unit_of_work


def _unauthorized(detail: str = "Invalid or missing authentication credentials.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _resolve_dev_actor(
    credentials: HTTPAuthorizationCredentials,
    unit_of_work: UnitOfWork,
) -> Actor | None:
    """Resolve a development-only bearer token to a seeded actor.

    Only honoured in non-production environments with both DEV_AUTH_TOKEN
    and DEV_AUTH_ACTOR_ID explicitly configured. Returns None otherwise.
    """
    settings = get_settings()

    if settings.ENVIRONMENT.lower() == "production":
        return None

    token = settings.DEV_AUTH_TOKEN.strip()
    actor_id_raw = settings.DEV_AUTH_ACTOR_ID.strip()

    if not token or not actor_id_raw:
        return None

    if not hmac.compare_digest(credentials.credentials, token):
        return None

    try:
        actor_id = UUID(actor_id_raw)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Development authentication is misconfigured.",
        ) from None

    actor = unit_of_work.actors.get_by_id(actor_id)

    if actor is None or actor.status is not ActorStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Development actor is not available.",
        )

    return actor


def verify_group_token(
    credentials: HTTPAuthorizationCredentials,
    unit_of_work: UnitOfWork,
):
    """Fully verify a scoped group token and return its payload.

    The session must be ACTIVE, the token epoch must match the session's
    current access epoch, and shared-device tokens additionally require the
    workspace to reference the same group and be unlocked.
    """
    settings = get_settings()

    try:
        payload = decode_group_token(
            credentials.credentials,
            secret=settings.JOIN_CODE_PEPPER,
        )
    except GroupTokenError as exc:
        raise _unauthorized(str(exc)) from None

    session = unit_of_work.investigation.get_investigation_session(
        payload.session_id
    )

    if session is None:
        raise _unauthorized("This group workspace no longer exists.")

    if session.status is not InvestigationStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "This investigation is not active. Work is preserved; "
                "the session must be resumed by the teacher."
            ),
        )

    if payload.access_epoch != session.access_epoch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "This workspace pass has been revoked. Ask the teacher "
                "to re-open the workspace."
            ),
        )

    if payload.token_type == TOKEN_TYPE_GROUP:
        if session.access_mode.value != "student_devices":
            raise _unauthorized(
                "This workspace pass is not valid for this session."
            )
    elif payload.token_type == TOKEN_TYPE_SHARED_DEVICE:
        state = unit_of_work.investigation.get_workspace_state(
            session.session_id
        )
        if (
            state is None
            or state.locked
            or state.active_group_id != payload.group_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The shared device workspace is locked or has moved to another group.",
            )

    membership = unit_of_work.groups.get_membership(
        payload.group_id,
        payload.runner_actor_id,
    )

    if membership is None or not membership.is_active:
        raise _unauthorized("This workspace pass is no longer valid.")

    return payload


def _resolve_group_token(
    credentials: HTTPAuthorizationCredentials,
    unit_of_work: UnitOfWork,
) -> Actor:
    """Resolve a scoped group access token to its runner actor."""
    payload = verify_group_token(credentials, unit_of_work)

    actor = unit_of_work.actors.get_by_id(payload.runner_actor_id)

    if actor is None or actor.status is not ActorStatus.ACTIVE:
        raise _unauthorized("This workspace pass is no longer valid.")

    return actor


async def get_group_token_payload(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
):
    """Resolve and verify the bearer scoped token; return its payload."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    if not credentials.credentials.startswith("grp."):
        raise _unauthorized("A group workspace pass is required.")

    return verify_group_token(credentials, unit_of_work)


async def _resolve_supabase_user_id(
    credentials: HTTPAuthorizationCredentials,
) -> UUID:
    """Verify a Supabase access token and return the user's UUID."""
    settings = get_settings()
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is not configured.",
        )

    url = f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user"
    headers = {
        "apikey": settings.SUPABASE_KEY,
        "Authorization": f"Bearer {credentials.credentials}",
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url, headers=headers)
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication provider is temporarily unavailable.",
        ) from None

    if response.status_code != status.HTTP_200_OK:
        raise _unauthorized()

    try:
        return UUID(response.json()["id"])
    except (ValueError, TypeError, KeyError):
        raise _unauthorized() from None


async def get_current_actor(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> Actor:
    """Verify a bearer token and resolve its active internal actor.

    Supports Supabase access tokens (verified via the authentication
    provider), the development-only dev token (non-production only), and
    scoped group access tokens (group workspaces).
    """
    unauthorized = _unauthorized()

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    if credentials.credentials.startswith("grp."):
        return _resolve_group_token(credentials, unit_of_work)

    dev_actor = _resolve_dev_actor(credentials, unit_of_work)
    if dev_actor is not None:
        return dev_actor

    hub_actor = _resolve_dev_hub(credentials, unit_of_work)
    if hub_actor is not None:
        return hub_actor


    user_id = await _resolve_supabase_user_id(credentials)

    actor = unit_of_work.actors.get_by_user_id(user_id)

    if actor is None or actor.status is not ActorStatus.ACTIVE:
        raise unauthorized

    return actor


@dataclass(frozen=True)
class SchoolMemberContext:
    """An authenticated school staff member and their school."""

    actor: Actor
    school_id: UUID
    school_name: str
    role: str


@dataclass(frozen=True)
class HubMemberContext:
    """An authenticated hub operator and the hub(s) they belong to."""

    actor: Actor
    hub_ids: tuple[UUID, ...]
    role_by_hub: dict[UUID, str]

    def role_for(self, hub_id: UUID) -> str | None:
        return self.role_by_hub.get(hub_id)


def _require_staff_actor(actor: Actor) -> Actor:
    if actor.actor_type is ActorType.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Equipment booking is managed by authorised school staff, not student accounts.",
        )
    if actor.status is not ActorStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is not active.",
        )
    return actor


async def get_current_school_member(
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> SchoolMemberContext:
    """Require an active school membership (teacher or admin)."""
    _require_staff_actor(actor)
    membership = unit_of_work.equipment.school_membership_for(actor.actor_id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authorised school staff can manage equipment bookings.",
        )
    return SchoolMemberContext(
        actor=actor,
        school_id=membership["school_id"],
        school_name=membership["school_name"],
        role=membership["role"],
    )


async def get_current_school_admin(
    ctx: SchoolMemberContext = Depends(get_current_school_member),
) -> SchoolMemberContext:
    if ctx.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A school administrator role is required.",
        )
    return ctx


async def get_current_hub_member(
    actor: Actor = Depends(get_current_actor),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> HubMemberContext:
    """Require an active hub membership (operator or manager)."""
    _require_staff_actor(actor)
    memberships = unit_of_work.equipment.hub_memberships_for(actor.actor_id)
    if not memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authorised hub operators can manage hub inventory.",
        )
    hub_ids = tuple(m["hub_id"] for m in memberships)
    role_by_hub = {m["hub_id"]: m["role"] for m in memberships}
    return HubMemberContext(actor=actor, hub_ids=hub_ids, role_by_hub=role_by_hub)


async def get_current_teacher(
    actor: Actor = Depends(get_current_actor),
) -> Actor:
    """Resolve the actor and require an ACTIVE teacher identity."""
    if actor.actor_type is not ActorType.TEACHER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A teacher account is required for this operation.",
        )

    if actor.status is not ActorStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This teacher account is not active.",
        )

    return actor


def _resolve_dev_student(
    credentials: HTTPAuthorizationCredentials,
    unit_of_work: UnitOfWork,
) -> Actor | None:
    """Dev-only student token for exercising the account portal path."""
    settings = get_settings()

    if settings.ENVIRONMENT.lower() == "production":
        return None

    token = settings.DEV_AUTH_STUDENT_TOKEN.strip()
    actor_id_raw = settings.DEV_AUTH_STUDENT_ACTOR_ID.strip()

    if not token or not actor_id_raw:
        return None

    if not hmac.compare_digest(credentials.credentials, token):
        return None

    try:
        actor_id = UUID(actor_id_raw)
    except ValueError:
        return None

    actor = unit_of_work.actors.get_by_id(actor_id)

    if (
        actor is None
        or actor.status is not ActorStatus.ACTIVE
        or actor.actor_type is not ActorType.STUDENT
    ):
        return None

    return actor


def _resolve_dev_hub(
    credentials: HTTPAuthorizationCredentials,
    unit_of_work: UnitOfWork,
) -> Actor | None:
    """Dev-only hub-operator token for the equipment workspace."""
    settings = get_settings()

    if settings.ENVIRONMENT.lower() == "production":
        return None

    token = settings.DEV_AUTH_HUB_TOKEN.strip()
    actor_id_raw = settings.DEV_AUTH_HUB_ACTOR_ID.strip()

    if not token or not actor_id_raw:
        return None

    if not hmac.compare_digest(credentials.credentials, token):
        return None

    try:
        actor_id = UUID(actor_id_raw)
    except ValueError:
        return None

    actor = unit_of_work.actors.get_by_id(actor_id)

    if actor is None or actor.status is not ActorStatus.ACTIVE:
        return None

    return actor


@dataclass(frozen=True)
class StudentContext:
    """Authenticated student context for the portal.

    Two kinds of authentication are accepted:

    - ``account`` — a Supabase-linked student account (identity), with
      its classroom memberships resolved from the membership records.
    - ``group`` — a scoped ``grp.*`` pass (an investigation group
      workspace), in which case the group session is the context.
    """

    actor: Actor
    token: "GroupTokenPayload | None" = None
    kind: str = "group"
    memberships: tuple = ()


async def get_current_student(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> StudentContext:
    """Resolve a student to an authenticated portal context."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    if credentials.credentials.startswith("grp."):
        payload = verify_group_token(credentials, unit_of_work)
        actor = unit_of_work.actors.get_by_id(payload.runner_actor_id)
        if actor is None or actor.status is not ActorStatus.ACTIVE:
            raise _unauthorized("This student pass is no longer valid.")
        return StudentContext(actor=actor, token=payload, kind="group")

    actor = _resolve_dev_student(credentials, unit_of_work)
    if actor is None:
        user_id = await _resolve_supabase_user_id(credentials)
        actor = unit_of_work.actors.get_by_user_id(user_id)

    if actor is None:
        raise _unauthorized(
            "No student account is linked to this login. Complete sign-up first."
        )

    if actor.actor_type is not ActorType.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A student account is required for this operation.",
        )

    if actor.status is not ActorStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This student account is not active.",
        )

    memberships = tuple(
        unit_of_work.memberships.list_active_classrooms_by_actor(actor.actor_id)
    )
    return StudentContext(
        actor=actor,
        token=None,
        kind="account",
        memberships=memberships,
    )
