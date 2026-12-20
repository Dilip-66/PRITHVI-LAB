"""Integration tests for the actor repository against real PostgreSQL.

These tests exercise ``PostgresActorRepository`` (get_by_user_id / save)
against the actual database, verifying the Supabase identity mapping used
by ``POST /api/v1/student/auth/sync``.

They insert rows but never delete or reset existing data, and use unique,
randomly-named external identities so they never collide with real accounts.
"""

from uuid import uuid4

import pytest

from app.core.config import get_settings
from app.core.database import Database
from app.models.identity import Actor, ActorStatus, ActorType
from app.persistence.serializers import actor_from_record, actor_to_record
from app.repositories.postgres import PostgresActorRepository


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


@pytest.fixture()
def connection(database):
    with database.connection() as connection:
        yield connection


@pytest.fixture()
def repository(connection):
    return PostgresActorRepository(connection)


def _unique_user_id():
    return uuid4()


def test_repository_save_then_get_by_user_id(repository):
    user_id = _unique_user_id()
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Integration Test Student",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    repository.save(actor)

    found = repository.get_by_user_id(user_id)
    assert found is not None
    assert found.actor_id == actor.actor_id
    assert found.actor_type == ActorType.STUDENT
    assert found.display_name == "Integration Test Student"
    assert found.status == ActorStatus.ACTIVE
    assert found.user_id == user_id


def test_repository_get_by_user_id_returns_none_when_missing(repository):
    assert repository.get_by_user_id(_unique_user_id()) is None


def test_repository_save_round_trip_serializer(repository):
    user_id = _unique_user_id()
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.GUEST,
        display_name="Guest",
        status=ActorStatus.ACTIVE,
        user_id=None,
    )
    repository.save(actor)

    found = repository.get_by_id(actor.actor_id)
    assert found is not None
    assert found.user_id is None
    assert found.actor_type == ActorType.GUEST

    # Serializer round trip preserves user_id.
    record = actor_to_record(actor)
    assert record["user_id"] is None
    restored = actor_from_record(record)
    assert restored.user_id is None


def test_repository_user_id_uniqueness(repository):
    user_id = _unique_user_id()
    actor_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student A",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    actor_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student B",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    repository.save(actor_a)
    with pytest.raises(Exception):
        # The partial unique index on user_id prevents a second actor
        # claiming the same Supabase identity.
        repository.save(actor_b)
