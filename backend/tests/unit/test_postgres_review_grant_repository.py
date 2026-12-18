
from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.classroom import TeacherReviewGrant
from app.repositories.postgres_review_grant import (
    PostgresTeacherReviewGrantRepository,
)


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresTeacherReviewGrantRepository(connection)


@pytest.fixture
def grant():
    return TeacherReviewGrant(
        grant_id=uuid4(),
        teacher_actor_id=uuid4(),
        session_id=uuid4(),
        granted_at=datetime.now(timezone.utc),
    )


def test_get_by_id_returns_grant(repository, connection, grant):
    connection.execute.return_value.fetchone.return_value = (
        grant.grant_id,
        grant.teacher_actor_id,
        grant.session_id,
        grant.granted_at,
        grant.experiment_id,
        grant.revoked_at,
    )

    result = repository.get_by_id(grant.grant_id)

    assert result == grant

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.teacher_review_grants" in sql
    assert "WHERE grant_id = %s" in sql
    assert parameters == (grant.grant_id,)


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_by_id(uuid4()) is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="grant_id must be a UUID"):
        repository.get_by_id("invalid")


def test_add_review_grant_inserts_grant(repository, connection, grant):
    repository.add_review_grant(grant)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.teacher_review_grants" in sql
    assert "grant_id" in sql
    assert "teacher_actor_id" in sql
    assert "session_id" in sql
    assert "granted_at" in sql
    assert "experiment_id" in sql
    assert "revoked_at" in sql

    assert parameters == (
        grant.grant_id,
        grant.teacher_actor_id,
        grant.session_id,
        grant.granted_at,
        grant.experiment_id,
        grant.revoked_at,
    )


def test_add_review_grant_rejects_invalid_grant(repository):
    with pytest.raises(ValueError, match="TeacherReviewGrant instance"):
        repository.add_review_grant("invalid")


def test_list_by_session_returns_grants(repository, connection, grant):
    connection.execute.return_value.fetchall.return_value = [
        (
            grant.grant_id,
            grant.teacher_actor_id,
            grant.session_id,
            grant.granted_at,
            grant.experiment_id,
            grant.revoked_at,
        )
    ]

    result = repository.list_by_session(grant.session_id)

    assert result == (grant,)
    assert isinstance(result, tuple)

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.teacher_review_grants" in sql
    assert "WHERE session_id = %s" in sql
    assert "ORDER BY granted_at ASC" in sql
    assert parameters == (grant.session_id,)


def test_list_by_session_returns_empty_tuple(repository, connection):
    connection.execute.return_value.fetchall.return_value = []

    assert repository.list_by_session(uuid4()) == ()


def test_list_by_session_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="session_id must be a UUID"):
        repository.list_by_session("invalid")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    grant,
):
    connection.execute.side_effect = [
        MagicMock(
            fetchone=MagicMock(
                return_value=(
                    grant.grant_id,
                    grant.teacher_actor_id,
                    grant.session_id,
                    grant.granted_at,
                    grant.experiment_id,
                    grant.revoked_at,
                )
            )
        ),
        MagicMock(),
        MagicMock(
            fetchall=MagicMock(
                return_value=[
                    (
                        grant.grant_id,
                        grant.teacher_actor_id,
                        grant.session_id,
                        grant.granted_at,
                        grant.experiment_id,
                        grant.revoked_at,
                    )
                ]
            )
        ),
    ]

    repository.get_by_id(grant.grant_id)
    repository.add_review_grant(grant)
    repository.list_by_session(grant.session_id)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()
