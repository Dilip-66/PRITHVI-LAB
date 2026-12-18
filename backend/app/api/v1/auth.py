"""Authentication helper routes.

Authentication itself is delegated to the configured provider (Supabase
verified bearer tokens) or, in non-production development only, the
seeded development token. These routes expose the resolved identity so
the frontend can render an authenticated shell.
"""

from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_actor
from app.models.identity import Actor

router = APIRouter(tags=["Authentication"])


@router.get("/me")
def auth_me(actor: Actor = Depends(get_current_actor)) -> dict:
    """Return the authenticated actor's profile."""
    return {
        "actor_id": str(actor.actor_id),
        "actor_type": actor.actor_type.value,
        "display_name": actor.display_name,
        "status": actor.status.value,
    }


@router.post("/logout")
def auth_logout(actor: Actor = Depends(get_current_actor)) -> dict:
    """Stateless logout acknowledgement.

    Bearer tokens are not stored server-side; the client discards its
    copy. Group workspace passes remain revocable by the teacher via
    access-code regeneration.
    """
    return {"status": "logged_out"}
