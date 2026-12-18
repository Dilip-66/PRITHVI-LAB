
"""Tests for the PostgreSQL Unit of Work."""

from unittest.mock import MagicMock, patch

import pytest

from app.core.database import Database
from app.core.unit_of_work import UnitOfWork


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def database(connection):
    instance = Database.__new__(Database)

    context = MagicMock()
    context.__enter__.return_value = connection
    context.__exit__.return_value = False

    instance.connection = MagicMock(return_value=context)

    return instance, context


def test_uow_borrows_one_connection(database, connection):
    db, context = database

    with UnitOfWork(db) as uow:
        assert uow.connection is connection

    db.connection.assert_called_once_with()
    context.__enter__.assert_called_once()


def test_all_repositories_share_same_connection(database, connection):
    db, _ = database

    with UnitOfWork(db) as uow:
        repositories = (
            uow.actors,
            uow.sessions,
            uow.groups,
            uow.review_grants,
            uow.experiments,
            uow.experiment_revisions,
            uow.teacher_reviews,
            uow.idempotency,
        )

        for repository in repositories:
            assert repository._connection is connection


def test_successful_exit_delegates_transaction_commit(database):
    db, context = database

    with UnitOfWork(db):
        pass

    context.__exit__.assert_called_once_with(None, None, None)


def test_exception_exit_delegates_transaction_rollback(database):
    db, context = database

    error = RuntimeError("operation failed")

    with pytest.raises(RuntimeError, match="operation failed"):
        with UnitOfWork(db):
            raise error

    args = context.__exit__.call_args.args

    assert args[0] is RuntimeError
    assert args[1] is error
    assert args[2] is not None


def test_repository_access_before_entering_is_rejected(database):
    db, _ = database
    uow = UnitOfWork(db)

    with pytest.raises(RuntimeError, match="active UnitOfWork"):
        _ = uow.actors


def test_repository_access_after_exiting_is_rejected(database):
    db, _ = database
    uow = UnitOfWork(db)

    with uow:
        pass

    with pytest.raises(RuntimeError, match="active UnitOfWork"):
        _ = uow.actors


def test_uow_cannot_be_entered_twice(database):
    db, _ = database
    uow = UnitOfWork(db)

    with uow:
        with pytest.raises(RuntimeError, match="more than once"):
            uow.__enter__()


def test_uow_rejects_invalid_database():
    with pytest.raises(
        ValueError,
        match="database must be a Database instance",
    ):
        UnitOfWork(None)


def test_uow_does_not_suppress_transaction_exception(database):
    db, context = database
    context.__exit__.return_value = False

    with pytest.raises(ValueError, match="failure"):
        with UnitOfWork(db):
            raise ValueError("failure")
