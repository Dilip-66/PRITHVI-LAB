"""PostgreSQL persistence for classrooms and investigation sessions.

Investigation sessions are persisted as ``classroom_sessions`` rows with
the investigation columns added in migration 202611180001. This
repository never touches experiment evidence; experiments remain owned
by ``PostgresExperimentRepository``. The connection is borrowed from
the caller; the Unit of Work owns the transaction.
"""

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.types.json import Jsonb

from app.models.experiment import Experiment
from app.models.investigation import (
    Classroom,
    GroupAccessCredential,
    InvestigationAccessMode,
    InvestigationSession,
    InvestigationStatus,
    RoleAssignment,
    GroupRole,
    WorkspaceState,
)
from app.persistence.experiment_serializers import experiment_from_record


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

_SESSION_COLUMNS = (
    "session_id",
    "owner_actor_id",
    "classroom_id",
    "title",
    "experiment_key",
    "experiment_version",
    "access_mode",
    "status",
    "join_code_hash",
    "created_at",
    "expires_at",
    "started_at",
    "paused_at",
    "closed_at",
    "access_epoch",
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
)


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(f"{field_name} must be a UUID.")

    return value


def _mapping(
    columns: tuple[str, ...],
    row: tuple[Any, ...],
) -> Mapping[str, Any]:
    return dict(zip(columns, row, strict=True))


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


def _session_from_record(record: Mapping[str, Any]) -> InvestigationSession:
    return InvestigationSession(
        session_id=record["session_id"],
        owner_actor_id=record["owner_actor_id"],
        classroom_id=record["classroom_id"],
        title=record["title"],
        experiment_key=record["experiment_key"],
        experiment_version=record["experiment_version"],
        access_mode=InvestigationAccessMode(record["access_mode"]),
        status=InvestigationStatus(record["status"]),
        join_code_hash=record["join_code_hash"],
        created_at=record["created_at"],
        expires_at=record["expires_at"],
        started_at=record["started_at"],
        paused_at=record["paused_at"],
        closed_at=record["closed_at"],
        access_epoch=record["access_epoch"],
    )


class PostgresInvestigationRepository:
    """Persist classrooms, investigation sessions and access state."""

    def __init__(self, connection: Connection[Any]) -> None:
        if connection is None:
            raise ValueError("A PostgreSQL connection is required.")

        self._connection = connection

    # ------------------------------------------------------------ #
    # Classrooms
    # ------------------------------------------------------------ #

    def create_classroom(self, classroom: Classroom) -> None:
        if not isinstance(classroom, Classroom):
            raise ValueError("classroom must be a Classroom.")

        self._connection.execute(
            """
            INSERT INTO public.classrooms (
                classroom_id,
                owner_actor_id,
                name,
                grade_level,
                academic_year,
                status,
                created_at,
                updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                classroom.classroom_id,
                classroom.owner_actor_id,
                classroom.name,
                classroom.grade_level,
                classroom.academic_year,
                classroom.status,
                classroom.created_at,
                classroom.updated_at,
            ),
        )

    def get_classroom_by_id(self, classroom_id: UUID) -> Classroom | None:
        _require_uuid(classroom_id, "classroom_id")

        cursor = self._connection.execute(
            """
            SELECT
                classroom_id,
                owner_actor_id,
                name,
                grade_level,
                academic_year,
                status,
                created_at,
                updated_at
            FROM public.classrooms
            WHERE classroom_id = %s
            """,
            (classroom_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return _classroom_from_record(_mapping(_CLASSROOM_COLUMNS, row))

    def list_classrooms_by_owner(
        self,
        owner_actor_id: UUID,
    ) -> tuple[Classroom, ...]:
        _require_uuid(owner_actor_id, "owner_actor_id")

        cursor = self._connection.execute(
            """
            SELECT
                classroom_id,
                owner_actor_id,
                name,
                grade_level,
                academic_year,
                status,
                created_at,
                updated_at
            FROM public.classrooms
            WHERE owner_actor_id = %s
            ORDER BY created_at DESC, classroom_id DESC
            """,
            (owner_actor_id,),
        )
        return tuple(
            _classroom_from_record(_mapping(_CLASSROOM_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def update_classroom(self, classroom: Classroom) -> None:
        if not isinstance(classroom, Classroom):
            raise ValueError("classroom must be a Classroom.")

        self._connection.execute(
            """
            UPDATE public.classrooms
               SET name = %s,
                   grade_level = %s,
                   academic_year = %s,
                   status = %s,
                   updated_at = %s
             WHERE classroom_id = %s
            """,
            (
                classroom.name,
                classroom.grade_level,
                classroom.academic_year,
                classroom.status,
                classroom.updated_at,
                classroom.classroom_id,
            ),
        )

    def count_sessions_and_groups_by_classroom(
        self,
        classroom_id: UUID,
    ) -> dict[str, int]:
        _require_uuid(classroom_id, "classroom_id")

        cursor = self._connection.execute(
            """
            SELECT
                count(DISTINCT s.session_id) AS session_count,
                count(DISTINCT g.group_id) AS group_count,
                count(DISTINCT g.group_id) FILTER (
                    WHERE s.status = 'active'
                ) AS active_group_count
            FROM public.classroom_sessions AS s
            LEFT JOIN public.classroom_groups AS g
                ON g.session_id = s.session_id
            WHERE s.classroom_id = %s
            """,
            (classroom_id,),
        )
        row = cursor.fetchone()
        session_count, group_count, active_group_count = row or (0, 0, 0)
        return {
            "session_count": int(session_count or 0),
            "group_count": int(group_count or 0),
            "active_group_count": int(active_group_count or 0),
        }

    # ------------------------------------------------------------ #
    # Investigation sessions
    # ------------------------------------------------------------ #

    def create_investigation_session(
        self,
        session_id: UUID,
        owner_actor_id: UUID,
        classroom_id: UUID | None,
        title: str,
        experiment_key: str,
        experiment_version: str,
        access_mode: InvestigationAccessMode,
        join_code_hash: str,
        created_at: datetime,
        expires_at: datetime,
    ) -> None:
        self._connection.execute(
            """
            INSERT INTO public.classroom_sessions (
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode,
                join_code_hash,
                status,
                created_at,
                expires_at,
                access_epoch
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'draft', %s, %s, 0)
            """,
            (
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode.value,
                join_code_hash,
                created_at,
                expires_at,
            ),
        )

    def get_investigation_session(
        self,
        session_id: UUID,
        *,
        for_update: bool = False,
    ) -> InvestigationSession | None:
        _require_uuid(session_id, "session_id")
        lock_clause = " FOR UPDATE" if for_update else ""

        cursor = self._connection.execute(
            f"""
            SELECT
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode,
                status,
                join_code_hash,
                created_at,
                expires_at,
                started_at,
                paused_at,
                closed_at,
                access_epoch
            FROM public.classroom_sessions
            WHERE session_id = %s{lock_clause}
            """,
            (session_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return _session_from_record(_mapping(_SESSION_COLUMNS, row))

    def get_by_join_code_digest(
        self,
        join_code_digest: str,
        *,
        for_update: bool = False,
    ) -> InvestigationSession | None:
        if not isinstance(join_code_digest, str) or not join_code_digest.strip():
            raise ValueError("join_code_digest must be a non-empty string.")

        lock_clause = " FOR UPDATE" if for_update else ""
        cursor = self._connection.execute(
            f"""
            SELECT
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode,
                status,
                join_code_hash,
                created_at,
                expires_at,
                started_at,
                paused_at,
                closed_at,
                access_epoch
            FROM public.classroom_sessions
            WHERE join_code_hash = %s{lock_clause}
            """,
            (join_code_digest,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return _session_from_record(_mapping(_SESSION_COLUMNS, row))

    def list_sessions_by_classroom(
        self,
        classroom_id: UUID,
    ) -> tuple[InvestigationSession, ...]:
        _require_uuid(classroom_id, "classroom_id")

        cursor = self._connection.execute(
            """
            SELECT
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode,
                status,
                join_code_hash,
                created_at,
                expires_at,
                started_at,
                paused_at,
                closed_at,
                access_epoch
            FROM public.classroom_sessions
            WHERE classroom_id = %s
            ORDER BY created_at DESC, session_id DESC
            """,
            (classroom_id,),
        )
        return tuple(
            _session_from_record(_mapping(_SESSION_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def list_sessions_by_owner(
        self,
        owner_actor_id: UUID,
        limit: int | None = None,
    ) -> tuple[InvestigationSession, ...]:
        _require_uuid(owner_actor_id, "owner_actor_id")

        sql = """
            SELECT
                session_id,
                owner_actor_id,
                classroom_id,
                title,
                experiment_key,
                experiment_version,
                access_mode,
                status,
                join_code_hash,
                created_at,
                expires_at,
                started_at,
                paused_at,
                closed_at,
                access_epoch
            FROM public.classroom_sessions
            WHERE owner_actor_id = %s
            ORDER BY created_at DESC, session_id DESC
        """
        params: tuple[Any, ...] = (owner_actor_id,)
        if limit is not None:
            if not isinstance(limit, int) or limit < 1:
                raise ValueError("limit must be a positive integer.")
            sql += " LIMIT %s"
            params = (owner_actor_id, limit)

        cursor = self._connection.execute(sql, params)
        return tuple(
            _session_from_record(_mapping(_SESSION_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def update_investigation_session(
        self,
        session: InvestigationSession,
    ) -> None:
        """Persist mutable investigation fields of a session row."""
        if not isinstance(session, InvestigationSession):
            raise ValueError("session must be an InvestigationSession.")

        cursor = self._connection.execute(
            """
            UPDATE public.classroom_sessions
               SET classroom_id = %s,
                   title = %s,
                   experiment_key = %s,
                   experiment_version = %s,
                   access_mode = %s,
                   status = %s,
                   join_code_hash = %s,
                   expires_at = %s,
                   started_at = %s,
                   paused_at = %s,
                   closed_at = %s,
                   access_epoch = %s
             WHERE session_id = %s
            """,
            (
                session.classroom_id,
                session.title,
                session.experiment_key,
                session.experiment_version,
                session.access_mode.value,
                session.status.value,
                session.join_code_hash,
                session.expires_at,
                session.started_at,
                session.paused_at,
                session.closed_at,
                session.access_epoch,
                session.session_id,
            ),
        )
        if cursor.rowcount != 1:
            raise ValueError(
                f"Investigation session {session.session_id} does not exist."
            )

    def bump_access_epoch(self, session_id: UUID) -> int:
        """Atomically increment the session access epoch; returns new value."""
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
            UPDATE public.classroom_sessions
               SET access_epoch = access_epoch + 1
             WHERE session_id = %s
            RETURNING access_epoch
            """,
            (session_id,),
        )
        row = cursor.fetchone()
        if row is None:
            raise ValueError(f"Session {session_id} does not exist.")

        return int(row[0])

    # ------------------------------------------------------------ #
    # Group runners
    # ------------------------------------------------------------ #

    def get_runner_actor_id(
        self,
        group_id: UUID,
    ) -> UUID | None:
        _require_uuid(group_id, "group_id")

        cursor = self._connection.execute(
            """
            SELECT runner_actor_id
            FROM public.classroom_groups
            WHERE group_id = %s
            """,
            (group_id,),
        )
        row = cursor.fetchone()
        if row is None or row[0] is None:
            return None

        return row[0]

    def set_runner_actor_id(
        self,
        group_id: UUID,
        session_id: UUID,
        runner_actor_id: UUID,
    ) -> bool:
        _require_uuid(group_id, "group_id")
        _require_uuid(session_id, "session_id")
        _require_uuid(runner_actor_id, "runner_actor_id")

        cursor = self._connection.execute(
            """
            UPDATE public.classroom_groups
               SET runner_actor_id = %s
             WHERE group_id = %s
               AND session_id = %s
            """,
            (runner_actor_id, group_id, session_id),
        )
        return cursor.rowcount == 1

    # ------------------------------------------------------------ #
    # Group access credentials
    # ------------------------------------------------------------ #

    def upsert_group_credential(
        self,
        session_id: UUID,
        group_id: UUID,
        credential_hash: str,
        created_at: datetime,
    ) -> None:
        _require_uuid(session_id, "session_id")
        _require_uuid(group_id, "group_id")
        if not credential_hash or not credential_hash.strip():
            raise ValueError("credential_hash must be a non-empty string.")

        self._connection.execute(
            """
            INSERT INTO public.group_access_credentials (
                credential_id,
                session_id,
                group_id,
                credential_hash,
                created_at,
                revoked_at,
                last_used_at
            )
            VALUES (gen_random_uuid(), %s, %s, %s, %s, NULL, NULL)
            ON CONFLICT (session_id, group_id)
            DO UPDATE SET
                credential_hash = EXCLUDED.credential_hash,
                created_at = EXCLUDED.created_at,
                revoked_at = NULL,
                last_used_at = NULL
            """,
            (session_id, group_id, credential_hash, created_at),
        )

    def get_group_credential_by_hash(
        self,
        session_id: UUID,
        credential_hash: str,
    ) -> GroupAccessCredential | None:
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
            SELECT
                credential_id,
                session_id,
                group_id,
                credential_hash,
                created_at,
                revoked_at,
                last_used_at
            FROM public.group_access_credentials
            WHERE session_id = %s
              AND credential_hash = %s
            """,
            (session_id, credential_hash),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return GroupAccessCredential(
            credential_id=row[0],
            session_id=row[1],
            group_id=row[2],
            credential_hash=row[3],
            created_at=row[4],
            revoked_at=row[5],
            last_used_at=row[6],
        )

    def list_group_credentials(
        self,
        session_id: UUID,
    ) -> tuple[GroupAccessCredential, ...]:
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
            SELECT
                credential_id,
                session_id,
                group_id,
                credential_hash,
                created_at,
                revoked_at,
                last_used_at
            FROM public.group_access_credentials
            WHERE session_id = %s
            ORDER BY group_id ASC
            """,
            (session_id,),
        )
        return tuple(
            GroupAccessCredential(
                credential_id=row[0],
                session_id=row[1],
                group_id=row[2],
                credential_hash=row[3],
                created_at=row[4],
                revoked_at=row[5],
                last_used_at=row[6],
            )
            for row in cursor.fetchall()
        )

    def touch_group_credential(
        self,
        credential_id: UUID,
        used_at: datetime,
    ) -> None:
        _require_uuid(credential_id, "credential_id")

        self._connection.execute(
            """
            UPDATE public.group_access_credentials
               SET last_used_at = %s
             WHERE credential_id = %s
            """,
            (used_at, credential_id),
        )

    def revoke_group_credential(
        self,
        session_id: UUID,
        group_id: UUID,
        revoked_at: datetime,
    ) -> bool:
        _require_uuid(session_id, "session_id")
        _require_uuid(group_id, "group_id")

        cursor = self._connection.execute(
            """
            UPDATE public.group_access_credentials
               SET revoked_at = %s
             WHERE session_id = %s
               AND group_id = %s
               AND revoked_at IS NULL
            """,
            (revoked_at, session_id, group_id),
        )
        return cursor.rowcount > 0

    def revoke_all_group_credentials(
        self,
        session_id: UUID,
        revoked_at: datetime,
    ) -> int:
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
            UPDATE public.group_access_credentials
               SET revoked_at = %s
             WHERE session_id = %s
               AND revoked_at IS NULL
            """,
            (revoked_at, session_id),
        )
        return int(cursor.rowcount)

    # ------------------------------------------------------------ #
    # Shared-device workspace state
    # ------------------------------------------------------------ #

    def get_workspace_state(
        self,
        session_id: UUID,
    ) -> WorkspaceState | None:
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
            SELECT session_id, active_group_id, locked, updated_at
            FROM public.session_workspace_states
            WHERE session_id = %s
            """,
            (session_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return WorkspaceState(
            session_id=row[0],
            active_group_id=row[1],
            locked=row[2],
            updated_at=row[3],
        )

    def upsert_workspace_state(
        self,
        session_id: UUID,
        active_group_id: UUID | None,
        locked: bool,
        updated_at: datetime,
    ) -> WorkspaceState:
        _require_uuid(session_id, "session_id")
        if active_group_id is not None:
            _require_uuid(active_group_id, "active_group_id")

        self._connection.execute(
            """
            INSERT INTO public.session_workspace_states (
                session_id,
                active_group_id,
                locked,
                updated_at
            )
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (session_id)
            DO UPDATE SET
                active_group_id = EXCLUDED.active_group_id,
                locked = EXCLUDED.locked,
                updated_at = EXCLUDED.updated_at
            """,
            (session_id, active_group_id, locked, updated_at),
        )
        state = self.get_workspace_state(session_id)
        assert state is not None
        return state

    # ------------------------------------------------------------ #
    # Role assignments
    # ------------------------------------------------------------ #

    def replace_role_assignments(
        self,
        session_id: UUID,
        group_id: UUID,
        assignments: list[tuple[UUID, GroupRole]],
        created_at: datetime,
    ) -> tuple[RoleAssignment, ...]:
        _require_uuid(session_id, "session_id")
        _require_uuid(group_id, "group_id")

        self._connection.execute(
            """
            DELETE FROM public.group_role_assignments
            WHERE session_id = %s
              AND group_id = %s
            """,
            (session_id, group_id),
        )

        for actor_id, role in assignments:
            self._connection.execute(
                """
                INSERT INTO public.group_role_assignments (
                    assignment_id,
                    session_id,
                    group_id,
                    actor_id,
                    role,
                    created_at
                )
                VALUES (gen_random_uuid(), %s, %s, %s, %s, %s)
                """,
                (session_id, group_id, actor_id, role.value, created_at),
            )

        return self.list_role_assignments(session_id, group_id=group_id)

    def list_role_assignments(
        self,
        session_id: UUID,
        group_id: UUID | None = None,
    ) -> tuple[RoleAssignment, ...]:
        _require_uuid(session_id, "session_id")

        sql = """
            SELECT
                assignment_id,
                session_id,
                group_id,
                actor_id,
                role,
                created_at
            FROM public.group_role_assignments
            WHERE session_id = %s
        """
        params: tuple[Any, ...] = (session_id,)
        if group_id is not None:
            _require_uuid(group_id, "group_id")
            sql += " AND group_id = %s"
            params = (session_id, group_id)
        sql += " ORDER BY group_id ASC, created_at ASC, assignment_id ASC"

        cursor = self._connection.execute(sql, params)
        return tuple(
            RoleAssignment(
                assignment_id=row[0],
                session_id=row[1],
                group_id=row[2],
                actor_id=row[3],
                role=GroupRole(row[4]),
                created_at=row[5],
            )
            for row in cursor.fetchall()
        )

    # ------------------------------------------------------------ #
    # Experiments within a session
    # ------------------------------------------------------------ #

    def list_experiments_by_session(
        self,
        session_id: UUID,
    ) -> tuple[Experiment, ...]:
        _require_uuid(session_id, "session_id")

        cursor = self._connection.execute(
            """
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
                updated_at
            FROM public.experiments
            WHERE session_id = %s
            ORDER BY created_at ASC, experiment_id ASC
            """,
            (session_id,),
        )
        return tuple(
            experiment_from_record(_mapping(_EXPERIMENT_COLUMNS, row))
            for row in cursor.fetchall()
        )

    def get_latest_experiment_by_group(
        self,
        session_id: UUID,
        group_id: UUID,
    ) -> Experiment | None:
        _require_uuid(session_id, "session_id")
        _require_uuid(group_id, "group_id")

        cursor = self._connection.execute(
            """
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
                updated_at
            FROM public.experiments
            WHERE session_id = %s
              AND group_id = %s
            ORDER BY created_at DESC, experiment_id DESC
            LIMIT 1
            """,
            (session_id, group_id),
        )
        row = cursor.fetchone()
        if row is None:
            return None

        return experiment_from_record(_mapping(_EXPERIMENT_COLUMNS, row))

    # ------------------------------------------------------------ #
    # Audit
    # ------------------------------------------------------------ #

    def record_audit_event(
        self,
        actor_id: UUID | None,
        session_id: UUID | None,
        classroom_id: UUID | None,
        action: str,
        details: dict[str, Any] | None = None,
        created_at: datetime | None = None,
    ) -> None:
        if not action or not action.strip():
            raise ValueError("action must be a non-empty string.")
        if actor_id is not None:
            _require_uuid(actor_id, "actor_id")
        if session_id is not None:
            _require_uuid(session_id, "session_id")
        if classroom_id is not None:
            _require_uuid(classroom_id, "classroom_id")

        moment = created_at or datetime.now(timezone.utc)
        self._connection.execute(
            """
            INSERT INTO public.audit_events (
                event_id,
                actor_id,
                session_id,
                classroom_id,
                action,
                details,
                created_at
            )
            VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s)
            """,
            (
                actor_id,
                session_id,
                classroom_id,
                action.strip(),
                Jsonb(details or {}),
                moment,
            ),
        )

    # ------------------------------------------------------------ #
    # Dashboard aggregates
    # ------------------------------------------------------------ #

    def owner_dashboard_counts(
        self,
        owner_actor_id: UUID,
    ) -> dict[str, int]:
        _require_uuid(owner_actor_id, "owner_actor_id")

        cursor = self._connection.execute(
            """
            WITH owned_sessions AS (
                SELECT session_id, status
                FROM public.classroom_sessions
                WHERE owner_actor_id = %s
            )
            SELECT
                (SELECT count(*) FROM public.classrooms
                  WHERE owner_actor_id = %s) AS classrooms,
                (SELECT count(*) FROM owned_sessions
                  WHERE status = 'active') AS active_investigations,
                (SELECT count(*) FROM public.classroom_groups g
                   JOIN owned_sessions s ON s.session_id = g.session_id
                  WHERE g.status = 'active') AS total_groups,
                (SELECT count(*) FROM public.experiments e
                   JOIN owned_sessions s ON s.session_id = e.session_id
                  WHERE e.status = 'submitted') AS pending_reviews,
                (SELECT count(*) FROM public.experiments e
                   JOIN owned_sessions s ON s.session_id = e.session_id
                  WHERE e.status = 'reviewed') AS reviewed,
                (SELECT count(*) FROM owned_sessions
                  WHERE status = 'closed') AS completed_investigations
            """,
            (owner_actor_id, owner_actor_id),
        )
        row = cursor.fetchone()
        keys = (
            "classrooms",
            "active_investigations",
            "total_groups",
            "pending_reviews",
            "reviewed",
            "completed_investigations",
        )
        return {key: int(value or 0) for key, value in zip(keys, row)}

    # ------------------------------------------------------------ #
    # Teacher invitations
    # ------------------------------------------------------------ #

    def create_teacher_invitation(
        self,
        invitation_id: UUID,
        email: str,
        token: str,
        invited_by_actor_id: UUID | None,
        expires_at: datetime,
    ) -> None:
        """Insert a new teacher invitation."""
        _require_uuid(invitation_id, "invitation_id")
        if not email or not email.strip():
            raise ValueError("email must be a non-empty string.")
        if not token or not token.strip():
            raise ValueError("token must be a non-empty string.")
        if invited_by_actor_id is not None:
            _require_uuid(invited_by_actor_id, "invited_by_actor_id")

        now = datetime.now(timezone.utc)
        self._connection.execute(
            """
            INSERT INTO public.teacher_invitations (
                invitation_id,
                email,
                token,
                invited_by_actor_id,
                expires_at,
                used_at,
                created_at
            )
            VALUES (%s, %s, %s, %s, %s, NULL, %s)
            """,
            (
                invitation_id,
                email.strip().lower(),
                token.strip(),
                invited_by_actor_id,
                expires_at,
                now,
            ),
        )

    def get_teacher_invitation_by_token(
        self,
        token: str,
        *,
        for_update: bool = False,
    ) -> dict | None:
        """Return an unused, unexpired teacher invitation by token.

        Returns a dict with keys: invitation_id, email, token,
        invited_by_actor_id, expires_at, used_at, created_at.
        """
        if not token or not token.strip():
            raise ValueError("token must be a non-empty string.")

        lock_clause = " FOR UPDATE" if for_update else ""
        cursor = self._connection.execute(
            f"""
            SELECT
                invitation_id,
                email,
                token,
                invited_by_actor_id,
                expires_at,
                used_at,
                created_at
            FROM public.teacher_invitations
            WHERE token = %s
              AND used_at IS NULL
              AND expires_at > now(){lock_clause}
            """,
            (token.strip(),),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            "invitation_id": row[0],
            "email": row[1],
            "token": row[2],
            "invited_by_actor_id": row[3],
            "expires_at": row[4],
            "used_at": row[5],
            "created_at": row[6],
        }

    def mark_teacher_invitation_used(
        self,
        invitation_id: UUID,
        used_at: datetime,
    ) -> bool:
        """Mark a teacher invitation as used. Returns False if not found."""
        _require_uuid(invitation_id, "invitation_id")
        cursor = self._connection.execute(
            """
            UPDATE public.teacher_invitations
               SET used_at = %s
             WHERE invitation_id = %s
               AND used_at IS NULL
            """,
            (used_at, invitation_id),
        )
        return cursor.rowcount > 0

    def get_teacher_invitation_by_email(
        self,
        email: str,
    ) -> dict | None:
        """Return an unused, unexpired teacher invitation by email."""
        if not email or not email.strip():
            raise ValueError("email must be a non-empty string.")

        cursor = self._connection.execute(
            """
            SELECT
                invitation_id,
                email,
                token,
                invited_by_actor_id,
                expires_at,
                used_at,
                created_at
            FROM public.teacher_invitations
            WHERE email = %s
              AND used_at IS NULL
              AND expires_at > now()
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (email.strip().lower(),),
        )
        row = cursor.fetchone()
        if row is None:
            return None
        return {
            "invitation_id": row[0],
            "email": row[1],
            "token": row[2],
            "invited_by_actor_id": row[3],
            "expires_at": row[4],
            "used_at": row[5],
            "created_at": row[6],
        }

    def list_teacher_invitations(
        self,
        invited_by_actor_id: UUID,
    ) -> list[dict]:
        """List invitations created by one teacher without exposing tokens."""
        _require_uuid(invited_by_actor_id, "invited_by_actor_id")

        cursor = self._connection.execute(
            """
            SELECT
                invitation_id,
                email,
                expires_at,
                used_at,
                created_at,
                (used_at IS NULL AND expires_at > now()) AS is_active
            FROM public.teacher_invitations
            WHERE invited_by_actor_id = %s
            ORDER BY created_at DESC
            """,
            (invited_by_actor_id,),
        )
        return [
            {
                "invitation_id": row[0],
                "email": row[1],
                "expires_at": row[2],
                "used_at": row[3],
                "created_at": row[4],
                "is_active": row[5],
            }
            for row in cursor.fetchall()
        ]
