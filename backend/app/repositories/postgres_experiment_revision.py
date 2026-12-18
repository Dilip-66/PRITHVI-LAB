
"""PostgreSQL persistence for immutable experiment revisions."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from app.models.experiment import ExperimentRevision
from app.persistence.experiment_serializers import (
    revision_from_record,
    revision_to_record,
)


_REVISION_COLUMNS = (
    "revision_id",
    "experiment_id",
    "revision_number",
    "snapshot",
    "created_by_actor_id",
    "reason",
    "created_at",
)


class PostgresExperimentRevisionRepository:
    """Persist immutable experiment revisions using a borrowed connection."""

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
        revision_id: UUID,
    ) -> ExperimentRevision | None:
        if not isinstance(revision_id, UUID):
            raise ValueError("revision_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                revision_id,
                experiment_id,
                revision_number,
                snapshot,
                created_by_actor_id,
                reason,
                created_at
            FROM public.experiment_revisions
            WHERE revision_id = %s
            """,
            (revision_id,),
        )

        row = cursor.fetchone()
        if row is None:
            return None

        return revision_from_record(
            self._mapping(_REVISION_COLUMNS, row)
        )

    def save_revision(self, revision: ExperimentRevision) -> None:
        if not isinstance(revision, ExperimentRevision):
            raise ValueError(
                "revision must be an ExperimentRevision instance."
            )

        record = revision_to_record(revision)

        self._connection.execute(
            """
            INSERT INTO public.experiment_revisions (
                revision_id,
                experiment_id,
                revision_number,
                snapshot,
                created_by_actor_id,
                reason,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                record["revision_id"],
                record["experiment_id"],
                record["revision_number"],
                Jsonb(record["snapshot"]),
                record["created_by_actor_id"],
                record["reason"],
                record["created_at"],
            ),
        )

    def list_revisions(
        self,
        experiment_id: UUID,
    ) -> tuple[ExperimentRevision, ...]:
        if not isinstance(experiment_id, UUID):
            raise ValueError("experiment_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                revision_id,
                experiment_id,
                revision_number,
                snapshot,
                created_by_actor_id,
                reason,
                created_at
            FROM public.experiment_revisions
            WHERE experiment_id = %s
            ORDER BY revision_number ASC, revision_id ASC
            """,
            (experiment_id,),
        )

        return tuple(
            revision_from_record(
                self._mapping(_REVISION_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )
