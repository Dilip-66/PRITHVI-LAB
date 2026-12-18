
"""Tests for PostgreSQL teacher-review persistence."""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models.review import ReviewDecision, TeacherReview
from app.repositories.postgres_teacher_review import (
    PostgresTeacherReviewRepository,
)


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresTeacherReviewRepository(connection)


@pytest.fixture
def review():
    return TeacherReview(
        review_id=uuid4(),
        experiment_id=uuid4(),
        reviewer_actor_id=uuid4(),
        decision=ReviewDecision.APPROVED,
        feedback="The experimental evidence is consistent.",
        created_at=datetime(2026, 11, 16, 10, 30, tzinfo=timezone.utc),
        reviewed_revision_number=4,
    )


def test_get_by_id_returns_review(repository, connection, review):
    connection.execute.return_value.fetchone.return_value = (
        review.review_id,
        review.experiment_id,
        review.reviewer_actor_id,
        review.decision.value,
        review.feedback,
        review.created_at,
        review.reviewed_revision_number,
    )

    result = repository.get_by_id(review.review_id)

    assert result == review
    connection.execute.assert_called_once()

    sql, params = connection.execute.call_args.args
    assert "FROM public.teacher_reviews" in sql
    assert "WHERE review_id = %s" in sql
    assert params == (review.review_id,)


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    result = repository.get_by_id(uuid4())

    assert result is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="review_id must be a UUID"):
        repository.get_by_id("not-a-uuid")


def test_save_inserts_immutable_review(repository, connection, review):
    repository.save(review)

    connection.execute.assert_called_once()
    sql, params = connection.execute.call_args.args

    assert "INSERT INTO public.teacher_reviews" in sql
    assert "UPDATE" not in sql.upper()
    assert "DELETE" not in sql.upper()

    assert params == (
        review.review_id,
        review.experiment_id,
        review.reviewer_actor_id,
        review.decision.value,
        review.feedback,
        review.created_at,
        review.reviewed_revision_number,
    )


def test_save_rejects_invalid_review(repository):
    with pytest.raises(
        ValueError,
        match="review must be a TeacherReview instance",
    ):
        repository.save("invalid")


def test_list_by_experiment_returns_reviews(
    repository,
    connection,
    review,
):
    second_review = TeacherReview(
        review_id=uuid4(),
        experiment_id=review.experiment_id,
        reviewer_actor_id=uuid4(),
        decision=ReviewDecision.NEEDS_REVISION,
        feedback="Please explain the measurement variation.",
        created_at=datetime(
            2026, 11, 16, 11, 30, tzinfo=timezone.utc
        ),
        reviewed_revision_number=7,
    )

    connection.execute.return_value.fetchall.return_value = [
        (
            second_review.review_id,
            second_review.experiment_id,
            second_review.reviewer_actor_id,
            second_review.decision.value,
            second_review.feedback,
            second_review.created_at,
            second_review.reviewed_revision_number,
        ),
        (
            review.review_id,
            review.experiment_id,
            review.reviewer_actor_id,
            review.decision.value,
            review.feedback,
            review.created_at,
            review.reviewed_revision_number,
        ),
    ]

    result = repository.list_by_experiment(review.experiment_id)

    assert result == (second_review, review)
    assert isinstance(result, tuple)

    sql, params = connection.execute.call_args.args
    assert "WHERE experiment_id = %s" in sql
    assert "ORDER BY created_at DESC, review_id DESC" in sql
    assert params == (review.experiment_id,)


def test_list_by_experiment_returns_empty_tuple(
    repository,
    connection,
):
    connection.execute.return_value.fetchall.return_value = []

    result = repository.list_by_experiment(uuid4())

    assert result == ()
    assert isinstance(result, tuple)


def test_list_by_experiment_rejects_non_uuid(repository):
    with pytest.raises(
        ValueError,
        match="experiment_id must be a UUID",
    ):
        repository.list_by_experiment("not-a-uuid")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    review,
):
    connection.execute.return_value.fetchone.return_value = None
    connection.execute.return_value.fetchall.return_value = []

    repository.get_by_id(review.review_id)
    repository.save(review)
    repository.list_by_experiment(review.experiment_id)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()
