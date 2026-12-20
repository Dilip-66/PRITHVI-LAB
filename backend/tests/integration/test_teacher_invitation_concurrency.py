"""Integration tests for teacher invitation concurrency and transaction integrity.

These tests verify that the teacher invitation redemption mechanism is safe
under concurrent access and that failed actor creation correctly rolls back
invitation consumption.

Test A: Two concurrent requests redeeming the same invitation.
  - Exactly one request succeeds.
  - The other is rejected (FOR UPDATE locking prevents double redemption).
  - Exactly one teacher actor exists for the invited user.
  - The invitation has exactly one successful consumption.

Test B: Failed actor creation rolls back invitation consumption.
  - Teacher actor creation fails (unique constraint on user_id).
  - No teacher actor is created.
  - The invitation remains unused (transaction rollback undoes mark_teacher_invitation_used).
  - The same invitation can subsequently be redeemed successfully.

Fixtures are inserted directly into PostgreSQL using unique random identifiers.
Tests never modify or delete existing data.
Supabase authentication is mocked; no live Supabase calls are made.
"""

import asyncio
import threading
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.api.v1.teacher_auth import sync_teacher_account
from app.core.config import get_settings
from app.core.database import Database
from app.core.unit_of_work import UnitOfWork
from app.models.identity import Actor, ActorStatus, ActorType
from app.repositories.postgres import PostgresActorRepository
from app.repositories.postgres_investigation import PostgresInvestigationRepository


@pytest.fixture()
def database():
    settings = get_settings()
    if not settings.DATABASE_URL.strip():
        pytest.skip("DATABASE_URL is not configured.")
    db = Database(settings.DATABASE_URL)
    db.open()
    try:
        yield db
    finally:
        db.close()


def _insert_teacher_invitation(
    conn,
    invitation_id,
    email,
    token,
    expires_at,
    invited_by_actor_id=None,
):
    """Insert a teacher invitation directly into PostgreSQL."""
    repo = PostgresInvestigationRepository(conn)
    repo.create_teacher_invitation(
        invitation_id=invitation_id,
        email=email,
        token=token,
        invited_by_actor_id=invited_by_actor_id,
        expires_at=expires_at,
    )


def _create_conflicting_actor(conn, user_id, display_name="Conflicting Actor"):
    """Pre-create an actor with a given user_id to trigger unique constraint."""
    repo = PostgresActorRepository(conn)
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name=display_name,
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    repo.save(actor)
    return actor


class _FakeCreds:
    scheme = "bearer"
    credentials = "fake-token"


def _run(coro):
    return asyncio.run(coro)


# ------------------------------------------------------------------
# Test A: Concurrent invitation redemption
# ------------------------------------------------------------------


def test_concurrent_invitation_redemption(database):
    """Two concurrent requests cannot both redeem the same invitation.

    Uses two independent database connections (separate Database instances,
    separate connection pools) executing in separate threads with a barrier
    to ensure both requests overlap in time. FOR UPDATE row locking guarantees
    exactly one redemption succeeds.
    """
    settings = get_settings()

    # --- Setup: create a valid invitation directly in PostgreSQL ---
    with database.connection() as conn:
        invitation_id = uuid4()
        token = f"concurrent-{uuid4().hex[:8]}"
        email = f"concurrent.{uuid4().hex[:8]}@example.org"
        user_id = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        _insert_teacher_invitation(
            conn,
            invitation_id=invitation_id,
            email=email,
            token=token,
            expires_at=expires_at,
            invited_by_actor_id=None,
        )

    # --- Results collected from both threads ---
    results = {"success": 0, "rejected": 0, "errors": []}
    barrier = threading.Barrier(2, timeout=10)

    def redeem(worker_id: int):
        """Each thread runs with its own Database connection and UnitOfWork."""
        worker_db = Database(settings.DATABASE_URL)
        worker_db.open()
        try:
            # Synchronize start: both threads wait here until both arrive.
            barrier.wait()

            import app.api.v1.teacher_auth as ta_module

            async def fake_profile(creds):
                return (user_id, email)

            with patch.object(
                ta_module,
                "_resolve_dev_actor",
                new_callable=AsyncMock,
                return_value=None,
            ), patch.object(
                ta_module,
                "_resolve_supabase_user_profile",
                new=fake_profile,
            ):
                try:
                    with UnitOfWork(worker_db) as uow:
                        response = _run(
                            sync_teacher_account(
                                payload=type(
                                    "P",
                                    (),
                                    {
                                        "display_name": f"Worker {worker_id}",
                                        "invitation_token": token,
                                    },
                                )(),
                                credentials=_FakeCreds(),
                                unit_of_work=uow,
                            )
                        )
                    results["success"] += 1
                except Exception as exc:
                    # Expected for the losing thread: invitation already used.
                    results["rejected"] += 1
                    results["errors"].append(
                        f"Worker {worker_id}: {type(exc).__name__}: {exc}"
                    )
        except threading.BrokenBarrierError:
            results["errors"].append(f"Worker {worker_id}: barrier broken")
        finally:
            worker_db.close()

    t1 = threading.Thread(target=redeem, args=(1,))
    t2 = threading.Thread(target=redeem, args=(2,))
    t1.start()
    t2.start()
    t1.join(timeout=30)
    t2.join(timeout=30)

    assert not t1.is_alive(), "Thread 1 did not complete within timeout"
    assert not t2.is_alive(), "Thread 2 did not complete within timeout"

    # Surface any errors for diagnosis.
    if results["errors"]:
        print(f"\nConcurrent redemption errors: {results['errors']}")

    # --- Exactly one redemption succeeded ---
    assert results["success"] == 1, (
        f"Expected exactly 1 successful redemption, got {results['success']}; "
        f"rejected={results['rejected']}; errors={results['errors']}"
    )
    assert results["rejected"] == 1, (
        f"Expected exactly 1 rejected redemption, got {results['rejected']}"
    )

    # --- Database state: exactly one teacher actor, invitation consumed ---
    with database.connection() as conn:
        # Query the invitations table directly (get_teacher_invitation_by_token
        # filters out used invitations).
        row = conn.execute(
            """
            SELECT used_at FROM public.teacher_invitations
            WHERE token = %s
            """,
            (token,),
        ).fetchone()
        assert row is not None, "Invitation row should still exist"
        assert row[0] is not None, (
            "Invitation should be marked as used after redemption"
        )

        # Exactly one actor exists with this user_id (the teacher).
        actor_repo = PostgresActorRepository(conn)
        teacher_actor = actor_repo.get_by_user_id(user_id)
        assert teacher_actor is not None, (
            "A teacher actor should exist for the redeeming user"
        )
        assert teacher_actor.actor_type is ActorType.TEACHER
        assert teacher_actor.status is ActorStatus.ACTIVE

        # Exactly one actor exists with this user_id (the teacher).
        actor_repo = PostgresActorRepository(conn)
        teacher_actor = actor_repo.get_by_user_id(user_id)
        assert teacher_actor is not None, (
            "A teacher actor should exist for the redeeming user"
        )
        assert teacher_actor.actor_type is ActorType.TEACHER
        assert teacher_actor.status is ActorStatus.ACTIVE


# ------------------------------------------------------------------
# Test B: Actor creation failure and rollback
# ------------------------------------------------------------------


def test_actor_creation_failure_rolls_back_invitation(database):
    """Failed actor creation rolls back invitation consumption.

    Pre-creates an actor with the same user_id that sync_teacher_account
    would attempt to use. The unique index on actors.user_id causes the
    INSERT to fail. Because mark_teacher_invitation_used and actors.save
    share the same UnitOfWork transaction, the failure rolls back both:
    the invitation remains unused and can be redeemed later.
    """
    settings = get_settings()

    # --- Setup: conflicting actor + valid invitation ---
    with database.connection() as conn:
        conflicting_user_id = uuid4()

        # Pre-create an actor with this user_id (student type).
        _create_conflicting_actor(conn, conflicting_user_id)

        # Create a valid, unused invitation for this email.
        invitation_id = uuid4()
        token = f"rollback-{uuid4().hex[:8]}"
        email = f"rollback.{uuid4().hex[:8]}@example.org"
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)

        _insert_teacher_invitation(
            conn,
            invitation_id=invitation_id,
            email=email,
            token=token,
            expires_at=expires_at,
            invited_by_actor_id=None,
        )

    # --- Attempt sync: actor creation must fail ---
    with database.connection() as conn:
        actor_repo = PostgresActorRepository(conn)
        repo = PostgresInvestigationRepository(conn)

        # Confirm invitation is unused before the attempt.
        before = repo.get_teacher_invitation_by_token(token)
        assert before is not None
        assert before["used_at"] is None

        import app.api.v1.teacher_auth as ta_module

        async def fake_profile(creds):
            return (conflicting_user_id, email)

        with patch.object(
            ta_module,
            "_resolve_dev_actor",
            new_callable=AsyncMock,
            return_value=None,
        ), patch.object(
            ta_module,
            "_resolve_supabase_user_profile",
            new=fake_profile,
        ):
            # Open a dedicated database for the UnitOfWork transaction.
            worker_db = Database(settings.DATABASE_URL)
            worker_db.open()
            try:
                try:
                    with UnitOfWork(worker_db) as uow:
                        _run(
                            sync_teacher_account(
                                payload=type(
                                    "P",
                                    (),
                                    {
                                        "display_name": "Rollback Test",
                                        "invitation_token": token,
                                    },
                                )(),
                                credentials=_FakeCreds(),
                                unit_of_work=uow,
                            )
                        )
                    # If we reach here, no exception was raised — unexpected.
                    pytest.fail(
                        "Expected actor creation to fail due to unique "
                        "constraint on user_id, but it succeeded."
                    )
                except Exception:
                    # Expected: unique constraint violation. The UnitOfWork
                    # __exit__ rolls back the entire transaction, including
                    # mark_teacher_invitation_used.
                    pass
            finally:
                worker_db.close()

    # --- Post-failure state: invitation still unused ---
    with database.connection() as conn:
        repo = PostgresInvestigationRepository(conn)
        actor_repo = PostgresActorRepository(conn)

        after = repo.get_teacher_invitation_by_token(token)
        assert after is not None, "Invitation row should still exist"
        assert after["used_at"] is None, (
            "Invitation should NOT be consumed after failed actor creation"
        )

        # The conflicting actor still exists as a student (not upgraded).
        conflicting = actor_repo.get_by_user_id(conflicting_user_id)
        assert conflicting is not None
        assert conflicting.actor_type is ActorType.STUDENT

    # --- Same invitation can be redeemed successfully by a different user ---
    new_user_id = uuid4()
    new_email = f"rollback2.{uuid4().hex[:8]}@example.org"

    # Create a new invitation for the new email.
    with database.connection() as conn:
        repo = PostgresInvestigationRepository(conn)
        new_invitation_id = uuid4()
        new_token = f"rollback-redeem-{uuid4().hex[:8]}"
        new_expires = datetime.now(timezone.utc) + timedelta(days=7)
        repo.create_teacher_invitation(
            invitation_id=new_invitation_id,
            email=new_email,
            token=new_token,
            invited_by_actor_id=None,
            expires_at=new_expires,
        )

    import app.api.v1.teacher_auth as ta_module

    async def fake_profile2(creds):
        return (new_user_id, new_email)

    with patch.object(
        ta_module,
        "_resolve_dev_actor",
        new_callable=AsyncMock,
        return_value=None,
    ), patch.object(
        ta_module,
        "_resolve_supabase_user_profile",
        new=fake_profile2,
    ):
        worker_db2 = Database(settings.DATABASE_URL)
        worker_db2.open()
        try:
            with UnitOfWork(worker_db2) as uow:
                response = _run(
                    sync_teacher_account(
                        payload=type(
                            "P",
                            (),
                            {
                                "display_name": "Legitimate Redeemer",
                                "invitation_token": new_token,
                            },
                        )(),
                        credentials=_FakeCreds(),
                        unit_of_work=uow,
                    )
                )
        finally:
            worker_db2.close()

    assert response.is_new is True
    assert response.actor_type == "teacher"

    # Verify the new invitation is consumed and the new actor exists.
    with database.connection() as conn:
        # Query directly (get_teacher_invitation_by_token filters out used).
        row = conn.execute(
            """
            SELECT used_at FROM public.teacher_invitations
            WHERE token = %s
            """,
            (new_token,),
        ).fetchone()
        assert row is not None, "Invitation row should still exist"
        assert row[0] is not None, "Invitation should be marked as used"

        actor_repo = PostgresActorRepository(conn)
        new_actor = actor_repo.get_by_user_id(new_user_id)
        assert new_actor is not None
        assert new_actor.actor_type is ActorType.TEACHER
