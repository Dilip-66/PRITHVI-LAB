
"""PostgreSQL repository for classroom sessions and memberships."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.classroom import ClassroomSession, SessionMembership
from app.persistence.serializers import (
    session_from_record,
    session_membership_from_record,
    session_membership_to_record,
    session_to_record,
)


_SESSION_COLUMNS = (
    "session_id",
    "owner_actor_id",
    "join_code_hash",
    "created_at",
    "expires_at",
    "status",
    "closed_at",
)

_MEMBERSHIP_COLUMNS = (
    "membership_id",
    "session_id",
    "actor_id",
    "joined_at",
    "role",
    "is_active",
)


class PostgresSessionRepository:
    """Persist classroom sessions and their memberships.

    The connection is borrowed from the caller. This repository never
    commits, rolls back, closes, or otherwise manages its lifecycle.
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

    def get_by_id(self, session_id: UUID) -> ClassroomSession | None:
        """Retrieve a session by its UUID."""

        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                session_id,
                owner_actor_id,
                join_code_hash,
                created_at,
                expires_at,
                status,
                closed_at
            FROM public.classroom_sessions
            WHERE session_id = %s
            """,
            (session_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return session_from_record(
            self._mapping(_SESSION_COLUMNS, row)
        )

    def get_by_join_code_digest(
        self,
        join_code_digest: str,
    ) -> ClassroomSession | None:
        """Retrieve a session using its hashed join-code digest."""

        if not isinstance(join_code_digest, str) or not join_code_digest.strip():
            raise ValueError("join_code_digest must be a non-empty string.")

        cursor = self._connection.execute(
            """
            SELECT
                session_id,
                owner_actor_id,
                join_code_hash,
                created_at,
                expires_at,
                status,
                closed_at
            FROM public.classroom_sessions
            WHERE join_code_hash = %s
            """,
            (join_code_digest,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return session_from_record(
            self._mapping(_SESSION_COLUMNS, row)
        )

    def save(self, session: ClassroomSession) -> None:
        """Insert or update a classroom session."""

        if not isinstance(session, ClassroomSession):
            raise ValueError("session must be a ClassroomSession instance.")

        record = session_to_record(session)

        self._connection.execute(
            """
            INSERT INTO public.classroom_sessions (
                session_id,
                owner_actor_id,
                join_code_hash,
                created_at,
                expires_at,
                status,
                closed_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (session_id)
            DO UPDATE SET
                owner_actor_id = EXCLUDED.owner_actor_id,
                join_code_hash = EXCLUDED.join_code_hash,
                expires_at = EXCLUDED.expires_at,
                status = EXCLUDED.status,
                closed_at = EXCLUDED.closed_at
            """,
            (
                record["session_id"],
                record["owner_actor_id"],
                record["join_code_hash"],
                record["created_at"],
                record["expires_at"],
                record["status"],
                record["closed_at"],
            ),
        )

    def get_by_join_code_digest_for_update(
        self,
        join_code_digest: str,
    ) -> ClassroomSession | None:
        """Retrieve and lock a session while processing a join."""
        if not isinstance(join_code_digest, str) or not join_code_digest.strip():
            raise ValueError("join_code_digest must be a non-empty string.")

        cursor = self._connection.execute(
            """
            SELECT
                session_id,
                owner_actor_id,
                join_code_hash,
                created_at,
                expires_at,
                status,
                closed_at
            FROM public.classroom_sessions
            WHERE join_code_hash = %s
            FOR UPDATE
            """,
            (join_code_digest,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return session_from_record(
            self._mapping(_SESSION_COLUMNS, row)
        )

    def add_membership(self, membership: SessionMembership) -> None:
        """Insert a session membership."""

        if not isinstance(membership, SessionMembership):
            raise ValueError(
                "membership must be a SessionMembership instance."
            )

        record = session_membership_to_record(membership)

        self._connection.execute(
            """
            INSERT INTO public.session_memberships (
                membership_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (session_id, actor_id)
            DO NOTHING
            """,
            (
                record["membership_id"],
                record["session_id"],
                record["actor_id"],
                record["joined_at"],
                record["role"],
                record["is_active"],
            ),
        )

    def get_membership(
        self,
        session_id: UUID,
        actor_id: UUID,
    ) -> SessionMembership | None:
        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")
        if not isinstance(actor_id, UUID):
            raise ValueError("actor_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                membership_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            FROM public.session_memberships
            WHERE session_id = %s AND actor_id = %s
            LIMIT 1
            """,
            (session_id, actor_id),
        )

        row = cursor.fetchone()
        if row is None:
            return None

        return session_membership_from_record(
            self._mapping(_MEMBERSHIP_COLUMNS, row)
        )

    def list_memberships(
        self,
        session_id: UUID,
    ) -> tuple[SessionMembership, ...]:
        """Return all memberships for a session in join-time order."""

        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                membership_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            FROM public.session_memberships
            WHERE session_id = %s
            ORDER BY joined_at ASC, membership_id ASC
            """,
            (session_id,),
        )

        return tuple(
            session_membership_from_record(
                self._mapping(_MEMBERSHIP_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )
