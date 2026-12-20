"""Bootstrap the first PRITHVI LAB owner.

The command-line entry point is a one-time administrative bootstrap for the
first owner. It requires a verified Supabase Auth user UUID and creates the
first active school-admin membership. It never accepts passwords, service-role
keys, access tokens, or actor types.

This is an operator-run CLI command, not a public HTTP endpoint. Subsequent
teacher onboarding continues through the existing invitation system
(POST /api/v1/teacher/invitations + POST /api/v1/teacher/auth/sync).

Usage (from backend/ with dependencies installed):

    python scripts/bootstrap_first_teacher.py <user_id> \
        --school-name "Example School" --display-name "First Owner"

The Supabase Auth user must already exist and have a confirmed email. Create
that user through the Supabase Dashboard or the normal Supabase sign-up flow;
this script does not create authentication users.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import datetime, timezone

from psycopg.types.json import Jsonb

from app.core.config import get_settings
from app.core.database import Database
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True, slots=True)
class BootstrapOwnerResult:
    """Result of an owner bootstrap or an idempotent repeat."""

    actor: Actor
    school_id: UUID
    already_configured: bool


def _clean_required_name(value: str, field_name: str, maximum: int) -> str:
    cleaned = " ".join((value or "").split()).strip()
    if not cleaned:
        raise ValueError(f"{field_name} is required.")
    if len(cleaned) > maximum:
        raise ValueError(
            f"{field_name} must be at most {maximum} characters."
        )
    return cleaned


def _verified_auth_user_exists(
    unit_of_work: UnitOfWork,
    user_id: UUID,
) -> None:
    """Require a confirmed, non-deleted, non-banned Supabase Auth user."""
    row = unit_of_work.connection.execute(
        """
        SELECT email_confirmed_at, deleted_at, banned_until
        FROM auth.users
        WHERE id = %s
        """,
        (user_id,),
    ).fetchone()

    if row is None:
        raise ValueError(
            "The supplied UUID is not an existing Supabase Auth user."
        )

    email_confirmed_at, deleted_at, banned_until = row
    if email_confirmed_at is None:
        raise ValueError(
            "The Supabase Auth user's email is not confirmed."
        )
    if deleted_at is not None:
        raise ValueError("The Supabase Auth user is deleted.")
    if banned_until is not None and banned_until > _now():
        raise ValueError("The Supabase Auth user is currently banned.")


def _active_owner(
    unit_of_work: UnitOfWork,
) -> tuple[UUID, UUID] | None:
    """Return (actor_id, school_id) for an existing active owner."""
    row = unit_of_work.connection.execute(
        """
        SELECT a.actor_id, sm.school_id
        FROM public.school_memberships sm
        JOIN public.actors a ON a.actor_id = sm.actor_id
        WHERE sm.role = 'admin'
          AND sm.status = 'active'
        ORDER BY sm.created_at, sm.membership_id
        LIMIT 1
        FOR UPDATE OF sm, a
        """
    ).fetchone()
    if row is None:
        return None
    return row[0], row[1]


def bootstrap_first_owner(
    unit_of_work: UnitOfWork,
    user_id: UUID,
    school_name: str,
    display_name: str = "First Owner",
    school_id: UUID | None = None,
) -> BootstrapOwnerResult:
    """Create or link the first verified owner inside one transaction.

    A transaction-scoped advisory lock serializes concurrent invocations,
    including the case where no owner row exists yet. Repeating the command
    for the same active owner is a no-op; a different user is rejected.

    Existing actors are never changed from student/guest to teacher. An
    existing active teacher linked to the verified Supabase user may receive
    the initial school-admin membership. If no actor is linked, a new teacher
    actor is created.
    """
    if not isinstance(unit_of_work, UnitOfWork):
        raise ValueError("unit_of_work must be a UnitOfWork instance.")
    if not isinstance(user_id, UUID):
        raise ValueError("user_id must be a UUID.")
    if school_id is not None and not isinstance(school_id, UUID):
        raise ValueError("school_id must be a UUID or None.")

    clean_school_name = _clean_required_name(
        school_name, "school_name", 160
    )
    clean_display_name = _clean_required_name(
        display_name or "First Owner", "display_name", 80
    )

    # Row locks cannot lock an empty result set. This transaction-scoped
    # advisory lock closes that concurrency gap for this local CLI.
    unit_of_work.connection.execute(
        "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
        ("prithvi_lab:first_owner_bootstrap:v1",),
    )

    _verified_auth_user_exists(unit_of_work, user_id)

    owner = _active_owner(unit_of_work)
    if owner is not None:
        owner_actor_id, owner_school_id = owner
        owner_actor = unit_of_work.actors.get_by_id(owner_actor_id)
        if owner_actor is not None and owner_actor.user_id == user_id:
            return BootstrapOwnerResult(
                actor=owner_actor,
                school_id=owner_school_id,
                already_configured=True,
            )
        raise ValueError(
            "An active owner already exists. Bootstrap cannot replace it."
        )

    actor = unit_of_work.actors.get_by_user_id(user_id)
    if actor is not None:
        if actor.actor_type is not ActorType.TEACHER:
            raise ValueError(
                "The verified Supabase user is already linked to a "
                "non-teacher account; it will not be promoted."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise ValueError(
                "The linked teacher actor is not active; it will not be "
                "promoted by bootstrap."
            )
    else:
        actor = Actor(
            actor_id=uuid4(),
            actor_type=ActorType.TEACHER,
            display_name=clean_display_name,
            status=ActorStatus.ACTIVE,
            user_id=user_id,
        )
        unit_of_work.actors.save(actor)

    if school_id is None:
        school_id = uuid4()
        unit_of_work.connection.execute(
            """
            INSERT INTO public.schools (
                school_id, name, address, is_active
            )
            VALUES (%s, %s, %s, TRUE)
            """,
            (school_id, clean_school_name, Jsonb({})),
        )
    else:
        school = unit_of_work.connection.execute(
            """
            SELECT is_active
            FROM public.schools
            WHERE school_id = %s
            FOR UPDATE
            """,
            (school_id,),
        ).fetchone()
        if school is None:
            raise ValueError("The requested school does not exist.")
        if not school[0]:
            raise ValueError("The requested school is not active.")

    unit_of_work.connection.execute(
        """
        INSERT INTO public.school_memberships (
            school_id, actor_id, role, status
        )
        VALUES (%s, %s, 'admin', 'active')
        ON CONFLICT (school_id, actor_id)
        DO UPDATE SET
            role = 'admin',
            status = 'active',
            updated_at = now()
        """,
        (school_id, actor.actor_id),
    )

    unit_of_work.investigation.record_audit_event(
        actor_id=actor.actor_id,
        session_id=None,
        classroom_id=None,
        action="bootstrap_first_owner",
        details={
            "user_id": str(user_id),
            "school_id": str(school_id),
        },
        created_at=_now(),
    )

    return BootstrapOwnerResult(
        actor=actor,
        school_id=school_id,
        already_configured=False,
    )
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
    """CLI entry point for the operator-run first-owner bootstrap."""
    parser = argparse.ArgumentParser(
        description=(
            "Create or link the first verified teacher owner. "
            "Never creates Supabase Auth users."
        )
    )
    parser.add_argument(
        "user_id",
        help="UUID of an existing, email-confirmed Supabase Auth user.",
    )
    parser.add_argument(
        "--school-name",
        required=True,
        help="Name for the initial school.",
    )
    parser.add_argument(
        "--display-name",
        default="First Owner",
        help="Teacher display name (default: First Owner).",
    )
    parser.add_argument(
        "--school-id",
        help=(
            "Existing active school UUID. Omit to create the initial school "
            "atomically."
        ),
    )
    args = parser.parse_args()

    try:
        user_id = UUID(args.user_id)
    except (ValueError, AttributeError):
        print(f"Invalid user UUID: {args.user_id}")
        raise SystemExit(1)

    school_id = None
    if args.school_id:
        try:
            school_id = UUID(args.school_id)
        except (ValueError, AttributeError):
            print(f"Invalid school UUID: {args.school_id}")
            raise SystemExit(1)

    settings = get_settings()
    if not settings.DATABASE_URL.strip():
        print("Bootstrap failed: DATABASE_URL is not configured.")
        raise SystemExit(1)

    database = Database(settings.DATABASE_URL)
    database.open()
    try:
        with UnitOfWork(database) as uow:
            try:
                result = bootstrap_first_owner(
                    uow,
                    user_id,
                    school_name=args.school_name,
                    display_name=args.display_name,
                    school_id=school_id,
                )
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

    if result.already_configured:
        print(
            "Bootstrap already complete for this owner "
            f"(actor={result.actor.actor_id}, school={result.school_id})."
        )
    else:
        print(
            "Bootstrap complete: owner ready "
            f"(actor={result.actor.actor_id}, school={result.school_id})."
        )


if __name__ == "__main__":
    main()
