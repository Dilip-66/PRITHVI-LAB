"""Integration tests for the teacher classroom workflow against real PostgreSQL.

These tests verify the complete teacher journey:

    teacher signs up (actor created) -> creates classroom
    -> creates investigation session -> creates groups
    -> generates join codes -> revokes access codes

Fixtures are inserted directly into PostgreSQL using unique random
identifiers. Tests never modify or delete existing data.

The service layer is exercised through the Unit of Work, exactly as the
HTTP endpoints call it, so this verifies the same authorization,
persistence, and business-rule logic.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.core.config import get_settings
from app.core.database import Database
from app.models.identity import Actor, ActorStatus, ActorType
from app.core.domain_errors import PermissionDeniedError, NotFoundError
from app.models.investigation import (
    InvestigationAccessMode,
    InvestigationStatus,
)
from app.models.classroom import (
    ClassroomGroup,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
    SessionMembership,
    SessionMemberRole,
    SessionStatus,
)
from app.persistence.serializers import actor_to_record
from app.repositories.postgres import PostgresActorRepository
from app.services.classroom_application import ClassroomApplicationService
from app.services.classroom_group_application import (
    ClassroomGroupApplicationService,
)
from app.services.classroom_membership_application import (
    ClassroomMembershipApplicationService,
)
from app.services.classroom_session_application import (
    ClassroomSessionApplicationService,
)
from app.services.investigation_session_application import (
    InvestigationSessionApplicationService,
)
from app.services.idempotency import IdempotencyKey
from app.security.join_codes import hash_join_code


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


def _insert_session(
    conn, session_id, owner_actor_id, status="active", classroom_id=None
):
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.classroom_sessions (
            session_id, owner_actor_id, classroom_id, join_code_hash,
            created_at, expires_at, status, title, experiment_key,
            experiment_version, access_mode, access_epoch
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (session_id) DO NOTHING
        """,
        (
            session_id,
            owner_actor_id,
            classroom_id,
            f"test-join-hash-{session_id}",
            now,
            now + timedelta(hours=1),
            status,
            "Test Session",
            "simple-pendulum",
            "1.0.0",
            "student_devices",
            0,
        ),
    )


def _insert_session_membership(
    conn, session_id, actor_id, role="participant", is_active=True
):
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.session_memberships (
            membership_id, session_id, actor_id, joined_at, role, is_active
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (session_id, actor_id) DO NOTHING
        """,
        (uuid4(), session_id, actor_id, now, role, is_active),
    )


def _insert_group_membership(
    conn, group_id, session_id, actor_id, role="member", is_active=True
):
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.group_memberships (
            membership_id, group_id, session_id, actor_id, joined_at, role, is_active
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (group_id, actor_id) DO NOTHING
        """,
        (uuid4(), group_id, session_id, actor_id, now, role, is_active),
    )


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
        self._sessions = None
        self._groups = None
        self._memberships = None
        self._investigation = None
        self._idempotency = None
        self._review_grants = None
        self._teacher_reviews = None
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
    def sessions(self):
        if self._sessions is None:
            from app.repositories.postgres_session import PostgresSessionRepository
            self._sessions = PostgresSessionRepository(self._conn)
        return self._sessions

    @property
    def groups(self):
        if self._groups is None:
            from app.repositories.postgres_group import PostgresGroupRepository
            self._groups = PostgresGroupRepository(self._conn)
        return self._groups

    @property
    def memberships(self):
        if self._memberships is None:
            from app.repositories.postgres_classroom_membership import (
                PostgresClassroomMembershipRepository,
            )
            self._memberships = PostgresClassroomMembershipRepository(self._conn)
        return self._memberships

    @property
    def investigation(self):
        if self._investigation is None:
            from app.repositories.postgres_investigation import (
                PostgresInvestigationRepository,
            )
            self._investigation = PostgresInvestigationRepository(self._conn)
        return self._investigation

    @property
    def idempotency(self):
        if self._idempotency is None:
            from app.repositories.postgres_idempotency import (
                PostgresIdempotencyRepository,
            )
            self._idempotency = PostgresIdempotencyRepository(self._conn)
        return self._idempotency

    @property
    def review_grants(self):
        if self._review_grants is None:
            from app.repositories.postgres_review_grant import (
                PostgresTeacherReviewGrantRepository,
            )
            self._review_grants = PostgresTeacherReviewGrantRepository(self._conn)
        return self._review_grants

    @property
    def teacher_reviews(self):
        if self._teacher_reviews is None:
            from app.repositories.postgres_teacher_review import (
                PostgresTeacherReviewRepository,
            )
            self._teacher_reviews = PostgresTeacherReviewRepository(self._conn)
        return self._teacher_reviews


# ------------------------------------------------------------------
# Teacher provisioning: actor creation and uniqueness
# ------------------------------------------------------------------


def test_teacher_actor_creation_and_retrieval(connection):
    """A teacher actor can be created and retrieved by Supabase user_id."""
    user_id = uuid4()
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Integration Teacher",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    _save_actor(connection, teacher)

    uow = _Uow(connection)
    found = uow.actors.get_by_user_id(user_id)
    assert found is not None
    assert found.actor_id == teacher.actor_id
    assert found.actor_type is ActorType.TEACHER
    assert found.display_name == "Integration Teacher"
    assert found.status is ActorStatus.ACTIVE
    assert found.user_id == user_id


def test_teacher_user_id_uniqueness_prevents_duplicate_identity(connection):
    """The partial unique index prevents a second actor claiming the same Supabase user_id."""
    user_id = uuid4()
    teacher_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher A",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    teacher_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher B",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    _save_actor(connection, teacher_a)
    with pytest.raises(Exception):
        _save_actor(connection, teacher_b)


# ------------------------------------------------------------------
# Classroom management: create, list, get, update
# ------------------------------------------------------------------


def test_teacher_creates_classroom(connection):
    """A teacher can create a classroom and it is persisted."""
    user_id = uuid4()
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Classroom Owner",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    _save_actor(connection, teacher)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    classroom = service.create_classroom(
        teacher,
        name="Grade 9 Physics",
        grade_level="9",
        academic_year="2024-25",
    )

    assert classroom.classroom_id is not None
    assert classroom.owner_actor_id == teacher.actor_id
    assert classroom.name == "Grade 9 Physics"
    assert classroom.status == "active"

    # Verify persistence.
    fetched = uow.investigation.get_classroom_by_id(classroom.classroom_id)
    assert fetched is not None
    assert fetched.classroom_id == classroom.classroom_id
    assert fetched.owner_actor_id == teacher.actor_id


def test_teacher_lists_own_classrooms_only(connection):
    """A teacher only sees classrooms they own."""
    teacher_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher A",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    teacher_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher B",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher_a)
    _save_actor(connection, teacher_b)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    service.create_classroom(teacher_a, name="Class A", grade_level="9", academic_year="2024-25")
    service.create_classroom(teacher_b, name="Class B", grade_level="10", academic_year="2024-25")

    a_classrooms = service.list_classrooms(teacher_a)
    b_classrooms = service.list_classrooms(teacher_b)

    assert len(a_classrooms) == 1
    assert a_classrooms[0][0].name == "Class A"
    assert len(b_classrooms) == 1
    assert b_classrooms[0][0].name == "Class B"


def test_teacher_cannot_access_another_teachers_classroom(connection):
    """A teacher cannot get or update another teacher's classroom."""
    teacher_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher A",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    teacher_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher B",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher_a)
    _save_actor(connection, teacher_b)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    classroom = service.create_classroom(
        teacher_a, name="Private Class", grade_level="9", academic_year="2024-25"
    )

    # Teacher B tries to access Teacher A's classroom.
    with pytest.raises(PermissionDeniedError):
        service.get_classroom(teacher_b, classroom.classroom_id)

    with pytest.raises(PermissionDeniedError):
        service.update_classroom(
            teacher_b, classroom.classroom_id, name="Hacked Name"
        )


def test_teacher_updates_own_classroom(connection):
    """A teacher can update their own classroom details."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    classroom = service.create_classroom(
        teacher, name="Original Name", grade_level="9", academic_year="2024-25"
    )

    updated = service.update_classroom(
        teacher,
        classroom.classroom_id,
        name="Updated Name",
        grade_level="10",
        academic_year="2025-26",
        status="archived",
    )

    assert updated.name == "Updated Name"
    assert updated.grade_level == "10"
    assert updated.academic_year == "2025-26"
    assert updated.status == "archived"

    # Verify persistence.
    fetched = uow.investigation.get_classroom_by_id(classroom.classroom_id)
    assert fetched.name == "Updated Name"
    assert fetched.status == "archived"


# ------------------------------------------------------------------
# Investigation session: create, start, generate codes, revoke
# ------------------------------------------------------------------


def test_teacher_creates_session_and_groups(connection):
    """A teacher creates an investigation session with groups."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Session Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = InvestigationSessionApplicationService(uow)

    session, group_count = service.create_session(
        teacher,
        classroom_id=classroom_id,
        title="Simple Pendulum Investigation",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=None,
    )

    assert session.session_id is not None
    assert session.owner_actor_id == teacher.actor_id
    assert session.classroom_id == classroom_id
    assert session.status is InvestigationStatus.DRAFT
    assert group_count == 3  # Default groups when none specified

    # Verify groups were created.
    groups = uow.groups.list_by_session(session.session_id)
    assert len(groups) == 3
    assert all(g.status is GroupStatus.ACTIVE for g in groups)


def test_teacher_starts_session_and_generates_codes(connection):
    """A teacher starts a session and gets join code + group codes."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Session Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    # Need a session with one group. Create via service.
    uow = _Uow(connection)
    session_service = InvestigationSessionApplicationService(uow)
    session, _ = session_service.create_session(
        teacher,
        classroom_id=classroom_id,
        title="Pendulum Lab",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=["Group A"],
    )

    # Add a student member so start_session passes.
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student One",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, student)
    _insert_session_membership(connection, session.session_id, student.actor_id)

    groups = uow.groups.list_by_session(session.session_id)
    _insert_group_membership(
        connection, groups[0].group_id, session.session_id, student.actor_id
    )

    settings = get_settings()
    joined_session, join_code, group_codes = session_service.start_session(
        teacher, session.session_id, settings.JOIN_CODE_PEPPER
    )

    assert joined_session.status is InvestigationStatus.ACTIVE
    assert joined_session.started_at is not None
    assert join_code is not None
    assert len(join_code) == 6
    assert len(group_codes) == 1  # One per active group
    assert all(len(c) == 6 for c in group_codes.values())

    # Verify the join code digest is stored.
    fetched = uow.investigation.get_by_join_code_digest(
        hash_join_code(join_code, settings.JOIN_CODE_PEPPER)
    )
    assert fetched is not None
    assert fetched.session_id == session.session_id


def test_teacher_can_revoke_access_codes(connection):
    """A teacher can revoke all group access codes for a session."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Session Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    session_service = InvestigationSessionApplicationService(uow)
    session, _ = session_service.create_session(
        teacher,
        classroom_id=classroom_id,
        title="Pendulum Lab",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=["Group A"],
    )

    # Add a student member so start_session passes.
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student One",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, student)
    _insert_session_membership(connection, session.session_id, student.actor_id)

    groups = uow.groups.list_by_session(session.session_id)
    _insert_group_membership(
        connection, groups[0].group_id, session.session_id, student.actor_id
    )

    settings = get_settings()
    session_service.start_session(
        teacher, session.session_id, settings.JOIN_CODE_PEPPER
    )

    # Verify credentials exist before revocation.
    creds_before = uow.investigation.list_group_credentials(session.session_id)
    assert len(creds_before) == 1
    assert creds_before[0].revoked_at is None

    # Revoke.
    revoked = session_service.revoke_credentials(teacher, session.session_id)
    assert revoked == 1

    # Verify credentials are revoked.
    creds_after = uow.investigation.list_group_credentials(session.session_id)
    assert creds_after[0].revoked_at is not None


# ------------------------------------------------------------------
# Group management: create, list, membership
# ------------------------------------------------------------------


def test_teacher_creates_group_and_views_membership(connection):
    """A teacher creates a group and can view its membership."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Group Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    _insert_session(connection, uuid4(), teacher.actor_id)

    uow = _Uow(connection)
    group_service = ClassroomGroupApplicationService(uow)

    # Need a session id. Insert one and capture it.
    session_id = uuid4()
    _insert_session(connection, session_id, teacher.actor_id)

    # Add session membership for the teacher (owner).
    _insert_session_membership(
        connection, session_id, teacher.actor_id, role="owner", is_active=True
    )

    result = group_service.create_group(
        teacher,
        session_id,
        "Pendulum Group A",
        IdempotencyKey(
            actor_id=teacher.actor_id,
            operation="create_group",
            key="test-create-group-001",
        ),
    )

    assert result.replayed is False
    assert result.data["name"] == "Pendulum Group A"
    assert result.data["status"] == "active"
    assert "group_id" in result.data

    # List groups and verify membership view.
    groups = group_service.list_groups(teacher, session_id)
    assert len(groups) == 1
    assert groups[0]["name"] == "Pendulum Group A"
    assert groups[0]["status"] == "active"
    assert groups[0]["members"] == []


def test_student_cannot_create_group(connection):
    """A student cannot create a classroom group (teacher-only)."""
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, student)

    session_id = uuid4()
    _insert_session(connection, session_id, student.actor_id)

    uow = _Uow(connection)
    group_service = ClassroomGroupApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        group_service.create_group(
            student,
            session_id,
            "Unauthorized Group",
            IdempotencyKey(
                actor_id=student.actor_id,
                operation="create_group",
                key="test-student-group-001",
            ),
        )


# ------------------------------------------------------------------
# Classroom join code: rotate, student joins
# ------------------------------------------------------------------


def test_teacher_rotates_classroom_join_code(connection):
    """A teacher rotates the classroom join code and gets a raw code."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Classroom Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    uow = _Uow(connection)
    service = ClassroomMembershipApplicationService(uow)

    settings = get_settings()
    code, rotated_at = service.rotate_join_code(
        teacher, classroom_id, settings.JOIN_CODE_PEPPER
    )

    assert code is not None
    assert len(code) == 6
    assert rotated_at is not None

    # Verify the digest is stored.
    from app.services.classroom_membership_application import _classroom_digest
    digest = _classroom_digest(code, settings.JOIN_CODE_PEPPER)
    classroom = uow.memberships.get_classroom_by_join_digest(digest)
    assert classroom is not None
    assert classroom.classroom_id == classroom_id


def test_student_joins_classroom_with_code(connection):
    """A student joins a classroom using the teacher's join code."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Classroom Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Joining Student",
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

    # Student joins.
    result = service.join_classroom(student, code, settings.JOIN_CODE_PEPPER)

    assert result.classroom_id == classroom_id
    assert result.classroom_name is not None
    assert result.membership_id is not None
    assert result.reactivated is False

    # Verify membership persisted.
    membership = uow.memberships.get_membership(classroom_id, student.actor_id)
    assert membership is not None
    assert membership.status.value == "active"
    assert membership.actor_id == student.actor_id


def test_student_join_repeated_does_not_create_duplicate(connection):
    """Repeated joining with the same code does not create duplicate memberships."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Classroom Owner",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Repeat Joiner",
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

    # Second join returns the same membership (idempotent).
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


def test_student_join_with_invalid_code_rejected(connection):
    """An invalid classroom join code is rejected."""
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


def test_teacher_role_cannot_be_spoofed_by_student(connection):
    """A student cannot create a classroom (teacher-only operation)."""
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, student)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    with pytest.raises(PermissionDeniedError):
        service.create_classroom(
            student, name="Hacked Class", grade_level="9", academic_year="2024-25"
        )
