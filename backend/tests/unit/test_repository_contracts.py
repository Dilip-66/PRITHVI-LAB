import inspect
from collections.abc import Sequence
from typing import get_args, get_origin, get_type_hints

import pytest

from app.repositories.contracts import (
    ActorRepository,
    ExperimentRepository,
    ExperimentRevisionRepository,
    GroupRepository,
    SessionRepository,
    TeacherReviewGrantRepository,
    TeacherReviewRepository,
)


CONTRACTS = {
    ActorRepository: {
        "get_by_id": ["self", "actor_id"],
        "save": ["self", "actor"],
    },
    SessionRepository: {
        "get_by_id": ["self", "session_id"],
        "get_by_join_code_digest": [
            "self",
            "join_code_digest",
        ],
        "save": ["self", "session"],
        "add_membership": ["self", "membership"],
        "list_memberships": ["self", "session_id"],
    },
    GroupRepository: {
        "get_by_id": ["self", "group_id"],
        "list_by_session": ["self", "session_id"],
        "save": ["self", "group"],
        "add_membership": ["self", "membership"],
        "list_memberships": ["self", "group_id"],
    },
    TeacherReviewGrantRepository: {
        "get_by_id": ["self", "grant_id"],
        "add_review_grant": ["self", "grant"],
        "list_by_session": ["self", "session_id"],
    },
    ExperimentRepository: {
        "get_by_id": ["self", "experiment_id"],
        "save": ["self", "experiment"],
    },
    ExperimentRevisionRepository: {
        "get_by_id": ["self", "revision_id"],
        "save_revision": ["self", "revision"],
        "list_revisions": ["self", "experiment_id"],
    },
    TeacherReviewRepository: {
        "get_by_id": ["self", "review_id"],
        "save": ["self", "review"],
        "list_by_experiment": ["self", "experiment_id"],
    },
}


@pytest.mark.parametrize(
    ("contract", "expected_methods"),
    CONTRACTS.items(),
)
def test_contract_is_an_importable_protocol(
    contract, expected_methods
):
    assert isinstance(contract, type)
    assert getattr(contract, "_is_protocol", False) is True

    for method_name, expected_parameters in expected_methods.items():
        method = getattr(contract, method_name)
        assert callable(method)

        parameters = list(
            inspect.signature(method).parameters
        )
        assert parameters == expected_parameters


@pytest.mark.parametrize("contract", CONTRACTS)
def test_get_by_id_returns_optional_entity(contract):
    hints = get_type_hints(contract.get_by_id)

    assert "return" in hints
    assert type(None) in get_args(hints["return"])


@pytest.mark.parametrize(
    ("contract", "method_name"),
    [
        (ActorRepository, "save"),
        (SessionRepository, "save"),
        (SessionRepository, "add_membership"),
        (GroupRepository, "save"),
        (GroupRepository, "add_membership"),
        (TeacherReviewGrantRepository, "add_review_grant"),
        (ExperimentRepository, "save"),
        (ExperimentRevisionRepository, "save_revision"),
        (TeacherReviewRepository, "save"),
    ],
)
def test_write_methods_return_none(contract, method_name):
    hints = get_type_hints(getattr(contract, method_name))

    assert hints["return"] is type(None)


@pytest.mark.parametrize(
    ("contract", "method_name"),
    [
        (SessionRepository, "list_memberships"),
        (GroupRepository, "list_by_session"),
        (GroupRepository, "list_memberships"),
        (TeacherReviewGrantRepository, "list_by_session"),
        (ExperimentRevisionRepository, "list_revisions"),
        (TeacherReviewRepository, "list_by_experiment"),
    ],
)
def test_list_methods_return_sequences(contract, method_name):
    hints = get_type_hints(getattr(contract, method_name))

    assert get_origin(hints["return"]) is Sequence
