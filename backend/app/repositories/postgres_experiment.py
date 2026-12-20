
"""PostgreSQL persistence for experiment aggregates."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from app.models.experiment import Experiment
from app.persistence.experiment_serializers import (
    experiment_from_record,
    experiment_to_record,
)


_EXPERIMENT_COLUMNS = (
    "experiment_id",
    "session_id",
    "group_id",
    "title",
    "configuration",
    "prediction",
    "simulation",
    "theory",
    "trials",
    "explanation",
    "status",
    "revision_number",
    "created_at",
    "updated_at",
    "experiment_type",
    "measurement_evidence",
)


def _jsonb_or_none(value: Any) -> Jsonb | None:
    """Adapt a Python value to JSONB while preserving SQL NULL."""
    if value is None:
        return None
    return Jsonb(value)


class PostgresExperimentRepository:
    """Persist experiment aggregates using a borrowed connection."""

    def __init__(self, connection: Connection) -> None:
        if connection is None:
            raise ValueError("connection cannot be None.")
        self._connection = connection
        self._measurement_columns: bool | None = None

    def _has_measurement_columns(self) -> bool:
        """Whether the optional measurement migration has been applied.

        The shared database may not be migrated yet. Pendulum experiments
        must keep working exactly as before in that case, so the extra
        columns are only referenced when they actually exist.
        """
        if self._measurement_columns is None:
            cursor = self._connection.execute(
                """
                SELECT 1
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'experiments'
                  AND column_name = 'measurement_evidence'
                """
            )
            self._measurement_columns = cursor.fetchone() is not None
        return self._measurement_columns

    @staticmethod
    def _mapping(
        columns: tuple[str, ...],
        row: tuple[Any, ...],
    ) -> dict[str, Any]:
        return dict(zip(columns, row, strict=True))

    def get_by_id(self, experiment_id: UUID) -> Experiment | None:
        """Retrieve an experiment without acquiring a row lock."""
        return self._get_by_id(experiment_id, for_update=False)

    def get_by_id_for_update(
        self,
        experiment_id: UUID,
    ) -> Experiment | None:
        """Retrieve and lock an experiment for the current transaction."""
        return self._get_by_id(experiment_id, for_update=True)

    def _get_by_id(
        self,
        experiment_id: UUID,
        *,
        for_update: bool,
    ) -> Experiment | None:
        if not isinstance(experiment_id, UUID):
            raise ValueError("experiment_id must be a UUID.")
        lock_clause = " FOR UPDATE" if for_update else ""
        has_measurement = self._has_measurement_columns()
        extra_columns = (
            ",\n                experiment_type,\n                measurement_evidence"
            if has_measurement
            else ""
        )
        columns = (
            _EXPERIMENT_COLUMNS
            if has_measurement
            else _EXPERIMENT_COLUMNS[:14]
        )
        cursor = self._connection.execute(
            f"""
            SELECT
                experiment_id,
                session_id,
                group_id,
                title,
                configuration,
                prediction,
                simulation,
                theory,
                trials,
                explanation,
                status,
                revision_number,
                created_at,
                updated_at{extra_columns}
            FROM public.experiments
            WHERE experiment_id = %s{lock_clause}
            """,
            (experiment_id,),
        )

        row = cursor.fetchone()
        if row is None:
            return None

        return experiment_from_record(
            self._mapping(columns, row)
        )

    def save(self, experiment: Experiment) -> None:
        if not isinstance(experiment, Experiment):
            raise ValueError("experiment must be an Experiment instance.")

        record = experiment_to_record(experiment)

        has_measurement = self._has_measurement_columns()
        if experiment.experiment_type.is_measurement and not has_measurement:
            raise ValueError(
                "Measurement experiments require the measurement migration "
                "to be applied to the database."
            )
        extra_values = (
            (
                record["experiment_type"],
                _jsonb_or_none(record["measurement_evidence"]),
            )
            if has_measurement
            else ()
        )
        extra_columns = (
            ",\n                experiment_type,\n                measurement_evidence"
            if has_measurement
            else ""
        )
        extra_placeholders = ",\n                %s,\n                %s" if has_measurement else ""
        extra_update = (
            ",\n                experiment_type = EXCLUDED.experiment_type"
            ",\n                measurement_evidence = EXCLUDED.measurement_evidence"
            if has_measurement
            else ""
        )

        parameters = (
            record["experiment_id"],
            record["group_id"],
            record["title"],
            Jsonb(record["configuration"]) if record["configuration"] is not None else None,
            _jsonb_or_none(record["prediction"]),
            _jsonb_or_none(record["simulation"]),
            _jsonb_or_none(record["theory"]),
            Jsonb(record["trials"]),
            record["explanation"],
            record["status"],
            record["revision_number"],
            record["created_at"],
            record["updated_at"],
            *extra_values,
            record["group_id"],
        )

        cursor = self._connection.execute(
            f"""
            INSERT INTO public.experiments (
                experiment_id,
                session_id,
                group_id,
                title,
                configuration,
                prediction,
                simulation,
                theory,
                trials,
                explanation,
                status,
                revision_number,
                created_at,
                updated_at{extra_columns}
            )
            SELECT
                %s,
                cg.session_id,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s{extra_placeholders}
            FROM public.classroom_groups AS cg
            WHERE cg.group_id = %s
            ON CONFLICT (experiment_id)
            DO UPDATE SET
                title = EXCLUDED.title,
                configuration = EXCLUDED.configuration,
                prediction = EXCLUDED.prediction,
                simulation = EXCLUDED.simulation,
                theory = EXCLUDED.theory,
                trials = EXCLUDED.trials,
                explanation = EXCLUDED.explanation,
                status = EXCLUDED.status,
                revision_number = EXCLUDED.revision_number,
                updated_at = EXCLUDED.updated_at{extra_update}
            WHERE
                public.experiments.group_id = EXCLUDED.group_id
                AND public.experiments.session_id = EXCLUDED.session_id
            RETURNING experiment_id
            """,
            parameters,
        )

        if cursor.fetchone() is None:
            raise ValueError(
                "Experiment could not be saved: its group does not exist "
                "or its group assignment cannot be changed."
            )
