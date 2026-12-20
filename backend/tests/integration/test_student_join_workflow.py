"""Integration tests for the student classroom joining workflow against real PostgreSQL.

These tests verify the complete student journey:

    student signs in -> enters classroom join code
    -> backend validates code -> student added to classroom
    -> membership persisted -> student dashboard reflects membership

Fixtures are inserted directly into PostgreSQL using unique random
identifiers. Tests never modify or delete existing data.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.core.config import get_settings
from app.core.database import Database
from app.models.identity import Actor, ActorStatus, ActorType
from app.persistence.serializers import actor_to_record
from app.repositories.postgres import PostgresActorRepository
from app.services.classroom_membership_application import (
    ClassroomMembershipApplicationService,
)
from app.core.domain_errors import NotFoundError, PermissionDeniedError, ConflictError


@pytest.fixture()
def database():
    settings = get_settings()
    if not settings.DATABASE_URL.strip():
        pytest.skip("DATABASE_URL is not configured.")
    db = Database(settings.DATABASE_URL)
    db.open()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def connection(database):
    with database.connection() as connection:
        yield connection


def _save_actor(conn, actor):
    repo = PostgresActorRepository(conn)
    repo.save(actor)
    return actor


def _insert_classroom(conn, classroom_id, owner_actor_id, name="Test Classroom"):
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.classrooms (
            classroom_id, owner_actor_id, name, grade_level,
            academic_year, status, created_at, updated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (classroom_id) DO NOTHING
        """,
        (
            classroom_id,
            owner_actor_id,
            name,
            "9",
            "2024-25",
            "active",
            now,
            now,
        ),
    )


class _Uow:
    """Minimal UnitOfWork stand-in exposing repositories + connection."""

    def __init__(self, conn):
        self._conn = conn
        self._actors = None
        self._investigation = None
        self._memberships = None
        self._entered = True

    def _require_active(self):
        pass

    @property
    def connection(self):
        return self._conn

    @property
    def actors(self):
        if self._actors is None:
            self._actors = PostgresActorRepository(self._conn)
        return self._actors

    @property
    def investigation(self):
        if self._investigation is None:
            from app.repositories.postgres_investigation import (
                PostgresInvestigationRepository,
            )
            self._investigation = PostgresInvestigationRepository(self._conn)
        return self._investigation

    @property
    def memberships(self):
        if self._memberships is None:
            from app.repositories.postgres_classroom_membership import (
                PostgresClassroomMembershipRepository,
            )
            self._memberships = PostgresClassroomMembershipRepository(self._conn)
        return self._memberships


# ------------------------------------------------------------------
# Student join: valid code
# ------------------------------------------------------------------


def test_student_joins_classroom_with_valid_code(connection):
    """A student joins a classroom using a valid teacher-generated code."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    code, _ = service.rotate_join_code(
        teacher, classroom_id, settings.JOIN_CODE_PEPPER
    )

    result = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)

    assert result.classroom_id == classroom_id
    assert result.membership_id is not None
    assert result.reactivated is False

    membership = uow.memberships.get_membership(classroom_id, student.actor_id)
    assert membership is not None
    assert membership.status.value == "active"


# ------------------------------------------------------------------
# Student join: invalid code
# ------------------------------------------------------------------


def test_student_join_with_invalid_code_rejected(connection):
    """An invalid classroom join code is rejected with NotFoundError."""
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, student)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    with pytest.raises(NotFoundError):
        service.join_classroom(student, "INVALID", settings.JOIN_CODE_PEPPER)


# ------------------------------------------------------------------
# Student join: repeated joining (no duplicates)
# ------------------------------------------------------------------


def test_student_repeated_join_does_not_duplicate(connection):
    """Repeated joining with the same code returns the same membership."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    code, _ = service.rotate_join_code(
        teacher, classroom_id, settings.JOIN_CODE_PEPPER
    )

    result1 = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)
    result2 = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)

    assert result1.membership_id == result2.membership_id
    assert result2.reactivated is False

    # Verify only one membership row exists (same transaction).
    row = connection.execute(
        """
        SELECT count(*) FROM public.classroom_memberships
        WHERE classroom_id = %s AND actor_id = %s AND status = 'active'
        """,
        (classroom_id, student.actor_id),
    ).fetchone()
    assert row[0] == 1


# ------------------------------------------------------------------
# Student join: reactivation of removed membership
# ------------------------------------------------------------------


def test_student_rejoins_after_removal(connection):
    """A removed student can rejoin and the membership is reactivated."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    code, _ = service.rotate_join_code(
        teacher, classroom_id, settings.JOIN_CODE_PEPPER
    )

    # First join.
    result1 = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)
    membership_id = result1.membership_id

    # Remove the membership.
    removed = uow.memberships.remove_membership(
        membership_id, datetime.now(timezone.utc)
    )
    assert removed is True

    # Rejoin with the same code.
    result2 = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)
    assert result2.membership_id == membership_id
    assert result2.reactivated is True

    # Verify membership is active again.
    membership = uow.memberships.get_membership(classroom_id, student.actor_id)
    assert membership is not None
    assert membership.status.value == "active"


# ------------------------------------------------------------------
# Student cannot access teacher-only functions
# ------------------------------------------------------------------


def test_student_cannot_rotate_classroom_join_code(connection):
    """A student cannot rotate the classroom join code (teacher-only)."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    with pytest.raises(PermissionDeniedError):
        service.rotate_join_code(
            student, classroom_id, settings.JOIN_CODE_PEPPER
        )
