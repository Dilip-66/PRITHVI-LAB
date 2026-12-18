from dataclasses import FrozenInstanceError
from uuid import UUID, uuid4

import pytest

from app.core.domain_errors import IdempotencyConflictError
from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    resolve_idempotent_request,
)


FINGERPRINT = "sha256:abc123"


def make_key(**overrides):
    values = {
        "actor_id": uuid4(),
        "operation": "submit_experiment",
        "key": "retry-key-1",
    }
    values.update(overrides)
    return IdempotencyKey(**values)


def make_record(key=None, **overrides):
    values = {
        "idempotency_key": key or make_key(),
        "request_fingerprint": FINGERPRINT,
        "result_reference": "experiment:123",
    }
    values.update(overrides)
    return IdempotencyRecord(**values)


def test_valid_idempotency_key_is_normalized():
    actor_id = uuid4()
    key = IdempotencyKey(
        actor_id=actor_id,
        operation="  submit_experiment  ",
        key="  retry-key-1  ",
    )

    assert isinstance(key.actor_id, UUID)
    assert key.operation == "submit_experiment"
    assert key.key == "retry-key-1"


@pytest.mark.parametrize("value", [None, "not-a-uuid", 123, True])
def test_invalid_actor_id_is_rejected(value):
    with pytest.raises(ValueError, match="actor_id"):
        make_key(actor_id=value)


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_empty_or_invalid_operation_is_rejected(value):
    with pytest.raises(ValueError, match="operation"):
        make_key(operation=value)


def test_overlong_operation_is_rejected():
    with pytest.raises(ValueError, match="operation"):
        make_key(operation="x" * 101)


@pytest.mark.parametrize("value", ["", "   ", None, 123])
def test_empty_or_invalid_key_is_rejected(value):
    with pytest.raises(ValueError, match="key"):
        make_key(key=value)


def test_overlong_key_is_rejected():
    with pytest.raises(ValueError, match="key"):
        make_key(key="x" * 201)


def test_valid_record():
    record = make_record()

    assert record.request_fingerprint == FINGERPRINT
    assert record.result_reference == "experiment:123"


@pytest.mark.parametrize(
    "value", ["", "   ", None, 123, "x" * 513]
)
def test_invalid_fingerprint_is_rejected(value):
    with pytest.raises(ValueError, match="request_fingerprint"):
        make_record(request_fingerprint=value)


@pytest.mark.parametrize(
    "value", ["", "   ", None, 123, "x" * 513]
)
def test_invalid_result_reference_is_rejected(value):
    with pytest.raises(ValueError, match="result_reference"):
        make_record(result_reference=value)


def test_invalid_record_key_type_is_rejected():
    with pytest.raises(ValueError, match="IdempotencyKey"):
        IdempotencyRecord(
            idempotency_key="key",
            request_fingerprint=FINGERPRINT,
            result_reference="result",
        )


def test_same_key_and_fingerprint_reuses_result():
    key = make_key()
    record = make_record(key)

    result = resolve_idempotent_request(
        record, key, FINGERPRINT
    )

    assert result == "experiment:123"


def test_equivalent_normalized_key_reuses_result():
    key = make_key()
    record = make_record(key)
    equivalent_key = IdempotencyKey(
        actor_id=key.actor_id,
        operation=" submit_experiment ",
        key=" retry-key-1 ",
    )

    result = resolve_idempotent_request(
        record, equivalent_key, FINGERPRINT
    )

    assert result == record.result_reference


def test_same_key_with_different_fingerprint_conflicts():
    key = make_key()
    record = make_record(key)

    with pytest.raises(IdempotencyConflictError):
        resolve_idempotent_request(
            record, key, "sha256:different"
        )


@pytest.mark.parametrize(
    "changed_key",
    [
        {"operation": "different_operation"},
        {"key": "different-key"},
        {"actor_id": uuid4()},
    ],
)
def test_different_key_conflicts(changed_key):
    key = make_key()
    record = make_record(key)
    values = {
        "actor_id": key.actor_id,
        "operation": key.operation,
        "key": key.key,
    }
    values.update(changed_key)
    other_key = make_key(**values)

    with pytest.raises(IdempotencyConflictError):
        resolve_idempotent_request(
            record, other_key, FINGERPRINT
        )


def test_invalid_retry_fingerprint_is_rejected():
    key = make_key()
    record = make_record(key)

    with pytest.raises(ValueError, match="request_fingerprint"):
        resolve_idempotent_request(record, key, "")


def test_invalid_existing_record_type_is_rejected():
    with pytest.raises(ValueError, match="IdempotencyRecord"):
        resolve_idempotent_request(
            "record", make_key(), FINGERPRINT
        )


def test_invalid_retry_key_type_is_rejected():
    with pytest.raises(ValueError, match="IdempotencyKey"):
        resolve_idempotent_request(
            make_record(), "key", FINGERPRINT
        )


def test_idempotency_models_are_immutable():
    key = make_key()
    record = make_record(key)

    with pytest.raises(FrozenInstanceError):
        key.key = "changed"

    with pytest.raises(FrozenInstanceError):
        record.result_reference = "changed"


def test_incomplete_pending_record_cannot_be_replayed():
    key = make_key()
    record = make_record(key, result_reference="pending")

    with pytest.raises(IdempotencyConflictError):
        resolve_idempotent_request(
            record, key, FINGERPRINT
        )
