"""PostgreSQL persistence for account-based classroom memberships.

A classroom join code grants membership in one classroom — never
authentication, never teacher powers, never another classroom. Codes
are stored as domain-separated HMAC digests; raw codes are shown once
to the teacher at rotation time.
"""

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from uuid import UUID

from psycopg import Connection

from app.models.classroom import (
    ClassroomMembership,
    MembershipStatus,
)
from app.models.investigation import Classroom

_MEMBERSHIP_COLUMNS = (
    "membership_id",
    "classroom_id",
    "actor_id",
    "role",
    "status",
    "joined_at",
    "removed_at",
)

_CLASSROOM_COLUMNS = (
    "classroom_id",
    "owner_actor_id",
    "name",
    "grade_level",
    "academic_year",
    "status",
    "created_at",
    "updated_at",
)


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(f"{field_name} must be a UUID.")
    return value


def _mapping(columns: tuple[str, ...], row: tuple[Any, ...]) -> Mapping[str, Any]:
    return dict(zip(columns, row, strict=True))


def _membership_from_record(record: Mapping[str, Any]) -> ClassroomMembership:
    return ClassroomMembership(
        membership_id=record["membership_id"],
        classroom_id=record["classroom_id"],
        actor_id=record["actor_id"],
        role=record["role"],
        status=MembershipStatus(record["status"]),
        joined_at=record["joined_at"],
        removed_at=record["removed_at"],
    )


def _classroom_from_record(record: Mapping[str, Any]) -> Classroom:
    return Classroom(
        classroom_id=record["classroom_id"],
        owner_actor_id=record["owner_actor_id"],
        name=record["name"],
        grade_level=record["grade_level"],
        academic_year=record["academic_year"],
        status=record["status"],
        created_at=record["created_at"],
        updated_at=record["updated_at"],
    )


class PostgresClassroomMembershipRepository:
    """Persist classroom memberships and join-code digests."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    # ---------- join codes ---------- #
    def set_join_code(
        self,
        classroom_id: UUID,
        digest: str,
        rotated_at: datetime,
    ) -> None:
        _require_uuid(classroom_id, "classroom_id")
        self._connection.execute(
            """
            UPDATE public.classrooms
               SET join_code_hash = %s,
                   join_code_rotated_at = %s,
                   updated_at = %s
             WHERE classroom_id = %s
            """,
            (digest, rotated_at, rotated_at, classroom_id),
        )

    def get_classroom_by_join_digest(
        self,
        digest: str,
        *,
        for_update: bool = False,
    ) -> Classroom | None:
        sql = """
            SELECT classroom_id, owner_actor_id, name, grade_level,
                   academic_year, status, created_at, updated_at
              FROM public.classrooms
             WHERE join_code_hash = %s
        """
        if for_update:
            sql += " FOR UPDATE"

        cursor = self._connection.execute(sql, (digest,))
        row = cursor.fetchone()
        if row is None:
            return None
        return _classroom_from_record(_mapping(_CLASSROOM_COLUMNS, row))

    # ---------- memberships ---------- #
    def get_membership(
        self,
        classroom_id: UUID,
        actor_id: UUID,
    ) -> ClassroomMembership | None:
        _require_uuid(classroom_id, "classroom_id")
        _require_uuid(actor_id, "actor_id")
        cursor = self._connection.execute(
            f"""
            SELECT {", ".join(_MEMBERSHIP_COLUMNS)}
              FROM public.classroom_memberships
             WHERE classroom_id = %s AND actor_id = %s
            """,
            (classroom_id, actor_id),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return _membership_from_record(_mapping(_MEMBERSHIP_COLUMNS, row))

    def insert_membership(self, membership: ClassroomMembership) -> None:
        self._connection.execute(
            """
            INSERT INTO public.classroom_memberships (
                membership_id,
                classroom_id,
                actor_id,
                role,
                status,
                joined_at,
                removed_at,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                membership.membership_id,
                membership.classroom_id,
                membership.actor_id,
                membership.role,
                membership.status.value,
                membership.joined_at,
                membership.removed_at,
                membership.joined_at,
                membership.joined_at,
            ),
        )

    def reactivate_membership(
        self,
        membership_id: UUID,
        joined_at: datetime,
    ) -> None:
        _require_uuid(membership_id, "membership_id")
        self._connection.execute(
            """
            UPDATE public.classroom_memberships
               SET status = 'active',
                   joined_at = %s,
                   removed_at = NULL,
                   updated_at = %s
             WHERE membership_id = %s
            """,
            (joined_at, joined_at, membership_id),
        )

    def list_active_by_classroom(self, classroom_id: UUID) -> tuple[ClassroomMembership, ...]:
        _require_uuid(classroom_id, "classroom_id")
        cursor = self._connection.execute(
            f"""
            SELECT {", ".join(_MEMBERSHIP_COLUMNS)}
              FROM public.classroom_memberships
             WHERE classroom_id = %s AND status = 'active'
             ORDER BY joined_at ASC
            """,
            (classroom_id,),
        )
        return tuple(
            _membership_from_record(_mapping(_MEMBERSHIP_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def list_active_by_actor(self, actor_id: UUID) -> tuple[ClassroomMembership, ...]:
        _require_uuid(actor_id, "actor_id")
        cursor = self._connection.execute(
            f"""
            SELECT {", ".join(_MEMBERSHIP_COLUMNS)}
              FROM public.classroom_memberships
             WHERE actor_id = %s AND status = 'active'
             ORDER BY joined_at ASC
            """,
            (actor_id,),
        )
        return tuple(
            _membership_from_record(_mapping(_MEMBERSHIP_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def list_active_classrooms_by_actor(
        self, actor_id: UUID
    ) -> tuple[tuple[ClassroomMembership, Classroom], ...]:
        _require_uuid(actor_id, "actor_id")
        cursor = self._connection.execute(
            f"""
            SELECT {", ".join("m." + c for c in _MEMBERSHIP_COLUMNS)},
                   {", ".join("c." + c for c in _CLASSROOM_COLUMNS)}
              FROM public.classroom_memberships AS m
              JOIN public.classrooms AS c
                ON c.classroom_id = m.classroom_id
             WHERE m.actor_id = %s AND m.status = 'active'
               AND c.status = 'active'
             ORDER BY m.joined_at ASC
            """,
            (actor_id,),
        )
        rows: list[tuple[ClassroomMembership, Classroom]] = []
        for row in cursor.fetchall():
            membership_record = dict(zip(_MEMBERSHIP_COLUMNS, row[: len(_MEMBERSHIP_COLUMNS)], strict=True))
            classroom_record = dict(zip(_CLASSROOM_COLUMNS, row[len(_MEMBERSHIP_COLUMNS):], strict=True))
            rows.append((
                _membership_from_record(membership_record),
                _classroom_from_record(classroom_record),
            ))
        return tuple(rows)

    def remove_membership(
        self,
        membership_id: UUID,
        removed_at: datetime,
    ) -> bool:
        _require_uuid(membership_id, "membership_id")
        cursor = self._connection.execute(
            """
            UPDATE public.classroom_memberships
               SET status = 'removed',
                   removed_at = %s,
                   updated_at = %s
             WHERE membership_id = %s AND status = 'active'
            """,
            (removed_at, removed_at, membership_id),
        )
        return (cursor.rowcount or 0) > 0

    def get_membership_by_id(self, membership_id: UUID) -> ClassroomMembership | None:
        _require_uuid(membership_id, "membership_id")
        cursor = self._connection.execute(
            f"""
            SELECT {", ".join(_MEMBERSHIP_COLUMNS)}
              FROM public.classroom_memberships
             WHERE membership_id = %s
            """,
            (membership_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return _membership_from_record(_mapping(_MEMBERSHIP_COLUMNS, row))
