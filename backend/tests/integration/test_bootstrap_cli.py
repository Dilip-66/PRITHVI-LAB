"""Integration tests for the first-teacher bootstrap mechanism.

These tests run against the real PostgreSQL database (via DATABASE_URL).
They skip gracefully when DATABASE_URL is not configured.

Because the shared database already contains teacher actors from prior
test runs, these tests verify the "bootstrap denied when teachers exist"
safety property under concurrent access.
"""

import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from bootstrap_first_teacher import bootstrap_first_teacher  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import Database  # noqa: E402
from app.core.unit_of_work import UnitOfWork  # noqa: E402
from app.models.identity import Actor, ActorStatus, ActorType  # noqa: E402
from app.repositories.postgres import PostgresActorRepository  # noqa: E402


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


def _count_teachers(conn):
    """Return the number of teacher actors in the database."""
    cursor = conn.execute(
        "SELECT count(*) FROM public.actors WHERE actor_type = 'teacher'"
    )
    return int(cursor.fetchone()[0])


def test_bootstrap_denied_when_teachers_exist(database):
    """Bootstrap is denied when teacher actors already exist."""
    with database.connection() as conn:
        before = _count_teachers(conn)
        assert before > 0, "Database should already contain teachers."

    user_id = uuid4()
    with database.connection() as conn:
        with UnitOfWork(database) as uow:
            with pytest.raises(ValueError, match="already exist"):
                bootstrap_first_teacher(uow, user_id, "New Teacher")

    # No new teacher was created.
    with database.connection() as conn:
        after = _count_teachers(conn)
    assert after == before


def test_concurrent_bootstrap_attempts_create_at_most_one_teacher(database):
    """Concurrent bootstrap attempts cannot create multiple teachers.

    Because teachers already exist in the shared database, all
    concurrent attempts should be denied, confirming that no duplicate
    teachers are created under concurrent access.
    """
    with database.connection() as conn:
        before = _count_teachers(conn)

    results = {"success": 0, "denied": 0, "errors": []}
    barrier = threading.Barrier(4, timeout=10)

    def bootstrap(worker_id: int):
        worker_db = Database(get_settings().DATABASE_URL)
        worker_db.open()
        try:
            barrier.wait()

            user_id = uuid4()
            with UnitOfWork(worker_db) as uow:
                try:
                    bootstrap_first_teacher(uow, user_id, f"Worker {worker_id}")
                    results["success"] += 1
                except ValueError:
                    results["denied"] += 1
                except Exception as exc:  # noqa: BLE001
                    results["errors"].append(
                        f"Worker {worker_id}: {type(exc).__name__}: {exc}"
                    )
        except threading.BrokenBarrierError:
            results["errors"].append(f"Worker {worker_id}: barrier broken")
        finally:
            worker_db.close()

    threads = [threading.Thread(target=bootstrap, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)

    assert not any(t.is_alive() for t in threads), "A thread did not complete."

    # All attempts should be denied because teachers already exist.
    assert results["success"] == 0, (
        "Expected 0 successful bootstraps, got "
        f"{results['success']}; errors={results['errors']}"
    )
    assert results["denied"] == 4, (
        f"Expected 4 denied bootstraps, got {results['denied']}"
    )

    # No new teachers were created.
    with database.connection() as conn:
        after = _count_teachers(conn)
    assert after == before, (
        f"Teacher count changed from {before} to {after}."
    )


def test_bootstrap_rejects_invalid_uuid(database):
    """An invalid UUID is rejected before any database write."""
    with database.connection() as conn:
        before = _count_teachers(conn)

    with database.connection() as conn:
        with UnitOfWork(database) as uow:
            with pytest.raises(ValueError, match="must be a UUID"):
                bootstrap_first_teacher(uow, "not-a-uuid", "New Teacher")

    with database.connection() as conn:
        after = _count_teachers(conn)
    assert after == before


def test_bootstrap_rejects_when_teachers_exist(database):
    """Bootstrap is denied when any teacher actor already exists.

    Since the shared database already contains teacher actors, bootstrap
    is always denied at the first check. No new teacher is created,
    regardless of the user_id supplied.
    """
    with database.connection() as conn:
        before = _count_teachers(conn)
    assert before > 0, "Database should already contain teachers."

    user_id = uuid4()

    with database.connection() as conn:
        with UnitOfWork(database) as uow:
            with pytest.raises(ValueError, match="already exist"):
                bootstrap_first_teacher(uow, user_id, "New Teacher")

    with database.connection() as conn:
        after = _count_teachers(conn)
    assert after == before
