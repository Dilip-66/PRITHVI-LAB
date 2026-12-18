
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.classroom import (
    ClassroomSession,
    SessionMembership,
    SessionMemberRole,
)
from app.repositories.postgres_session import PostgresSessionRepository


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresSessionRepository(connection)


@pytest.fixture
def session():
    now = datetime.now(timezone.utc)

    return ClassroomSession(
        session_id=uuid4(),
        owner_actor_id=uuid4(),
        join_code_hash="hashed-join-code",
        created_at=now,
        expires_at=now + timedelta(hours=2),
    )


@pytest.fixture
def membership(session):
    return SessionMembership(
        membership_id=uuid4(),
        session_id=session.session_id,
        actor_id=session.owner_actor_id,
        joined_at=session.created_at,
        role=SessionMemberRole.OWNER,
        is_active=True,
    )


def test_get_by_id_returns_session(repository, connection, session):
    connection.execute.return_value.fetchone.return_value = (
        session.session_id,
        session.owner_actor_id,
        session.join_code_hash,
        session.created_at,
        session.expires_at,
        "active",
        None,
    )

    result = repository.get_by_id(session.session_id)

    assert result == session
    connection.execute.assert_called_once()

    sql = connection.execute.call_args.args[0]
    assert "FROM public.classroom_sessions" in sql
    assert "WHERE session_id = %s" in sql


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="session_id must be a UUID"):
        repository.get_by_id("invalid")


def test_get_by_join_code_digest_returns_session(
    repository,
    connection,
    session,
):
    connection.execute.return_value.fetchone.return_value = (
        session.session_id,
        session.owner_actor_id,
        session.join_code_hash,
        session.created_at,
        session.expires_at,
        "active",
        None,
    )

    result = repository.get_by_join_code_digest(
        session.join_code_hash
    )

    assert result == session

    sql, parameters = connection.execute.call_args.args
    assert "WHERE join_code_hash = %s" in sql
    assert parameters == (session.join_code_hash,)


def test_get_by_join_code_digest_returns_none(
    repository,
    connection,
):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.get_by_join_code_digest("unknown-digest")

    assert result is None


@pytest.mark.parametrize("digest", ["", "   ", None, 123])
def test_get_by_join_code_digest_rejects_invalid_digest(
    repository,
    digest,
):
    with pytest.raises(ValueError, match="join_code_digest"):
        repository.get_by_join_code_digest(digest)


def test_save_inserts_session(repository, connection, session):
    repository.save(session)

    connection.execute.assert_called_once()

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.classroom_sessions" in sql
    assert "ON CONFLICT (session_id)" in sql
    assert parameters == (
        session.session_id,
        session.owner_actor_id,
        session.join_code_hash,
        session.created_at,
        session.expires_at,
        "active",
        None,
    )


def test_save_rejects_invalid_session(repository):
    with pytest.raises(ValueError, match="ClassroomSession instance"):
        repository.save("invalid")


def test_add_membership_inserts_membership(
    repository,
    connection,
    membership,
):
    repository.add_membership(membership)

    connection.execute.assert_called_once()

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.session_memberships" in sql
    assert "ON CONFLICT (session_id, actor_id)" in sql
    assert "DO NOTHING" in sql
    assert parameters == (
        membership.membership_id,
        membership.session_id,
        membership.actor_id,
        membership.joined_at,
        "owner",
        True,
    )


def test_add_membership_rejects_invalid_membership(repository):
    with pytest.raises(ValueError, match="SessionMembership instance"):
        repository.add_membership("invalid")


def test_list_memberships_returns_memberships(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchall.return_value = [
        (
            membership.membership_id,
            membership.session_id,
            membership.actor_id,
            membership.joined_at,
            "owner",
            True,
        )
    ]

    result = repository.list_memberships(membership.session_id)

    assert result == (membership,)
    assert isinstance(result, tuple)

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.session_memberships" in sql
    assert "WHERE session_id = %s" in sql
    assert "ORDER BY joined_at ASC" in sql
    assert parameters == (membership.session_id,)


def test_list_memberships_returns_empty_tuple(
    repository,
    connection,
):
    connection.execute.return_value.fetchall.return_value = []

    result = repository.list_memberships(uuid4())

    assert result == ()


def test_list_memberships_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="session_id must be a UUID"):
        repository.list_memberships("invalid")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    session,
    membership,
):
    connection.execute.return_value.fetchone.return_value = None
    connection.execute.return_value.fetchall.return_value = []

    repository.get_by_id(session.session_id)
    repository.get_by_join_code_digest(session.join_code_hash)
    repository.save(session)
    repository.add_membership(membership)
    repository.list_memberships(session.session_id)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()
