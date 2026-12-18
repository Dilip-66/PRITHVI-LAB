"""Student account provisioning.

Supabase owns authentication (sign-up, sign-in, password reset). After
sign-up or sign-in the frontend calls this endpoint once to link — or,
on very first sign-in, create — the student's internal actor. The
account is the identity; the classroom code only grants membership.
"""

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.api.dependencies import (
    _resolve_dev_student,
    _resolve_supabase_user_id,
    bearer_scheme,
    get_unit_of_work,
)
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType
from app.security.rate_limit import SlidingWindowRateLimiter

router = APIRouter(tags=["Student Auth"])

_sync_limiter = SlidingWindowRateLimiter(30, 60)


class StudentSyncRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)


class StudentSyncResponse(BaseModel):
    actor_id: str
    display_name: str
    actor_type: str
    is_new: bool


def _clean_name(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = " ".join(raw.split()).strip()
    if len(cleaned) < 2:
        return None
    if len(cleaned) > 80:
        cleaned = cleaned[:80].rstrip()
    return cleaned


@router.post("/auth/sync", response_model=StudentSyncResponse)
async def sync_student_account(
    payload: StudentSyncRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> StudentSyncResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Dev-only path: a pre-seeded student actor resolves directly.
    actor = _resolve_dev_student(credentials, unit_of_work)
    user_id = None
    if actor is None:
        user_id = await _resolve_supabase_user_id(credentials)
        key = f"sync:{user_id}"
        if not _sync_limiter.hit(key):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many sign-in attempts — wait a minute.",
            )
        actor = unit_of_work.actors.get_by_user_id(user_id)

    if actor is not None:
        if actor.actor_type is not ActorType.STUDENT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This login belongs to a non-student account.",
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This student account is not active.",
            )
        return StudentSyncResponse(
            actor_id=str(actor.actor_id),
            display_name=actor.display_name,
            actor_type=actor.actor_type.value,
            is_new=False,
        )

    display_name = _clean_name(payload.display_name)
    if display_name is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Choose a display name (2–80 characters).",
        )

    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name=display_name,
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    unit_of_work.actors.save(actor)

    return StudentSyncResponse(
        actor_id=str(actor.actor_id),
        display_name=actor.display_name,
        actor_type=actor.actor_type.value,
        is_new=True,
    )
