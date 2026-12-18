
"""PostgreSQL persistence for immutable teacher reviews."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.review import TeacherReview
from app.persistence.experiment_serializers import (
    review_from_record,
    review_to_record,
)


_REVIEW_COLUMNS = (
    "review_id",
    "experiment_id",
    "reviewer_actor_id",
    "decision",
    "feedback",
    "created_at",
    "reviewed_revision_number",
)


class PostgresTeacherReviewRepository:
    """Persist immutable teacher reviews using a borrowed connection."""

    def __init__(self, connection: Connection) -> None:
        if connection is None:
            raise ValueError("connection cannot be None.")
        self._connection = connection

    @staticmethod
    def _mapping(
        columns: tuple[str, ...],
        row: tuple[Any, ...],
    ) -> dict[str, Any]:
        return dict(zip(columns, row, strict=True))

    def get_by_id(
        self,
        review_id: UUID,
    ) -> TeacherReview | None:
        if not isinstance(review_id, UUID):
            raise ValueError("review_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                review_id,
                experiment_id,
                reviewer_actor_id,
                decision,
                feedback,
                created_at,
                reviewed_revision_number
            FROM public.teacher_reviews
            WHERE review_id = %s
            """,
            (review_id,),
        )

        row = cursor.fetchone()
        if row is None:
            return None

        return review_from_record(
            self._mapping(_REVIEW_COLUMNS, row)
        )

    def save(self, review: TeacherReview) -> None:
        if not isinstance(review, TeacherReview):
            raise ValueError(
                "review must be a TeacherReview instance."
            )

        record = review_to_record(review)

        self._connection.execute(
            """
            INSERT INTO public.teacher_reviews (
                review_id,
                experiment_id,
                reviewer_actor_id,
                decision,
                feedback,
                created_at,
                reviewed_revision_number
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                record["review_id"],
                record["experiment_id"],
                record["reviewer_actor_id"],
                record["decision"],
                record["feedback"],
                record["created_at"],
                record["reviewed_revision_number"],
            ),
        )

    def list_by_experiment(
        self,
        experiment_id: UUID,
    ) -> tuple[TeacherReview, ...]:
        if not isinstance(experiment_id, UUID):
            raise ValueError("experiment_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                review_id,
                experiment_id,
                reviewer_actor_id,
                decision,
                feedback,
                created_at,
                reviewed_revision_number
            FROM public.teacher_reviews
            WHERE experiment_id = %s
            ORDER BY created_at DESC, review_id DESC
            """,
            (experiment_id,),
        )

        return tuple(
            review_from_record(
                self._mapping(_REVIEW_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )
