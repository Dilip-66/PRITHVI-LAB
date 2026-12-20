"""Bootstrap the first teacher actor.

One-time administrative bootstrap. Only creates a teacher actor when no
teacher actor already exists in the database. Requires a Supabase Auth
user UUID supplied by the administrator. Runs atomically inside a
database transaction.

This is an operator-run CLI command, not a public HTTP endpoint. Teacher
actors are never self-provisioned through this path after the first one
exists; subsequent teacher onboarding continues through the existing
invitation system (POST /api/v1/teacher/invitations +
POST /api/v1/teacher/auth/sync).

Usage (from backend/ with dependencies installed):

    python scripts/bootstrap_first_teacher.py <user_id> [display_name]

Arguments:
    user_id        Supabase Auth user UUID (required).
    display_name   Optional display name (default: "First Teacher").
"""

import sys
from pathlib import Path
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.database import Database
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType


def _now() -> datetime:
    return datetime.now(timezone.utc)


def bootstrap_first_teacher(
    unit_of_work: UnitOfWork,
    user_id: UUID,
    display_name: str = "First Teacher",
) -> Actor:
    """Create the first teacher actor if none already exists.

    Runs atomically inside the caller's Unit of Work transaction.

    Requirements enforced:
        * No teacher actor may already exist (bootstrap is one-time).
        * The Supabase user ID must be a valid UUID.
        * The Supabase user ID must not already be linked to any actor.
        * A non-teacher actor with the same user_id is never upgraded.
        * The created actor is always ActorType.TEACHER, server-controlled.
        * An audit event is recorded for the bootstrap action.

    Raises:
        ValueError: If bootstrap cannot proceed (teachers exist, identity
                    already linked, invalid input, etc.).
    """
    if not isinstance(unit_of_work, UnitOfWork):
        raise ValueError("unit_of_work must be a UnitOfWork instance.")

    if not isinstance(user_id, UUID):
        raise ValueError("user_id must be a UUID.")

    cleaned_name = (display_name or "").strip()
    if not cleaned_name:
        cleaned_name = "First Teacher"

    # --- Check whether any teacher actor already exists. ---------------
    # FOR UPDATE locks any matching teacher rows so a concurrent
    # bootstrap that already created a teacher will block here until the
    # first transaction commits, then see the existing teacher and deny.
    cursor = unit_of_work.connection.execute(
        """
        SELECT actor_id
        FROM public.actors
        WHERE actor_type = 'teacher'
        FOR UPDATE
        LIMIT 1
        """
    )
    if cursor.fetchone() is not None:
        raise ValueError(
            "Bootstrap not needed: teacher actor(s) already exist. "
            "Use the invitation system to onboard additional teachers."
        )

    # --- Reject if the Supabase user ID is already linked to any actor. -
    existing_actor = unit_of_work.actors.get_by_user_id(user_id)
    if existing_actor is not None:
        if existing_actor.actor_type is ActorType.TEACHER:
            raise ValueError(
                "This Supabase user is already linked to a teacher actor."
            )
        raise ValueError(
            "Cannot upgrade an existing non-teacher account to teacher."
        )

    # --- Create the teacher actor (server-controlled type). ------------
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name=cleaned_name,
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    unit_of_work.actors.save(actor)

    # --- Record an audit event. ----------------------------------------
    unit_of_work.investigation.record_audit_event(
        actor_id=actor.actor_id,
        session_id=None,
        classroom_id=None,
        action="bootstrap_first_teacher",
        details={"user_id": str(user_id)},
        created_at=_now(),
    )

    return actor


def main() -> None:
    """CLI entry point for operator-run bootstrap."""
    if len(sys.argv) < 2:
        print(
            "Usage: python scripts/bootstrap_first_teacher.py "
            "<user_id> [display_name]"
        )
        print("  user_id:    Supabase Auth user UUID (required).")
        print(
            "  display_name: Optional display name "
            "(default: 'First Teacher')."
        )
        raise SystemExit(1)

    try:
        user_id = UUID(sys.argv[1])
    except (ValueError, AttributeError):
        print(f"Invalid user UUID: {sys.argv[1]}")
        raise SystemExit(1)

    display_name = sys.argv[2] if len(sys.argv) > 2 else "First Teacher"

    settings = get_settings()
    if not settings.DATABASE_URL.strip():
        print("Bootstrap failed: DATABASE_URL is not configured.")
        raise SystemExit(1)

    database = Database(settings.DATABASE_URL)
    database.open()
    try:
        with UnitOfWork(database) as uow:
            try:
                actor = bootstrap_first_teacher(uow, user_id, display_name)
            except ValueError as exc:
                # The Unit of Work context manager rolls back on exception.
                print(f"Bootstrap failed: {exc}")
                raise SystemExit(1)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - fail safely on any error
        print(f"Bootstrap failed: {exc}")
        raise SystemExit(1)
    finally:
        database.close()

    print(f"Bootstrap complete: teacher actor created ({actor.actor_id})")


if __name__ == "__main__":
    main()
