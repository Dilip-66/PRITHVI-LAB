"""PostgreSQL repository for classroom groups and memberships."""

from collections.abc import Mapping
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.classroom import ClassroomGroup, GroupMembership
from app.persistence.serializers import (
    group_from_record,
    group_membership_from_record,
    group_membership_to_record,
    group_to_record,
)


_GROUP_COLUMNS = (
    "group_id",
    "session_id",
    "name",
    "created_at",
    "status",
    "archived_at",
)

_MEMBERSHIP_COLUMNS = (
    "membership_id",
    "group_id",
    "session_id",
    "actor_id",
    "joined_at",
    "role",
    "is_active",
)


class PostgresGroupRepository:
    """Persist classroom groups and their memberships.

    The session row lock is intentional: all group mutations in one
    classroom serialize on the same session. The unique indexes remain
    the final protection if another code path bypasses the service.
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

    def lock_session(self, session_id: UUID) -> bool:
        """Lock the classroom session row to serialize group mutations."""
        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT session_id
            FROM public.classroom_sessions
            WHERE session_id = %s
            FOR UPDATE
            """,
            (session_id,),
        )

        return cursor.fetchone() is not None

    def get_by_id(self, group_id: UUID) -> ClassroomGroup | None:
        """Retrieve a group by its UUID."""

        if not isinstance(group_id, UUID):
            raise ValueError("group_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                group_id,
                session_id,
                name,
                created_at,
                status,
                archived_at
            FROM public.classroom_groups
            WHERE group_id = %s
            """,
            (group_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return group_from_record(
            self._mapping(_GROUP_COLUMNS, row)
        )

    def get_by_id_for_update(
        self,
        group_id: UUID,
    ) -> ClassroomGroup | None:
        """Retrieve and lock a group while processing a mutation."""

        if not isinstance(group_id, UUID):
            raise ValueError("group_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                group_id,
                session_id,
                name,
                created_at,
                status,
                archived_at
            FROM public.classroom_groups
            WHERE group_id = %s
            FOR UPDATE
            """,
            (group_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return group_from_record(
            self._mapping(_GROUP_COLUMNS, row)
        )

    def list_by_session(
        self,
        session_id: UUID,
    ) -> tuple[ClassroomGroup, ...]:
        """List groups belonging to a classroom session."""

        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                group_id,
                session_id,
                name,
                created_at,
                status,
                archived_at
            FROM public.classroom_groups
            WHERE session_id = %s
            ORDER BY created_at ASC, group_id ASC
            """,
            (session_id,),
        )

        return tuple(
            group_from_record(
                self._mapping(_GROUP_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )

    def save(self, group: ClassroomGroup) -> None:
        """Insert or update a group without allowing session transfers."""

        if not isinstance(group, ClassroomGroup):
            raise ValueError("group must be a ClassroomGroup instance.")

        record = group_to_record(group)

        self._connection.execute(
            """
            INSERT INTO public.classroom_groups (
                group_id,
                session_id,
                name,
                created_at,
                status,
                archived_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (group_id)
            DO UPDATE SET
                name = EXCLUDED.name,
                status = EXCLUDED.status,
                archived_at = EXCLUDED.archived_at
            """,
            (
                record["group_id"],
                record["session_id"],
                record["name"],
                record["created_at"],
                record["status"],
                record["archived_at"],
            ),
        )

    def add_membership(self, membership: GroupMembership) -> None:
        """Add a member only if they actively belong to the group's session."""

        if not isinstance(membership, GroupMembership):
            raise ValueError(
                "membership must be a GroupMembership instance."
            )

        record = group_membership_to_record(membership)

        cursor = self._connection.execute(
            """
            INSERT INTO public.group_memberships (
                membership_id,
                group_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            )
            SELECT
                %s,
                cg.group_id,
                cg.session_id,
                %s,
                %s,
                %s,
                %s
            FROM public.classroom_groups AS cg
            INNER JOIN public.session_memberships AS sm
                ON sm.session_id = cg.session_id
                AND sm.actor_id = %s
                AND sm.is_active = TRUE
            WHERE cg.group_id = %s
            RETURNING membership_id
            """,
            (
                record["membership_id"],
                record["actor_id"],
                record["joined_at"],
                record["role"],
                record["is_active"],
                record["actor_id"],
                record["group_id"],
            ),
        )

        if cursor.fetchone() is None:
            raise ValueError(
                "Group membership requires an existing group and "
                "an active session membership for the same actor."
            )

    def get_membership(
        self,
        group_id: UUID,
        actor_id: UUID,
    ) -> GroupMembership | None:
        """Retrieve a membership for an actor within a group."""

        if not isinstance(group_id, UUID):
            raise ValueError("group_id must be a UUID.")
        if not isinstance(actor_id, UUID):
            raise ValueError("actor_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                membership_id,
                group_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            FROM public.group_memberships
            WHERE group_id = %s
              AND actor_id = %s
            """,
            (group_id, actor_id),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return group_membership_from_record(
            self._mapping(_MEMBERSHIP_COLUMNS, row)
        )

    def get_active_membership_for_session(
        self,
        session_id: UUID,
        actor_id: UUID,
    ) -> GroupMembership | None:
        """Retrieve an actor's active group membership within a session."""

        if not isinstance(session_id, UUID):
            raise ValueError("session_id must be a UUID.")
        if not isinstance(actor_id, UUID):
            raise ValueError("actor_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                gm.membership_id,
                gm.group_id,
                gm.session_id,
                gm.actor_id,
                gm.joined_at,
                gm.role,
                gm.is_active
            FROM public.group_memberships AS gm
            INNER JOIN public.classroom_groups AS cg
                ON cg.group_id = gm.group_id
               AND cg.session_id = gm.session_id
            WHERE gm.session_id = %s
              AND gm.actor_id = %s
              AND gm.is_active = TRUE
              AND cg.status = 'active'
            """,
            (session_id, actor_id),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        return group_membership_from_record(
            self._mapping(_MEMBERSHIP_COLUMNS, row)
        )

    def save_membership(self, membership: GroupMembership) -> None:
        """Insert or update a membership, verifying session consistency."""

        if not isinstance(membership, GroupMembership):
            raise ValueError(
                "membership must be a GroupMembership instance."
            )

        record = group_membership_to_record(membership)

        cursor = self._connection.execute(
            """
            INSERT INTO public.group_memberships (
                membership_id,
                group_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (group_id, actor_id)
            DO UPDATE SET
                session_id = EXCLUDED.session_id,
                joined_at = EXCLUDED.joined_at,
                role = EXCLUDED.role,
                is_active = EXCLUDED.is_active
            WHERE group_memberships.group_id = EXCLUDED.group_id
              AND group_memberships.actor_id = EXCLUDED.actor_id
              AND group_memberships.session_id = EXCLUDED.session_id
            RETURNING membership_id
            """,
            (
                record["membership_id"],
                record["group_id"],
                record["session_id"],
                record["actor_id"],
                record["joined_at"],
                record["role"],
                record["is_active"],
            ),
        )

        if cursor.fetchone() is None:
            raise ValueError(
                "Unable to save membership; session consistency check failed."
            )

    def list_memberships(
        self,
        group_id: UUID,
    ) -> tuple[GroupMembership, ...]:
        """List memberships belonging to a group."""

        if not isinstance(group_id, UUID):
            raise ValueError("group_id must be a UUID.")

        cursor = self._connection.execute(
            """
            SELECT
                membership_id,
                group_id,
                session_id,
                actor_id,
                joined_at,
                role,
                is_active
            FROM public.group_memberships
            WHERE group_id = %s
            ORDER BY joined_at ASC, membership_id ASC
            """,
            (group_id,),
        )

        return tuple(
            group_membership_from_record(
                self._mapping(_MEMBERSHIP_COLUMNS, row)
            )
            for row in cursor.fetchall()
        )
