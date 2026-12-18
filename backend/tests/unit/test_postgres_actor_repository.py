from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.identity import Actor, ActorStatus, ActorType
from app.repositories.postgres import PostgresActorRepository


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresActorRepository(connection)


@pytest.fixture
def actor():
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Test Student",
        status=ActorStatus.ACTIVE,
    )


def test_get_by_id_returns_actor(repository, connection, actor):
    connection.execute.return_value.fetchone.return_value = (
        actor.actor_id,
        "student",
        "Test Student",
        "active",
        None,
    )

    result = repository.get_by_id(actor.actor_id)

    assert result == actor

    connection.execute.assert_called_once()

    sql = connection.execute.call_args.args[0]
    assert "FROM public.actors" in sql
    assert "WHERE actor_id = %s" in sql


def test_get_by_id_returns_none_when_missing(
    repository,
    connection,
):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="actor_id must be a UUID"):
        repository.get_by_id("not-a-uuid")


def test_save_inserts_actor(repository, connection, actor):
    repository.save(actor)

    connection.execute.assert_called_once()

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.actors" in sql
    assert "ON CONFLICT (actor_id)" in sql

    assert parameters == (
        actor.actor_id,
        "student",
        "Test Student",
        "active",
        None,
    )


def test_save_rejects_invalid_actor(repository):
    with pytest.raises(ValueError, match="Actor instance"):
        repository.save("not-an-actor")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    actor,
):
    connection.execute.return_value.fetchone.return_value = None

    repository.get_by_id(actor.actor_id)
    repository.save(actor)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()