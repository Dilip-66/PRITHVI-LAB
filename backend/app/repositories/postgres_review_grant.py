
"""PostgreSQL repository for explicit teacher-review grants."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.classroom import TeacherReviewGrant
from app.persistence.serializers import (
    review_grant_from_record,
    review_grant_to_record,
)


_GRANT_COLUMNS = (
    "grant_id",
    "teacher_actor_id",
    "session_id",
    "granted_at",
    "experiment_id",
    "revoked_at",
)


class PostgresTeacherReviewGrantRepository:
    """Persist explicit teacher-review grants.

    The connection is borrowed from the caller. Transaction management
    belongs to the Unit of Work, not this repository.
    """

    def __init__(self, connection: Connection[Any]) -> None:
        if connection is None:
            raise ValueError("A PostgreSQL connection is required.")

        self._connection = connection

    @staticmethod
    def _mapping(
        columns: tuple[str, ...],
        row: tuple[Any, ...],
    ) -> Mapping[str, Any]:
        return dict(zip(columns, row, strict=True))

    def get_by_id(
        self,
        grant_id: UUID,
    ) -> TeacherReviewGrant | None:
        """Retrieve a teacher-review grant by its UUID."""

        if not isinstance(grant_id, UUID):
            raise ValueError("grant_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                grant_id,
                teacher_actor_id,
                session_id,
                granted_at,
                experiment_id,
                revoked_at
            FROM public.teacher_review_grants
            WHERE grant_id = %s
            """,
            (grant_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return review_grant_from_record(
            self._mapping(_GRANT_COLUMNS, row)
        )

    def add_review_grant(
        self,
        grant: TeacherReviewGrant,
    ) -> None:
        """Insert a teacher-review grant."""

        if not isinstance(grant, TeacherReviewGrant):
            raise ValueError(
                "grant must be a TeacherReviewGrant instance."
            )

        record = review_grant_to_record(grant)

        self._connection.execute(
            """
            INSERT INTO public.teacher_review_grants (
                grant_id,
                teacher_actor_id,
                session_id,
                granted_at,
                experiment_id,
                revoked_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                record["grant_id"],
                record["teacher_actor_id"],
                record["session_id"],
                record["granted_at"],
                record["experiment_id"],
                record["revoked_at"],
            ),
        )

    def list_by_session(
        self,
        session_id: UUID,
    ) -> tuple[TeacherReviewGrant, ...]:
        """List all grants for a session, including revoked grants."""

        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                grant_id,
                teacher_actor_id,
                session_id,
                granted_at,
                experiment_id,
                revoked_at
            FROM public.teacher_review_grants
            WHERE session_id = %s
            ORDER BY granted_at ASC, grant_id ASC
            """,
            (session_id,),
        )

        return tuple(
            review_grant_from_record(
                self._mapping(_GRANT_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )
