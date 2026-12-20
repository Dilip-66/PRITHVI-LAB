"""Teacher account provisioning.

Supabase owns authentication (sign-up, sign-in, password reset). After
sign-up or sign-in the frontend calls this endpoint once to link — or,
on very first sign-in, create — the teacher's internal actor.

Any authenticated Supabase user can create a teacher actor. The actor
type is assigned server-side and is never accepted from the client.
"""

import secrets
import httpx
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field

from app.api.dependencies import (
    _resolve_dev_actor,
    bearer_scheme,
    get_current_teacher,
    get_unit_of_work,
)
from app.core.config import get_settings
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType

router = APIRouter(tags=["Teacher Auth"])

_sync_limiter = None  # Will be imported lazily to avoid circular import


class TeacherSyncRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    invitation_token: str | None = Field(default=None)


class TeacherSyncResponse(BaseModel):
    actor_id: str
    display_name: str
    actor_type: str
    is_new: bool


class TeacherInvitationRequest(BaseModel):
    email: str = Field(min_length=1, max_length=254)


class TeacherInvitationResponse(BaseModel):
    invitation_id: str
    email: str
    token: str
    expires_at: str


class TeacherInvitationListItem(BaseModel):
    invitation_id: str
    email: str
    expires_at: str
    used_at: str | None
    created_at: str
    is_active: bool


def _clean_name(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = " ".join(raw.split()).strip()
    if len(cleaned) < 2:
        return None
    if len(cleaned) > 80:
        cleaned = cleaned[:80].rstrip()
    return cleaned


async def _resolve_supabase_user_profile(
    credentials: HTTPAuthorizationCredentials,
) -> tuple[UUID, str | None]:
    """Verify a Supabase access token and return (user_id, email).

    Raises HTTPException 401 on invalid token or 503 if the provider is
    unreachable.
    """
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        data = response.json()
        user_id = UUID(str(data["id"]))
        email = data.get("email")
    except (ValueError, TypeError, KeyError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication provider response.",
        ) from None

    return user_id, email


@router.post("/auth/sync", response_model=TeacherSyncResponse)
async def sync_teacher_account(
    payload: TeacherSyncRequest,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> TeacherSyncResponse:
    """Link a verified Supabase identity to a teacher actor.

    Creates the actor on first sign-in. Returns the existing actor on
    subsequent sign-ins.

    The actor type is hard-coded to TEACHER — the caller cannot request
    a different role.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Dev-only path: a pre-seeded teacher actor resolves directly.
    # _resolve_dev_actor is intentionally synchronous: it only checks the
    # configured development token and reads the seeded actor repository.
    # A non-match returns None so real Supabase JWT validation can continue.
    actor = _resolve_dev_actor(credentials, unit_of_work)
    user_id = None
    email = None
    if actor is None:
        user_id, email = await _resolve_supabase_user_profile(credentials)
        # Keep the repository contract enforced at this authentication
        # boundary even if a provider adapter returns a string.
        try:
            user_id = user_id if isinstance(user_id, UUID) else UUID(str(user_id))
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication provider user ID.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from None
        actor = unit_of_work.actors.get_by_user_id(user_id)

    if actor is not None:
        if actor.actor_type is not ActorType.TEACHER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This login belongs to a non-teacher account.",
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This teacher account is not active.",
            )
        return TeacherSyncResponse(
            actor_id=str(actor.actor_id),
            display_name=actor.display_name,
            actor_type=actor.actor_type.value,
            is_new=False,
        )

    # No existing actor. Create a new teacher actor.
    # Teacher provisioning is invitation-only: a valid, unused, unexpired
    # invitation whose email matches the Supabase account is mandatory.
    invitation_token = (payload.invitation_token or "").strip()
    if not invitation_token:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="An invitation token is required to create a teacher account.",
        )

    invitation = unit_of_work.investigation.get_teacher_invitation_by_token(
        invitation_token, for_update=True
    )
    if invitation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid, used, or expired invitation token.",
        )

    if email is None or invitation["email"] != email.strip().lower():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The invitation email does not match your account email.",
        )

    # Consume the single-use invitation.
    now = datetime.now(timezone.utc)
    unit_of_work.investigation.mark_teacher_invitation_used(
        invitation["invitation_id"], now
    )

    display_name = _clean_name(payload.display_name)
    if display_name is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Choose a display name (2–80 characters).",
        )

    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot provision a teacher account without a verified email.",
        )

    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name=display_name,
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    unit_of_work.actors.save(actor)

    return TeacherSyncResponse(
        actor_id=str(actor.actor_id),
        display_name=actor.display_name,
        actor_type=actor.actor_type.value,
        is_new=True,
    )


@router.post(
    "/invitations",
    status_code=status.HTTP_201_CREATED,
    response_model=TeacherInvitationResponse,
)
async def create_teacher_invitation(
    payload: TeacherInvitationRequest,
    teacher: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> TeacherInvitationResponse:
    """Create a single-use teacher invitation for a specific email.

    Only an authenticated, active teacher can create invitations. The
    invitation is bound to the invitee's email and expires after 7 days.
    The token is cryptographically secure and is returned only to the
    requesting teacher, who is expected to share it out-of-band.
    """
    # Normalize and validate the email.
    email = (payload.email or "").strip().lower()
    if not email or "@" not in email:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Enter a valid email address.",
        )

    # Reject duplicate active invitations for the same email.
    existing = unit_of_work.investigation.get_teacher_invitation_by_email(email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active invitation already exists for this email address.",
        )

    # Generate a cryptographically secure random invitation token.
    token = secrets.token_urlsafe(32)

    # Set expiry: 7 days from now, matching the convention used in tests.
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    invitation_id = uuid4()
    unit_of_work.investigation.create_teacher_invitation(
        invitation_id=invitation_id,
        email=email,
        token=token,
        invited_by_actor_id=teacher.actor_id,
        expires_at=expires_at,
    )

    return TeacherInvitationResponse(
        invitation_id=str(invitation_id),
        email=email,
        token=token,
        expires_at=expires_at.isoformat(),
    )


@router.get(
    "/invitations",
    response_model=list[TeacherInvitationListItem],
)
async def list_teacher_invitations(
    teacher: Actor = Depends(get_current_teacher),
    unit_of_work: UnitOfWork = Depends(get_unit_of_work),
) -> list[TeacherInvitationListItem]:
    """List this teacher's invitations without exposing invitation tokens."""
    rows = unit_of_work.investigation.list_teacher_invitations(
        teacher.actor_id
    )
    return [
        TeacherInvitationListItem(
            invitation_id=str(row["invitation_id"]),
            email=row["email"],
            expires_at=row["expires_at"].isoformat(),
            used_at=(
                row["used_at"].isoformat() if row["used_at"] is not None else None
            ),
            created_at=row["created_at"].isoformat(),
            is_active=bool(row["is_active"]),
        )
        for row in rows
    ]
