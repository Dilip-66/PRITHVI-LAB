"""Tests for FastAPI database dependencies."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.api.dependencies import get_unit_of_work
from app.core.database import Database
from app.core.unit_of_work import UnitOfWork


@pytest.fixture
def request_with_database():
    connection = MagicMock()

    database = Database.__new__(Database)

    context = MagicMock()
    context.__enter__.return_value = connection
    context.__exit__.return_value = False

    database.connection = MagicMock(return_value=context)

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(database=database)
        )
    )

    return request, context


def test_dependency_provides_unit_of_work(request_with_database):
    request, context = request_with_database

    dependency = get_unit_of_work(request)
    unit_of_work = next(dependency)

    assert isinstance(unit_of_work, UnitOfWork)
    assert unit_of_work.connection is context.__enter__.return_value

    with pytest.raises(StopIteration):
        next(dependency)

    context.__exit__.assert_called_once_with(None, None, None)


def test_dependency_rolls_back_when_request_fails(
    request_with_database,
):
    request, context = request_with_database

    dependency = get_unit_of_work(request)
    next(dependency)

    error = RuntimeError("request failed")

    with pytest.raises(RuntimeError, match="request failed"):
        dependency.throw(error)

    args = context.__exit__.call_args.args

    assert args[0] is RuntimeError
    assert args[1] is error


def test_dependency_rejects_missing_database():
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(database=None)
        )
    )

    with pytest.raises(HTTPException) as error:
        next(get_unit_of_work(request))

    assert error.value.status_code == 503
    assert error.value.detail == (
        "Database is not configured or available."
    )