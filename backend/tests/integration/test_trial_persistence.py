"""Integration tests for physical trial persistence against real PostgreSQL.

These tests verify the complete backend chain for recording physical pendulum
trial observations:

    student actor -> linked experiment -> POST /api/v1/experiments/{id}/trials
    -> PostgreSQL experiments.trials -> retrieve experiment -> verify observation

Fixtures (session, group, membership, experiment, student actor) are inserted
directly into PostgreSQL. Tests never modify or delete existing data; unique
random identifiers are used so runs never collide with real accounts.

The service layer (PendulumExperimentService) is exercised directly, since the
HTTP endpoint requires a verified Supabase bearer token and Supabase signup is
currently rate-limited (no DEV_AUTH_TOKEN is configured). The service layer is
exactly what the HTTP endpoint calls, so this verifies the same authorization,
persistence, and business-rule logic.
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
from app.persistence.serializers import actor_to_record
from app.repositories.postgres import PostgresActorRepository
from app.services.pendulum_experiment import PendulumExperimentService
from app.scientific_engine.pendulum.experimental import calculate_trial_period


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


def _insert_session(conn, session_id, owner_actor_id):
    """Insert a classroom session fixture directly into PostgreSQL."""
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.classroom_sessions (
            session_id, owner_actor_id, join_code_hash, created_at,
            expires_at, status, title, experiment_key, experiment_version,
            access_mode, access_epoch
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (session_id) DO NOTHING
        """,
        (
            session_id,
            owner_actor_id,
            f"test-join-hash-{session_id}",
            now,
            now + timedelta(hours=1),
            "active",
            "Test Session",
            "simple-pendulum",
            "1.0.0",
            "student_devices",
            0,
        ),
    )


def _insert_session_membership(conn, session_id, actor_id, role="participant"):
    """Insert a session membership fixture directly into PostgreSQL."""
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.session_memberships (
            membership_id, session_id, actor_id, joined_at, role, is_active
        )
        VALUES (%s, %s, %s, %s, %s, TRUE)
        ON CONFLICT (session_id, actor_id) DO NOTHING
        """,
        (uuid4(), session_id, actor_id, now, role),
    )


def _insert_group(conn, group_id, session_id, name="Test Group"):
    """Insert a classroom group fixture directly into PostgreSQL."""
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


def _insert_group_membership(conn, group_id, session_id, actor_id, role="member"):
    """Insert a group membership fixture directly into PostgreSQL."""
    now = datetime.now(timezone.utc)
    conn.execute(
        """
        INSERT INTO public.group_memberships (
            membership_id, group_id, session_id, actor_id, joined_at, role, is_active
        )
        VALUES (%s, %s, %s, %s, %s, %s, TRUE)
        ON CONFLICT (group_id, actor_id) DO NOTHING
        """,
        (uuid4(), group_id, session_id, actor_id, now, role),
    )


def _insert_experiment(conn, experiment_id, group_id, session_id, title="Test Experiment"):
    """Insert a draft experiment fixture directly into PostgreSQL."""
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
    conn.execute(
        """
        INSERT INTO public.experiments (
            experiment_id, session_id, group_id, title, configuration,
            prediction, simulation, theory, trials, explanation, status,
            revision_number, created_at, updated_at
        )
        VALUES (%s, %s, %s, %s, %s, NULL, NULL, %s, '[]'::jsonb, NULL,
                'draft', 1, %s, %s)
        ON CONFLICT (experiment_id) DO NOTHING
        """,
        (
            experiment_id,
            session_id,
            group_id,
            title,
            Jsonb(configuration),
            Jsonb(theory),
            now,
            now,
        ),
    )


def _save_actor(conn, actor):
    """Persist an actor via the repository (parameterised SQL)."""
    repo = PostgresActorRepository(conn)
    repo.save(actor)


def _fetch_trials(conn, experiment_id):
    """Return the trials JSONB array for an experiment."""
    row = conn.execute(
        "SELECT trials FROM public.experiments WHERE experiment_id = %s",
        (experiment_id,),
    ).fetchone()
    return row[0] if row else None


class _Uow:
    """Minimal UnitOfWork stand-in exposing repositories + connection."""

    def __init__(self, conn):
        self._conn = conn
        self._actors = None

    @property
    def connection(self):
        return self._conn

    @property
    def actors(self):
        if self._actors is None:
            self._actors = PostgresActorRepository(self._conn)
        return self._actors

    @property
    def groups(self):
        from app.repositories.postgres_group import PostgresGroupRepository
        return PostgresGroupRepository(self._conn)

    @property
    def experiments(self):
        from app.repositories.postgres_experiment import PostgresExperimentRepository
        return PostgresExperimentRepository(self._conn)

    @property
    def experiment_revisions(self):
        from app.repositories.postgres_experiment_revision import PostgresExperimentRevisionRepository
        return PostgresExperimentRevisionRepository(self._conn)


## ------------------------------------------------------------------ ##
## Trial persistence tests                                            ##
## ------------------------------------------------------------------ ##

def test_trial_persisted_in_postgresql(connection):
    """A recorded physical trial is stored in experiments.trials."""
    student_user_id = uuid4()
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Persistence Test Student",
        status=ActorStatus.ACTIVE,
        user_id=student_user_id,
    )
    _save_actor(connection, student)

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()

    _insert_session(connection, session_id, student.actor_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(connection, experiment_id, group_id, session_id)

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)

    now = datetime.now(timezone.utc)
    experiment = service.add_trial(
        experiment_id,
        student,
        oscillations_count=20,
        measured_time_s=40.0,
        trial_number=1,
        observation_note=None,
        now=now,
    )

    # The in-memory experiment now contains the trial.
    trial = experiment.trials[0]
    assert trial.trial_number == 1
    assert trial.entered_length == 1.0
    assert trial.length_unit == "m"
    assert trial.entered_time == 40.0
    assert trial.time_unit == "s"
    assert trial.oscillations_count == 20
    assert trial.status is TrialStatus.VALID
    # Period derived from the real measurement: 40.0 s / 20 oscillations.
    assert trial.calculated_period_s == pytest.approx(2.0, abs=1e-9)

    # The trial is persisted in PostgreSQL experiments.trials.
    trials = _fetch_trials(connection, experiment_id)
    assert len(trials) == 1
    stored = trials[0]
    assert stored["trial_number"] == 1
    assert stored["entered_time"] == 40.0
    assert stored["oscillations_count"] == 20
    assert stored["calculated_period_s"] == pytest.approx(2.0, abs=1e-9)
    assert stored["status"] == "valid"


def test_trial_period_derivation_is_correct(connection):
    """The backend derives period from measured time / oscillation count."""
    student_user_id = uuid4()
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Period Derivation Student",
        status=ActorStatus.ACTIVE,
        user_id=student_user_id,
    )
    _save_actor(connection, student)

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()

    _insert_session(connection, session_id, student.actor_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(connection, experiment_id, group_id, session_id)

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)

    # 30 seconds for 10 oscillations -> period = 3.0 s.
    service.add_trial(
        experiment_id,
        student,
        oscillations_count=10,
        measured_time_s=30.0,
        trial_number=1,
        observation_note=None,
        now=datetime.now(timezone.utc),
    )
    stored = _fetch_trials(connection, experiment_id)[0]
    assert stored["calculated_period_s"] == pytest.approx(3.0, abs=1e-9)
    # Cross-check against the shared calculation function.
    assert stored["calculated_period_s"] == calculate_trial_period(30.0, 10)


def test_correct_experiment_association(connection):
    """Trials are stored against the correct experiment ID."""
    student_user_id = uuid4()
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Association Test Student",
        status=ActorStatus.ACTIVE,
        user_id=student_user_id,
    )
    _save_actor(connection, student)

    session_id = uuid4()
    group_id = uuid4()
    experiment_a = uuid4()
    experiment_b = uuid4()

    _insert_session(connection, session_id, student.actor_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(connection, experiment_a, group_id, session_id, "Experiment A")
    _insert_experiment(connection, experiment_b, group_id, session_id, "Experiment B")

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)
    now = datetime.now(timezone.utc)

    service.add_trial(experiment_a, student, oscillations_count=20,
                      measured_time_s=40.0, trial_number=1,
                      observation_note=None, now=now)
    service.add_trial(experiment_b, student, oscillations_count=20,
                      measured_time_s=50.0, trial_number=1,
                      observation_note=None, now=now)

    trials_a = _fetch_trials(connection, experiment_a)
    trials_b = _fetch_trials(connection, experiment_b)
    assert len(trials_a) == 1
    assert len(trials_b) == 1
    assert trials_a[0]["entered_time"] == 40.0
    assert trials_b[0]["entered_time"] == 50.0


def test_correct_student_group_authorization(connection):
    """A student cannot record a trial in another student's group experiment."""
    owner_user_id = uuid4()
    owner = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Owner Student",
        status=ActorStatus.ACTIVE,
        user_id=owner_user_id,
    )
    intruder_user_id = uuid4()
    intruder = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Intruder Student",
        status=ActorStatus.ACTIVE,
        user_id=intruder_user_id,
    )
    _save_actor(connection, owner)
    _save_actor(connection, intruder)

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()

    _insert_session(connection, session_id, owner.actor_id)
    _insert_session_membership(connection, session_id, owner.actor_id)
    _insert_group(connection, group_id, session_id)
    # Only the owner is a member of the group; the intruder is NOT.
    _insert_group_membership(connection, group_id, session_id, owner.actor_id)

    _insert_experiment(connection, experiment_id, group_id, session_id)

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)

    with pytest.raises(Exception) as exc_info:
        service.add_trial(
            experiment_id,
            intruder,
            oscillations_count=20,
            measured_time_s=40.0,
            trial_number=1,
            observation_note=None,
            now=datetime.now(timezone.utc),
        )

    # The intruder is not an active group member -> PermissionDeniedError.
    from app.core.domain_errors import PermissionDeniedError
    assert isinstance(exc_info.value, PermissionDeniedError)

    # No trial was persisted for the intruder.
    assert _fetch_trials(connection, experiment_id) == []


def test_duplicate_trial_prevention(connection):
    """Repeated submission of the same trial number is rejected (no duplicates)."""
    student_user_id = uuid4()
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Duplicate Test Student",
        status=ActorStatus.ACTIVE,
        user_id=student_user_id,
    )
    _save_actor(connection, student)

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()

    _insert_session(connection, session_id, student.actor_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(connection, experiment_id, group_id, session_id)

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)
    now = datetime.now(timezone.utc)

    service.add_trial(
        experiment_id, student, oscillations_count=20,
        measured_time_s=40.0, trial_number=1,
        observation_note=None, now=now,
    )
    assert len(_fetch_trials(connection, experiment_id)) == 1

    from app.core.domain_errors import ConflictError
    with pytest.raises(ConflictError):
        service.add_trial(
            experiment_id, student, oscillations_count=20,
            measured_time_s=40.0, trial_number=1,
            observation_note=None, now=now,
        )

    # Still exactly one trial — no duplicate was created.
    assert len(_fetch_trials(connection, experiment_id)) == 1


def test_failed_submission_does_not_mark_saved(connection):
    """A submission that raises an error does not persist a trial."""
    student_user_id = uuid4()
    student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Failure Test Student",
        status=ActorStatus.ACTIVE,
        user_id=student_user_id,
    )
    _save_actor(connection, student)

    session_id = uuid4()
    group_id = uuid4()
    experiment_id = uuid4()

    _insert_session(connection, session_id, student.actor_id)
    _insert_session_membership(connection, session_id, student.actor_id)
    _insert_group(connection, group_id, session_id)
    _insert_group_membership(connection, group_id, session_id, student.actor_id)
    _insert_experiment(connection, experiment_id, group_id, session_id)

    uow = _Uow(connection)
    service = PendulumExperimentService(uow)

    # Non-existent experiment -> NotFoundError, nothing persisted.
    from app.core.domain_errors import NotFoundError
    with pytest.raises(NotFoundError):
        service.add_trial(
            uuid4(), student, oscillations_count=20,
            measured_time_s=40.0, trial_number=1,
            observation_note=None,
            now=datetime.now(timezone.utc),
        )

    assert _fetch_trials(connection, experiment_id) == []


def test_existing_student_retrieved_via_user_id(connection):
    """get_by_user_id retrieves the existing actor linked to a Supabase UUID."""
    user_id = uuid4()
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Existing Student",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    _save_actor(connection, actor)

    uow = _Uow(connection)
    found = uow.actors.get_by_user_id(user_id)
    assert found is not None
    assert found.actor_id == actor.actor_id
    assert found.actor_type is ActorType.STUDENT
    assert found.display_name == "Existing Student"
    assert found.user_id == user_id


def test_user_id_uniqueness_prevents_duplicate_identity(connection):
    """The partial unique index prevents a second actor claiming the same user_id."""
    user_id = uuid4()
    actor_a = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student A",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    actor_b = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student B",
        status=ActorStatus.ACTIVE,
        user_id=user_id,
    )
    _save_actor(connection, actor_a)
    with pytest.raises(Exception):
        _save_actor(connection, actor_b)
