from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.models.review import ReviewDecision, TeacherReview


NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def make_review(**overrides):
    values = {
        "review_id": uuid4(),
        "experiment_id": uuid4(),
        "reviewer_actor_id": uuid4(),
        "decision": ReviewDecision.APPROVED,
        "feedback": "Clear and complete investigation.",
        "created_at": NOW,
    }
    values.update(overrides)
    return TeacherReview(**values)


@pytest.mark.parametrize("decision", list(ReviewDecision))
def test_all_review_decisions_are_supported(decision):
    review = make_review(decision=decision, feedback="  Feedback  ")

    assert review.decision is decision
    assert review.feedback == "Feedback"


def test_valid_review_identifiers_and_timestamp():
    review = make_review()

    assert isinstance(review.review_id, UUID)
    assert isinstance(review.experiment_id, UUID)
    assert isinstance(review.reviewer_actor_id, UUID)
    assert review.created_at == NOW


@pytest.mark.parametrize("value", ["", "   ", "\t\n", None, 123])
def test_empty_or_invalid_feedback_is_rejected(value):
    with pytest.raises(ValueError, match="feedback"):
        make_review(feedback=value)


@pytest.mark.parametrize(
    "field",
    ["review_id", "experiment_id", "reviewer_actor_id"],
)
@pytest.mark.parametrize("value", [None, "not-a-uuid", 123, True])
def test_invalid_identifiers_are_rejected(field, value):
    with pytest.raises(ValueError, match=field):
        make_review(**{field: value})


def test_invalid_decision_is_rejected():
    with pytest.raises(ValueError, match="decision"):
        make_review(decision="destroyed")


def test_naive_created_at_is_rejected():
    with pytest.raises(ValueError, match="created_at"):
        make_review(created_at=datetime(2030, 1, 1, 12, 0))


def test_review_is_immutable():
    review = make_review()

    with pytest.raises(FrozenInstanceError):
        review.feedback = "Changed"

    with pytest.raises(FrozenInstanceError):
        review.decision = ReviewDecision.NEEDS_REVISION
