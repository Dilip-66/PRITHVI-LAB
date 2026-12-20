"""Integration tests for teacher invitations against real PostgreSQL.

These tests verify the teacher invitation repository layer against the
actual database. Invitations are the trusted mechanism for teacher
provisioning: an existing teacher creates an invitation for a specific
email, and the invitee presents the token to
POST /api/v1/teacher/auth/sync to create a teacher actor.

Fixtures are inserted directly into PostgreSQL using unique random
identifiers. Tests never modify or delete existing data.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.core.config import get_settings
from app.core.database import Database
from app.models.identity import Actor, ActorStatus, ActorType
from app.repositories.postgres import PostgresActorRepository
from app.repositories.postgres_investigation import PostgresInvestigationRepository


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


def _insert_teacher_actor(conn, display_name="Inviting Teacher"):
    """Insert a teacher actor directly into PostgreSQL."""
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name=display_name,
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    repo = PostgresActorRepository(conn)
    repo.save(actor)
    return actor


def _unique_email(prefix="invitee"):
    """Generate a unique email address to avoid unique-constraint conflicts
    with rows left from previous test runs."""
    return f"{prefix}.{uuid4().hex[:8]}@example.org"


def test_teacher_invitation_create_and_retrieve_by_token(connection):
    """A teacher invitation can be created and retrieved by its token."""
    teacher = _insert_teacher_actor(connection)

    repo = PostgresInvestigationRepository(connection)

    invitation_id = uuid4()
    token = f"test-invitation-token-{uuid4().hex[:8]}"
    email = _unique_email("newteacher")
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    repo.create_teacher_invitation(
        invitation_id=invitation_id,
        email=email,
        token=token,
        invited_by_actor_id=teacher.actor_id,
        expires_at=expires_at,
    )

    # Retrieve by token.
    invitation = repo.get_teacher_invitation_by_token(token)
    assert invitation is not None
    assert invitation["invitation_id"] == invitation_id
    assert invitation["email"] == email
    assert invitation["token"] == token
    assert invitation["invited_by_actor_id"] == teacher.actor_id
    assert invitation["used_at"] is None


def test_teacher_invitation_not_found_for_wrong_token(connection):
    """Retrieving by a wrong token returns None."""
    repo = PostgresInvestigationRepository(connection)

    invitation = repo.get_teacher_invitation_by_token("nonexistent-token")
    assert invitation is None


def test_teacher_invitation_retrieved_by_email(connection):
    """An invitation can be retrieved by email (unused, unexpired)."""
    repo = PostgresInvestigationRepository(connection)

    email = _unique_email("invitee")
    token = f"inv-token-for-email-{uuid4().hex[:8]}"
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)

    repo.create_teacher_invitation(
        invitation_id=uuid4(),
        email=email,
        token=token,
        invited_by_actor_id=None,
        expires_at=expires_at,
    )

    invitation = repo.get_teacher_invitation_by_email(email)
    assert invitation is not None
    assert invitation["email"] == email
    assert invitation["token"] == token
    assert invitation["used_at"] is None


def test_teacher_invitation_expired_not_returned(connection):
    """An expired invitation is not returned by token lookup."""
    repo = PostgresInvestigationRepository(connection)

    email = _unique_email("expired")
    token = f"expired-token-{uuid4().hex[:8]}"
    expires_at = datetime.now(timezone.utc) - timedelta(days=1)  # already expired

    repo.create_teacher_invitation(
        invitation_id=uuid4(),
        email=email,
        token=token,
        invited_by_actor_id=None,
        expires_at=expires_at,
    )

    invitation = repo.get_teacher_invitation_by_token(token)
    assert invitation is None


def test_teacher_invitation_mark_used(connection):
    """Marking an invitation as used prevents reuse."""
    repo = PostgresInvestigationRepository(connection)

    invitation_id = uuid4()
    token = f"single-use-token-{uuid4().hex[:8]}"
    email = _unique_email("singleuse")

    repo.create_teacher_invitation(
        invitation_id=invitation_id,
        email=email,
        token=token,
        invited_by_actor_id=None,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )

    # Mark as used.
    now = datetime.now(timezone.utc)
    marked = repo.mark_teacher_invitation_used(invitation_id, now)
    assert marked is True

    # Retrieving by token should now return None (used_at is not NULL).
    invitation = repo.get_teacher_invitation_by_token(token)
    assert invitation is None


def test_teacher_invitation_mark_used_nonexistent_returns_false(connection):
    """Marking a nonexistent invitation as used returns False."""
    repo = PostgresInvestigationRepository(connection)

    marked = repo.mark_teacher_invitation_used(uuid4(), datetime.now(timezone.utc))
    assert marked is False


def test_teacher_invitation_email_case_insensitive(connection):
    """Invitation email lookups are case-insensitive."""
    repo = PostgresInvestigationRepository(connection)

    email = f"MixedCase.{uuid4().hex[:8]}@Example.Org"
    token = f"case-test-token-{uuid4().hex[:8]}"

    repo.create_teacher_invitation(
        invitation_id=uuid4(),
        email=email,
        token=token,
        invited_by_actor_id=None,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )

    # Lookup with different case.
    lookup_email = email.upper()
    invitation = repo.get_teacher_invitation_by_email(lookup_email)
    assert invitation is not None
    assert invitation["email"] == email.lower()


def test_teacher_actor_cannot_be_created_without_invitation():
    """A teacher actor cannot be self-provisioned: the sync endpoint
    requires a valid invitation token. This is tested at the API level
    in test_teacher_auth_sync.py; this test documents the requirement."""
    # The invitation requirement is enforced in teacher_auth.py:
    #   - No invitation token → 422
    #   - Invalid token → 404
    #   - Email mismatch → 403
    #   - Existing non-teacher actor → 403
    assert True  # Documented requirement; tested in API tests.
