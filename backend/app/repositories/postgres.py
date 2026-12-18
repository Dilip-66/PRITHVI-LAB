"""PostgreSQL repository implementations for PRITHVI LAB."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.identity import Actor
from app.persistence.serializers import (
    actor_from_record,
    actor_to_record,
)


_ACTOR_COLUMNS = (
    "actor_id",
    "actor_type",
    "display_name",
    "status",
    "user_id",
)


class PostgresActorRepository:
    """PostgreSQL persistence for immutable actor domain objects.

    The repository receives a connection owned by its caller.
    It never opens, commits, rolls back, or closes that connection.
    Transaction management belongs to the Unit of Work.
    """

    def __init__(self, connection: Connection[Any]) -> None:
        if connection is None:
            raise ValueError("A PostgreSQL connection is required.")

        self._connection = connection

    def get_by_id(self, actor_id: UUID) -> Actor | None:
        """Retrieve an actor by its internal UUID."""

        if not isinstance(actor_id, UUID):
            raise ValueError("actor_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                actor_id,
                actor_type,
                display_name,
                status,
                user_id
            FROM public.actors
            WHERE actor_id = %s
            """,
            (actor_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        record: Mapping[str, Any] = dict(
            zip(_ACTOR_COLUMNS, row, strict=True)
        )
        return actor_from_record(record)

    def get_by_user_id(self, user_id: UUID) -> Actor | None:
        """Resolve a verified authentication-provider user to an actor."""
        if not isinstance(user_id, UUID):
            raise ValueError("user_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT actor_id, actor_type, display_name, status, user_id
            FROM public.actors
            WHERE user_id = %s
            """,
            (user_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        record: Mapping[str, Any] = dict(
            zip(_ACTOR_COLUMNS, row, strict=True)
        )
        return actor_from_record(record)

    def save(self, actor: Actor) -> None:
        """Insert or update an actor using its stable actor UUID."""

        if not isinstance(actor, Actor):
            raise ValueError("actor must be an Actor instance.")

        record = actor_to_record(actor)

        self._connection.execute(
            """
            INSERT INTO public.actors (
                actor_id,
                actor_type,
                display_name,
                status,
                user_id
            )
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (actor_id)
            DO UPDATE SET
                actor_type = EXCLUDED.actor_type,
                display_name = EXCLUDED.display_name,
                status = EXCLUDED.status,
                user_id = EXCLUDED.user_id
            """,
            (
                record["actor_id"],
                record["actor_type"],
                record["display_name"],
                record["status"],
                record["user_id"],
            ),
        )