
"""Tests for PostgreSQL idempotency persistence."""

from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import IdempotencyConflictError
from app.repositories.postgres_idempotency import (
    PostgresIdempotencyRepository,
)
from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    resolve_idempotent_request,
)


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresIdempotencyRepository(connection)


@pytest.fixture
def idempotency_key():
    return IdempotencyKey(
        actor_id=uuid4(),
        operation="create_experiment",
        key="request-123",
    )


@pytest.fixture
def record(idempotency_key):
    return IdempotencyRecord(
        idempotency_key=idempotency_key,
        request_fingerprint="fingerprint-abc",
        result_reference="experiment-456",
    )


def test_get_by_key_returns_existing_record(
    repository,
    connection,
    record,
):
    key = record.idempotency_key

    connection.execute.return_value.fetchone.return_value = (
        key.actor_id,
        key.operation,
        key.key,
        record.request_fingerprint,
        record.result_reference,
    )

    result = repository.get_by_key(key)

    assert result == record

    sql, params = connection.execute.call_args.args

    assert "FROM public.idempotency_records" in sql
    assert "WHERE actor_id = %s" in sql
    assert "AND operation = %s" in sql
    assert "AND idempotency_key = %s" in sql

    assert params == (
        key.actor_id,
        key.operation,
        key.key,
    )


def test_get_by_key_returns_none_when_missing(
    repository,
    connection,
    idempotency_key,
):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.get_by_key(idempotency_key)

    assert result is None


def test_get_by_key_rejects_invalid_key(repository):
    with pytest.raises(
        ValueError,
        match="idempotency_key must be an IdempotencyKey",
    ):
        repository.get_by_key("invalid")


def test_add_if_absent_inserts_new_record(
    repository,
    connection,
    record,
):
    connection.execute.return_value.fetchone.return_value = (
        record.idempotency_key.actor_id,
    )

    result = repository.add_if_absent(record)

    assert result is True

    sql, params = connection.execute.call_args.args

    assert "INSERT INTO public.idempotency_records" in sql
    assert "ON CONFLICT" in sql
    assert "DO NOTHING" in sql
    assert "RETURNING actor_id" in sql

    assert params == (
        record.idempotency_key.actor_id,
        record.idempotency_key.operation,
        record.idempotency_key.key,
        record.request_fingerprint,
        record.result_reference,
    )


def test_add_if_absent_returns_false_for_duplicate_key(
    repository,
    connection,
    record,
):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.add_if_absent(record)

    assert result is False

    sql, _ = connection.execute.call_args.args

    assert "ON CONFLICT" in sql
    assert "DO NOTHING" in sql


def test_add_if_absent_rejects_invalid_record(repository):
    with pytest.raises(
        ValueError,
        match="record must be an IdempotencyRecord",
    ):
        repository.add_if_absent("invalid")


def test_same_key_and_fingerprint_resolve_to_previous_result(record):
    result = resolve_idempotent_request(
        existing_record=record,
        idempotency_key=record.idempotency_key,
        request_fingerprint=record.request_fingerprint,
    )

    assert result == record.result_reference


def test_same_key_with_different_fingerprint_raises_conflict(record):
    with pytest.raises(IdempotencyConflictError):
        resolve_idempotent_request(
            existing_record=record,
            idempotency_key=record.idempotency_key,
            request_fingerprint="different-fingerprint",
        )


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    record,
):
    connection.execute.side_effect = [
        MagicMock(
            fetchone=MagicMock(return_value=(
                record.idempotency_key.actor_id,
                record.idempotency_key.operation,
                record.idempotency_key.key,
                record.request_fingerprint,
                record.result_reference,
            ))
        ),
        MagicMock(
            fetchone=MagicMock(return_value=(
                record.idempotency_key.actor_id,
            ))
        ),
    ]

    repository.get_by_key(record.idempotency_key)
    repository.add_if_absent(record)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()


def test_set_result_reference_finalizes_pending_record(
    repository,
    connection,
    idempotency_key,
):
    update_cursor = MagicMock(rowcount=1)
    connection.execute.return_value = update_cursor

    repository.set_result_reference(idempotency_key, "experiment-456")

    sql, params = connection.execute.call_args.args

    assert "UPDATE public.idempotency_records" in sql
    assert "(result_reference = %s OR result_reference = %s)" in sql

    assert params == (
        "experiment-456",
        idempotency_key.actor_id,
        idempotency_key.operation,
        idempotency_key.key,
        "pending",
        "experiment-456",
    )


def test_set_result_reference_rejects_overwriting_finalized_result(
    repository,
    connection,
    idempotency_key,
):
    from app.core.domain_errors import ConflictError

    update_cursor = MagicMock(rowcount=0)
    select_cursor = MagicMock(
        fetchone=MagicMock(return_value=(
            idempotency_key.actor_id,
            idempotency_key.operation,
            idempotency_key.key,
            "fingerprint-abc",
            "experiment-original",
        ))
    )
    connection.execute.side_effect = [update_cursor, select_cursor]

    with pytest.raises(ConflictError):
        repository.set_result_reference(
            idempotency_key,
            "experiment-different",
        )


def test_set_result_reference_allows_resetting_same_value(
    repository,
    connection,
    idempotency_key,
):
    update_cursor = MagicMock(rowcount=0)
    select_cursor = MagicMock(
        fetchone=MagicMock(return_value=(
            idempotency_key.actor_id,
            idempotency_key.operation,
            idempotency_key.key,
            "fingerprint-abc",
            "experiment-456",
        ))
    )
    connection.execute.side_effect = [update_cursor, select_cursor]

    repository.set_result_reference(idempotency_key, "experiment-456")


def test_set_result_reference_missing_record_raises(
    repository,
    connection,
    idempotency_key,
):
    update_cursor = MagicMock(rowcount=0)
    select_cursor = MagicMock(fetchone=MagicMock(return_value=None))
    connection.execute.side_effect = [update_cursor, select_cursor]

    with pytest.raises(RuntimeError):
        repository.set_result_reference(idempotency_key, "experiment-456")


def test_set_result_reference_rejects_pending_record_conflict(
    repository,
    connection,
    idempotency_key,
):
    update_cursor = MagicMock(rowcount=0)
    select_cursor = MagicMock(
        fetchone=MagicMock(return_value=(
            idempotency_key.actor_id,
            idempotency_key.operation,
            idempotency_key.key,
            "fingerprint-abc",
            "pending",
        ))
    )
    connection.execute.side_effect = [update_cursor, select_cursor]

    with pytest.raises(RuntimeError):
        repository.set_result_reference(idempotency_key, "experiment-456")
