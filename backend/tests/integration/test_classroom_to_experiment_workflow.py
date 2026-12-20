"""Integration tests for the complete classroom-to-experiment workflow.

These tests verify the cross-system connections between:

    Teacher → Classroom → Student Membership → Investigation Session
    → Groups → Group Memberships → Experiment → Prediction/Trials/Explanation
    → Submission → Teacher Review → Student Progress/History

Fixtures are inserted directly into PostgreSQL using unique random
identifiers. Tests never modify or delete existing data.
"""

from datetime import datetime, timedelta, timezone
from psycopg.types.json import Jsonb
from uuid import uuid4

import pytest

from app.core.config import get_settings
from app.core.database import Database
from app.models.experiment import (
    ExperimentStatus,
    PendulumConfiguration,
    TheoryProvenance,
    TrialStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import InvestigationAccessMode, InvestigationStatus
from app.persistence.serializers import actor_to_record
from app.repositories.postgres import PostgresActorRepository
from app.services.classroom_application import ClassroomApplicationService
from app.services.classroom_membership_application import (
    ClassroomMembershipApplicationService,
)
from app.services.investigation_session_application import (
    InvestigationSessionApplicationService,
)
from app.services.pendulum_experiment import PendulumExperimentService
from app.services.teacher_review_application import TeacherReviewApplicationService
from app.core.domain_errors import NotFoundError, PermissionDeniedError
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
        (classroom_id, owner_actor_id, name, "9", "2024-25", "active", now, now),
    )


def _insert_session(
    conn, session_id, owner_actor_id, classroom_id, status="active",
    title="Test Session", experiment_key="simple-pendulum",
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
            title,
            experiment_key,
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


def _insert_group(conn, group_id, session_id, name="Test Group"):
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.classroom_groups (
            group_id, session_id, name, created_at, status
        )
        VALUES (%s, %s, %s, %s, 'active')
        ON CONFLICT (group_id) DO NOTHING
        """,
        (group_id, session_id, name, now),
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


def _insert_experiment(
    conn, experiment_id, group_id, session_id, title="Test Experiment",
    status="draft", trials=None,
):
    now = datetime.now(timezone.utc)
    configuration = {
        "length_m": 1.0,
        "gravity_m_s2": 9.81,
        "release_angle_deg": 10.0,
    }
    theory = {
        "configuration": configuration,
        "theoretical_period_s": 2.0061,
        "model_name": "simple-pendulum",
        "model_version": "1.0",
        "created_at": now.isoformat(),
        "assumptions": [],
    }
    trials_json = trials if trials is not None else "[]"
    conn.execute(
        """
        INSERT INTO public.experiments (
            experiment_id, session_id, group_id, title, configuration,
            prediction, simulation, theory, trials, explanation, status,
            revision_number, created_at, updated_at
        )
        VALUES (%s, %s, %s, %s, %s, NULL, NULL, %s, %s, NULL,
                %s, 1, %s, %s)
        ON CONFLICT (experiment_id) DO NOTHING
        """,
        (
            experiment_id,
            session_id,
            group_id,
            title,
            Jsonb(configuration),
            Jsonb(theory),
            trials_json,
            status,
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
        self._experiments = None
        self._experiment_revisions = None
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

    @property
    def experiments(self):
        if self._experiments is None:
            from app.repositories.postgres_experiment import (
                PostgresExperimentRepository,
            )
            self._experiments = PostgresExperimentRepository(self._conn)
        return self._experiments

    @property
    def experiment_revisions(self):
        if self._experiment_revisions is None:
            from app.repositories.postgres_experiment_revision import (
                PostgresExperimentRevisionRepository,
            )
            self._experiment_revisions = PostgresExperimentRevisionRepository(
                self._conn
            )
        return self._experiment_revisions


def _insert_teacher_review_grant(
    conn, grant_id, teacher_actor_id, session_id,
    experiment_id=None,
):
    """Insert a teacher review grant directly into PostgreSQL."""
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.teacher_review_grants (
            grant_id, teacher_actor_id, session_id, granted_at,
            experiment_id, revoked_at
        )
        VALUES (%s, %s, %s, %s, %s, NULL)
        ON CONFLICT (grant_id) DO NOTHING
        """,
        (
            grant_id,
            teacher_actor_id,
            session_id,
            now,
            experiment_id,
        ),
    )


def _insert_teacher_review(
    conn, review_id, experiment_id, reviewer_actor_id,
    decision="accepted", feedback="Good work.",
):
    """Insert a teacher review record directly into PostgreSQL."""
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.teacher_reviews (
            review_id, experiment_id, reviewer_actor_id, decision,
            feedback, created_at, reviewed_revision_number
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (review_id) DO NOTHING
        """,
        (
            review_id,
            experiment_id,
            reviewer_actor_id,
            decision,
            feedback,
            now,
            1,
        ),
    )


# ------------------------------------------------------------------
# Teacher → Classroom → Investigation linkage
# ------------------------------------------------------------------


def test_teacher_creates_classroom_and_investigation_linked_to_it(connection):
    """A teacher creates a classroom, then creates an investigation
    linked to that classroom. The investigation is discoverable
    through the classroom's investigation list."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Workflow Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Workflow Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student)

    uow = _Uow(connection)

    # Teacher creates the classroom via the service.
    classroom_service = ClassroomApplicationService(uow)
    classroom = classroom_service.create_classroom(
        teacher, name="Grade 9 Physics", grade_level="9", academic_year="2024-25"
    )
    classroom_id = classroom.classroom_id

    # Teacher creates an investigation linked to the classroom.
    session_service = InvestigationSessionApplicationService(uow)
    session, group_count = session_service.create_session(
        teacher,
        classroom_id=classroom_id,
        title="Simple Pendulum — Unit 4 Practical",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=None,  # Auto-creates 3 default groups
    )

    assert session.classroom_id == classroom_id
    assert session.owner_actor_id == teacher.actor_id
    assert session.status is InvestigationStatus.DRAFT
    assert group_count == 3

    # The investigation appears in the classroom's session list.
    sessions = uow.investigation.list_sessions_by_classroom(classroom_id)
    assert len(sessions) == 1
    assert sessions[0].session_id == session.session_id
    assert sessions[0].title == "Simple Pendulum — Unit 4 Practical"


def test_investigation_belongs_to_correct_teacher(connection):
    """An investigation created in a classroom belongs to the
    classroom's owning teacher. Another teacher cannot access it."""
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

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher_a.actor_id)

    uow = _Uow(connection)
    session_service = InvestigationSessionApplicationService(uow)

    # Teacher A creates the investigation.
    session, _ = session_service.create_session(
        teacher_a,
        classroom_id=classroom_id,
        title="Teacher A's Investigation",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=None,
    )

    # Teacher B cannot access Teacher A's investigation.
    from app.services.investigation_support import require_owned_session
    with pytest.raises(PermissionDeniedError):
        require_owned_session(uow, session.session_id, teacher_b)


# ------------------------------------------------------------------
# Student → Classroom Membership → Assignment visibility
# ------------------------------------------------------------------


def test_student_sees_classroom_investigation_after_joining(connection):
    """After a student joins a classroom with a code, they can see
    the investigation sessions assigned to that classroom."""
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

    # Teacher rotates a join code.
    uow = _Uow(connection)
    membership_service = ClassroomMembershipApplicationService(uow)
    settings = get_settings()
    code, _ = membership_service.rotate_join_code(
        teacher, classroom_id, settings.JOIN_CODE_PEPPER
    )

    # Student joins with the code.
    join_result = membership_service.join_classroom(
        student, code, settings.JOIN_CODE_PEPPER
    )
    assert join_result.classroom_id == classroom_id
    assert join_result.reactivated is False

    # Teacher creates an investigation in the classroom.
    session_service = InvestigationSessionApplicationService(uow)
    session, _ = session_service.create_session(
        teacher,
        classroom_id=classroom_id,
        title="Pendulum Investigation",
        access_mode="student_devices",
        experiment_key="simple-pendulum",
        experiment_version="1.0.0",
        groups=None,
    )

    # The student can see sessions in their classroom.
    student_sessions = uow.investigation.list_sessions_by_classroom(classroom_id)
    assert len(student_sessions) == 1
    assert student_sessions[0].session_id == session.session_id

    # Verify the membership is what the student portal would see.
    student_classrooms = membership_service.list_student_classrooms(student)
    assert len(student_classrooms) == 1
    assert student_classrooms[0]["classroom_id"] == str(classroom_id)
    assert student_classrooms[0]["name"] is not None


# ------------------------------------------------------------------
# Experiment → Prediction → Trials → Explanation → Submission → Review
# ------------------------------------------------------------------


def test_complete_experiment_evidence_flow(connection):
    """A student records prediction, trials, explanation, submits,
    and a teacher reviews. All evidence persists correctly."""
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

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()
    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    _insert_session(connection, session_id, teacher.actor_id, classroom_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(
        connection, experiment_id, group_id, session_id, "Pendulum Experiment"
    )

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)
    now = datetime.now(timezone.utc)

    # 1. Student records prediction.
    experiment = service.save_prediction(
        experiment_id,
        student,
        predicted_period_s=2.0,
        explanation="I think the period is 2.0 seconds.",
        confidence=0.8,
        now=now,
    )
    assert experiment.prediction is not None
    assert experiment.prediction.predicted_period_s == 2.0
    assert experiment.status is ExperimentStatus.IN_PROGRESS

    # 2. Student records physical trials.
    experiment = service.add_trial(
        experiment_id,
        student,
        oscillations_count=20,
        measured_time_s=40.0,
        trial_number=1,
        observation_note=None,
        now=now,
    )
    assert len(experiment.trials) == 1
    assert experiment.trials[0].calculated_period_s == pytest.approx(2.0, abs=1e-9)

    # 3. Student records explanation.
    experiment = service.save_explanation(
        experiment_id,
        student,
        explanation="The measured period differs from theory due to air resistance.",
        now=now,
    )
    assert experiment.explanation is not None
    assert "air resistance" in experiment.explanation

    # 4. Student submits.
    experiment = service.submit_experiment(
        experiment_id, student, reason="Ready for review", now=now
    )
    assert experiment.status is ExperimentStatus.SUBMITTED

    # Verify persistence.
    fetched = uow.experiments.get_by_id(experiment_id)
    assert fetched.status is ExperimentStatus.SUBMITTED
    assert fetched.prediction is not None
    assert fetched.explanation is not None
    assert len(fetched.trials) == 1


def test_teacher_reviews_submission_and_student_sees_result(connection):
    """A teacher reviews a submitted experiment, and the review
    decision is persisted and visible."""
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

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()
    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    _insert_session(connection, session_id, teacher.actor_id, classroom_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(
        connection, experiment_id, group_id, session_id,
        title="Submitted Experiment", status="submitted",
    )

    uow = _Uow(connection)
    review_service = TeacherReviewApplicationService(uow)

    # Teacher grants themselves review permission for this session.
    from app.models.classroom import TeacherReviewGrant
    uow.review_grants.add_review_grant(
        TeacherReviewGrant(
            grant_id=uuid4(),
            teacher_actor_id=teacher.actor_id,
            session_id=session_id,
            granted_at=datetime.now(timezone.utc),
            experiment_id=None,
            revoked_at=None,
        )
    )

    # Teacher records a review decision.
    result = review_service.record_decision(
        teacher,
        experiment_id,
        decision="accepted",
        feedback="Excellent work. The measurements are careful and the explanation is thorough.",
        expected_revision_number=1,
    )

    assert result["decision"] == "accepted"
    assert result["reviewed_revision_number"] == 1
    assert result["attempt_status"] == "reviewed"

    # Verify persistence.
    reviews = uow.teacher_reviews.list_by_experiment(experiment_id)
    assert len(reviews) == 1
    assert reviews[0].decision.value == "accepted"
    assert reviews[0].feedback == (
        "Excellent work. The measurements are careful and the explanation is thorough."
    )

    # Experiment status updated to reviewed.
    fetched = uow.experiments.get_by_id(experiment_id)
    assert fetched.status is ExperimentStatus.REVIEWED


# ------------------------------------------------------------------
# Teacher → Classroom Progress Report
# ------------------------------------------------------------------


def test_teacher_sees_classroom_progress_report(connection):
    """A teacher can see a progress report for their classroom
    with real data from investigations, groups, and experiments."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student A",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    student_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student B",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)
    _save_actor(connection, student_a)
    _save_actor(connection, student_b)

    classroom_id = uuid4()
    _insert_classroom(connection, classroom_id, teacher.actor_id)

    # Create an investigation session in the classroom.
    session_id = uuid4()
    _insert_session(connection, session_id, teacher.actor_id, classroom_id=classroom_id)

    # Create groups and experiments with varying statuses.
    group_a_id = uuid4()
    group_b_id = uuid4()
    _insert_group(connection, group_a_id, session_id, "Group A")
    _insert_group(connection, group_b_id, session_id, "Group B")

    _insert_group_membership(connection, group_a_id, session_id, student_a.actor_id)
    _insert_group_membership(connection, group_b_id, session_id, student_b.actor_id)

    exp_a_id = uuid4()
    exp_b_id = uuid4()
    _insert_experiment(
        connection, exp_a_id, group_a_id, session_id,
        "Group A Experiment", status="reviewed",
    )
    _insert_experiment(
        connection, exp_b_id, group_b_id, session_id,
        "Group B Experiment", status="submitted",
    )

    # Grant teacher review permission directly in the DB (required by DB trigger).
    _insert_teacher_review_grant(
        connection, uuid4(), teacher.actor_id, session_id, experiment_id=None
    )

    # Insert a teacher review for Group A's experiment so it counts as accepted.
    _insert_teacher_review(
        connection, uuid4(), exp_a_id, teacher.actor_id,
        decision="accepted", feedback="Great work!",
    )

    uow = _Uow(connection)
    review_service = TeacherReviewApplicationService(uow)

    # Get session results.
    results = review_service.session_results(teacher, session_id)

    assert results["session_id"] == session_id
    assert results["total_groups"] == 2
    assert results["submitted_groups"] == 2  # Both submitted/reviewed
    assert results["accepted_groups"] == 1  # Group A reviewed + accepted
    assert results["rejected_groups"] == 0
    assert results["pending_reviews"] == 1  # Group B submitted, not reviewed

    # Verify group-level detail.
    group_rows = {g["group_id"]: g for g in results["groups"]}
    assert group_a_id in group_rows
    assert group_b_id in group_rows


def test_student_cannot_access_another_teachers_investigation(connection):
    """A student from Classroom A cannot see investigations
    from Classroom B (different teacher)."""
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
    student_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student A",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher_a)
    _save_actor(connection, teacher_b)
    _save_actor(connection, student_a)

    classroom_a_id = uuid4()
    classroom_b_id = uuid4()
    _insert_classroom(connection, classroom_a_id, teacher_a.actor_id)
    _insert_classroom(connection, classroom_b_id, teacher_b.actor_id)

    # Student A joins Classroom A only.
    uow = _Uow(connection)
    membership_service = ClassroomMembershipApplicationService(uow)
    settings = get_settings()
    code_a, _ = membership_service.rotate_join_code(
        teacher_a, classroom_a_id, settings.JOIN_CODE_PEPPER
    )
    membership_service.join_classroom(student_a, code_a, settings.JOIN_CODE_PEPPER)

    # Teacher B creates an investigation in Classroom B.
    session_b_id = uuid4()
    _insert_session(
        connection, session_b_id, teacher_b.actor_id, classroom_id=classroom_b_id
    )

    # Student A cannot see Classroom B's investigations.
    student_b_classrooms = membership_service.list_student_classrooms(student_a)
    assert len(student_b_classrooms) == 1
    assert student_b_classrooms[0]["classroom_id"] == str(classroom_a_id)

    # Session B is not in Classroom A's list.
    classroom_a_sessions = uow.investigation.list_sessions_by_classroom(classroom_a_id)
    assert len(classroom_a_sessions) == 0


# ------------------------------------------------------------------
# Authorization: unauthorized access rejected
# ------------------------------------------------------------------


def test_student_cannot_create_classroom(connection):
    """A student cannot create a classroom (teacher-only)."""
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


def test_invalid_join_code_rejected(connection):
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


# ------------------------------------------------------------------
# Transaction rollback on failure
# ------------------------------------------------------------------


def test_classroom_creation_rolls_back_on_failure(connection):
    """If classroom creation fails, nothing is persisted."""
    teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    _save_actor(connection, teacher)

    uow = _Uow(connection)
    service = ClassroomApplicationService(uow)

    # Create a valid classroom first to confirm the service works.
    classroom = service.create_classroom(
        teacher, name="Valid Class", grade_level="9", academic_year="2024-25"
    )
    assert classroom is not None

    # Count classrooms before.
    count_before = connection.execute(
        "SELECT count(*) FROM public.classrooms"
    ).fetchone()[0]

    # Attempt to create with invalid data (empty name should fail
    # at the model level).
    try:
        service.create_classroom(
            teacher, name="", grade_level="9", academic_year="2024-25"
        )
    except (ValueError, PermissionDeniedError):
        pass

    # Count unchanged.
    count_after = connection.execute(
        "SELECT count(*) FROM public.classrooms"
    ).fetchone()[0]
    assert count_after == count_before
