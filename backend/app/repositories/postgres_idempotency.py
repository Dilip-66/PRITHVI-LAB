
"""PostgreSQL persistence for durable idempotency records."""

from collections.abc import Mapping
from typing import Any

from psycopg import Connection

from app.core.domain_errors import ConflictError
from app.services.idempotency import (
    PENDING_RESULT_REFERENCE,
    IdempotencyKey,
    IdempotencyRecord,
)


_IDEMPOTENCY_COLUMNS = (
    "actor_id",
    "operation",
    "idempotency_key",
    "request_fingerprint",
    "result_reference",
)


class PostgresIdempotencyRepository:
    """Persist idempotency records using a borrowed connection."""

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

    def get_by_key(
        self,
        idempotency_key: IdempotencyKey,
    ) -> IdempotencyRecord | None:
        """Retrieve a previously stored result for an idempotency key."""

        if not isinstance(idempotency_key, IdempotencyKey):
            raise ValueError(
                "idempotency_key must be an IdempotencyKey instance."
            )

        cursor = self._connection.execute(
            """
            SELECT
                actor_id,
                operation,
                idempotency_key,
                request_fingerprint,
                result_reference
            FROM public.idempotency_records
            WHERE actor_id = %s
              AND operation = %s
              AND idempotency_key = %s
            """,
            (
                idempotency_key.actor_id,
                idempotency_key.operation,
                idempotency_key.key,
            ),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        record = self._mapping(_IDEMPOTENCY_COLUMNS, row)

        return IdempotencyRecord(
            idempotency_key=IdempotencyKey(
                actor_id=record["actor_id"],
                operation=record["operation"],
                key=record["idempotency_key"],
            ),
            request_fingerprint=record["request_fingerprint"],
            result_reference=record["result_reference"],
        )

    def add_if_absent(
        self,
        record: IdempotencyRecord,
    ) -> bool:
        """Atomically insert a record if its key has not been claimed.

        Returns True when inserted and False when the composite key
        already exists. The caller must retrieve and validate the
        existing record after a False result.
        """

        if not isinstance(record, IdempotencyRecord):
            raise ValueError(
                "record must be an IdempotencyRecord instance."
            )

        key = record.idempotency_key

        cursor = self._connection.execute(
            """
            INSERT INTO public.idempotency_records (
                actor_id,
                operation,
                idempotency_key,
                request_fingerprint,
                result_reference
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (
                actor_id,
                operation,
                idempotency_key
            )
            DO NOTHING
            RETURNING actor_id
            """,
            (
                key.actor_id,
                key.operation,
                key.key,
                record.request_fingerprint,
                record.result_reference,
            ),
        )

        return cursor.fetchone() is not None

    def set_result_reference(
        self,
        idempotency_key: IdempotencyKey,
        result_reference: str,
    ) -> None:
        """Complete a previously reserved idempotency record.

        A placeholder record (result pending) transitions to its final
        result. Re-storing the same reference is allowed. Attempting to
        overwrite a finalized record with a *different* result raises a
        ConflictError. No commit or rollback happens here; the caller's
        Unit of Work owns the transaction lifecycle.
        """
        if not isinstance(idempotency_key, IdempotencyKey):
            raise ValueError(
                "idempotency_key must be an IdempotencyKey instance."
            )
        if not isinstance(result_reference, str) or not result_reference:
            raise ValueError("result_reference must be non-empty.")

        key = idempotency_key

        cursor = self._connection.execute(
            """
            UPDATE public.idempotency_records
            SET result_reference = %s
            WHERE actor_id = %s
              AND operation = %s
              AND idempotency_key = %s
              AND (result_reference = %s OR result_reference = %s)
            """,
            (
                result_reference,
                key.actor_id,
                key.operation,
                key.key,
                PENDING_RESULT_REFERENCE,
                result_reference,
            ),
        )

        if cursor.rowcount == 1:
            return

        existing = self.get_by_key(idempotency_key)

        if existing is None:
            raise RuntimeError("Unable to complete the idempotency record.")

        if existing.result_reference == result_reference:
            return

        if existing.result_reference == PENDING_RESULT_REFERENCE:
            raise RuntimeError(
                "Unable to complete the idempotency record."
            )

        raise ConflictError(
            "The idempotency record has already been finalized "
            "with a different result."
        )
