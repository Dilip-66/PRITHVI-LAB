
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.classroom import (
    ClassroomGroup,
    GroupMembership,
    GroupMemberRole,
)
from app.repositories.postgres_group import PostgresGroupRepository


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresGroupRepository(connection)


@pytest.fixture
def group():
    now = datetime.now(timezone.utc)

    return ClassroomGroup(
        group_id=uuid4(),
        session_id=uuid4(),
        name="Group Alpha",
        created_at=now,
    )


@pytest.fixture
def membership(group):
    return GroupMembership(
        membership_id=uuid4(),
        group_id=group.group_id,
        session_id=group.session_id,
        actor_id=uuid4(),
        joined_at=group.created_at,
        role=GroupMemberRole.LEADER,
        is_active=True,
    )


def test_get_by_id_returns_group(repository, connection, group):
    connection.execute.return_value.fetchone.return_value = (
        group.group_id,
        group.session_id,
        group.name,
        group.created_at,
        "active",
        None,
    )

    result = repository.get_by_id(group.group_id)

    assert result == group

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.classroom_groups" in sql
    assert "WHERE group_id = %s" in sql
    assert parameters == (group.group_id,)


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_by_id(uuid4()) is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="group_id must be a UUID"):
        repository.get_by_id("invalid")


def test_list_by_session_returns_groups(
    repository,
    connection,
    group,
):
    connection.execute.return_value.fetchall.return_value = [
        (
            group.group_id,
            group.session_id,
            group.name,
            group.created_at,
            "active",
            None,
        )
    ]

    result = repository.list_by_session(group.session_id)

    assert result == (group,)
    assert isinstance(result, tuple)

    sql, parameters = connection.execute.call_args.args
    assert "WHERE session_id = %s" in sql
    assert "ORDER BY created_at ASC" in sql
    assert parameters == (group.session_id,)


def test_list_by_session_returns_empty_tuple(repository, connection):
    connection.execute.return_value.fetchall.return_value = []

    assert repository.list_by_session(uuid4()) == ()


def test_list_by_session_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="session_id must be a UUID"):
        repository.list_by_session("invalid")


def test_save_inserts_group(repository, connection, group):
    repository.save(group)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.classroom_groups" in sql
    assert "ON CONFLICT (group_id)" in sql
    assert "session_id = EXCLUDED.session_id" not in sql

    assert parameters == (
        group.group_id,
        group.session_id,
        group.name,
        group.created_at,
        "active",
        None,
    )


def test_save_rejects_invalid_group(repository):
    with pytest.raises(ValueError, match="ClassroomGroup instance"):
        repository.save("invalid")


def test_add_membership_inserts_only_for_active_session_member(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = (
        membership.membership_id,
    )

    repository.add_membership(membership)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.group_memberships" in sql
    assert "FROM public.classroom_groups AS cg" in sql
    assert "INNER JOIN public.session_memberships AS sm" in sql
    assert "sm.is_active = TRUE" in sql
    assert "cg.session_id" in sql
    assert "RETURNING membership_id" in sql

    assert parameters == (
        membership.membership_id,
        membership.actor_id,
        membership.joined_at,
        "leader",
        True,
        membership.actor_id,
        membership.group_id,
    )


def test_lock_session_returns_true(repository, connection, group):
    connection.execute.return_value.fetchone.return_value = (
        group.session_id,
    )

    result = repository.lock_session(group.session_id)

    assert result is True
    sql, parameters = connection.execute.call_args.args
    assert "FOR UPDATE" in sql
    assert "FROM public.classroom_sessions" in sql
    assert parameters == (group.session_id,)


def test_lock_session_returns_false(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.lock_session(uuid4()) is False


def test_get_by_id_for_update_returns_group(repository, connection, group):
    connection.execute.return_value.fetchone.return_value = (
        group.group_id,
        group.session_id,
        group.name,
        group.created_at,
        "active",
        None,
    )

    result = repository.get_by_id_for_update(group.group_id)

    assert result == group
    sql, parameters = connection.execute.call_args.args
    assert "FOR UPDATE" in sql
    assert parameters == (group.group_id,)


def test_get_by_id_for_update_returns_none(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_by_id_for_update(uuid4()) is None


def test_get_membership_returns_membership(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = (
        membership.membership_id,
        membership.group_id,
        membership.session_id,
        membership.actor_id,
        membership.joined_at,
        "leader",
        True,
    )

    result = repository.get_membership(
        membership.group_id, membership.actor_id
    )

    assert result == membership
    sql, parameters = connection.execute.call_args.args
    assert "WHERE group_id = %s" in sql
    assert "AND actor_id = %s" in sql
    assert parameters == (membership.group_id, membership.actor_id)


def test_get_membership_returns_none(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_membership(uuid4(), uuid4()) is None


def test_get_active_membership_for_session_returns_membership(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = (
        membership.membership_id,
        membership.group_id,
        membership.session_id,
        membership.actor_id,
        membership.joined_at,
        "leader",
        True,
    )

    result = repository.get_active_membership_for_session(
        uuid4(), membership.actor_id
    )

    assert result == membership
    sql, parameters = connection.execute.call_args.args
    assert "gm.is_active = TRUE" in sql
    assert "cg.status = 'active'" in sql
    assert "INNER JOIN public.classroom_groups AS cg" in sql


def test_get_active_membership_for_session_returns_none(
    repository,
    connection,
):
    connection.execute.return_value.fetchone.return_value = None

    assert (
        repository.get_active_membership_for_session(uuid4(), uuid4())
        is None
    )


def test_save_membership_inserts_new(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = (
        membership.membership_id,
    )

    repository.save_membership(membership)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.group_memberships" in sql
    assert "ON CONFLICT (group_id, actor_id)" in sql
    assert "DO UPDATE SET" in sql
    assert "session_id = EXCLUDED.session_id" in sql
    assert "RETURNING membership_id" in sql

    assert parameters == (
        membership.membership_id,
        membership.group_id,
        membership.session_id,
        membership.actor_id,
        membership.joined_at,
        "leader",
        True,
    )


def test_save_membership_updates_existing(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = (
        membership.membership_id,
    )

    repository.save_membership(membership)

    sql, parameters = connection.execute.call_args.args
    assert "ON CONFLICT (group_id, actor_id)" in sql
    assert "DO UPDATE SET" in sql


def test_save_membership_rejects_invalid(repository):
    with pytest.raises(ValueError, match="GroupMembership instance"):
        repository.save_membership("invalid")


def test_add_membership_rejects_actor_without_active_session_membership(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchone.return_value = None

    with pytest.raises(ValueError, match="active session membership"):
        repository.add_membership(membership)


def test_add_membership_rejects_invalid_membership(repository):
    with pytest.raises(ValueError, match="GroupMembership instance"):
        repository.add_membership("invalid")


def test_list_memberships_returns_memberships(
    repository,
    connection,
    membership,
):
    connection.execute.return_value.fetchall.return_value = [
        (
            membership.membership_id,
            membership.group_id,
            membership.session_id,
            membership.actor_id,
            membership.joined_at,
            "leader",
            True,
        )
    ]

    result = repository.list_memberships(membership.group_id)

    assert result == (membership,)
    assert isinstance(result, tuple)

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.group_memberships" in sql
    assert "WHERE group_id = %s" in sql
    assert "ORDER BY joined_at ASC" in sql
    assert parameters == (membership.group_id,)


def test_list_memberships_returns_empty_tuple(repository, connection):
    connection.execute.return_value.fetchall.return_value = []

    assert repository.list_memberships(uuid4()) == ()


def test_list_memberships_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="group_id must be a UUID"):
        repository.list_memberships("invalid")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    group,
    membership,
):
    connection.execute.side_effect = [
        # get_by_id
        MagicMock(
            fetchone=MagicMock(
                return_value=(
                    group.group_id,
                    group.session_id,
                    group.name,
                    group.created_at,
                    "active",
                    None,
                )
            )
        ),
        # list_by_session
        MagicMock(fetchall=MagicMock(return_value=[])),
        # save
        MagicMock(),
        # add_membership
        MagicMock(
            fetchone=MagicMock(
                return_value=(membership.membership_id,)
            )
        ),
        # list_memberships
        MagicMock(fetchall=MagicMock(return_value=[])),
    ]

    repository.get_by_id(group.group_id)
    repository.list_by_session(group.session_id)
    repository.save(group)
    repository.add_membership(membership)
    repository.list_memberships(group.group_id)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()
