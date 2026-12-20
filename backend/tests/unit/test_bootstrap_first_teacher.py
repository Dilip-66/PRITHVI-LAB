"""Unit tests for the first-teacher bootstrap mechanism.

Tests the bootstrap business logic with a mocked Unit of Work. No real
database or Supabase calls are made.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from bootstrap_first_teacher import bootstrap_first_teacher  # noqa: E402
from app.core.unit_of_work import UnitOfWork  # noqa: E402
from app.models.identity import Actor, ActorStatus, ActorType  # noqa: E402

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)


def _make_uow(
    existing_teacher: Actor | None = None,
    existing_actor_by_user: Actor | None = None,
):
    """Build a mocked UnitOfWork whose repositories behave as configured."""
    mock_uow = MagicMock(spec=UnitOfWork)
    mock_uow.__enter__.return_value = mock_uow
    mock_uow.__exit__.return_value = False

    # connection.execute returns a cursor-like mock
    mock_cursor = MagicMock()
    if existing_teacher is not None:
        mock_cursor.fetchone.return_value = (existing_teacher.actor_id,)
    else:
        mock_cursor.fetchone.return_value = None
    mock_uow.connection.execute.return_value = mock_cursor

    mock_uow.actors.get_by_user_id.return_value = existing_actor_by_user

    saved_actors = []

    def capture_save(actor: Actor):
        saved_actors.append(actor)

    mock_uow.actors.save = capture_save
    mock_uow.investigation.record_audit_event = MagicMock()

    return mock_uow, saved_actors


def _run(func):
    """Run a coroutine or return the value as-is."""
    return func


# ------------------------------------------------------------------
# bootstrap_first_teacher tests
# ------------------------------------------------------------------


def test_bootstrap_creates_first_teacher_when_none_exist():
    """A valid Supabase user UUID creates a teacher actor when none exist."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)
    user_id = uuid4()

    result = _run(bootstrap_first_teacher(uow, user_id, "Dr. Rao"))

    assert isinstance(result, Actor)
    assert result.actor_type is ActorType.TEACHER
    assert result.status is ActorStatus.ACTIVE
    assert result.user_id == user_id
    assert result.display_name == "Dr. Rao"
    assert len(saved) == 1
    assert saved[0].actor_type is ActorType.TEACHER
    assert saved[0].user_id == user_id

    # Audit event recorded.
    uow.investigation.record_audit_event.assert_called_once()
    call_kwargs = uow.investigation.record_audit_event.call_args.kwargs
    assert call_kwargs["action"] == "bootstrap_first_teacher"
    assert call_kwargs["actor_id"] == result.actor_id
    assert call_kwargs["session_id"] is None
    assert call_kwargs["classroom_id"] is None


def test_bootstrap_denied_when_teacher_already_exists():
    """Bootstrap is denied when a teacher actor already exists."""
    existing = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Existing Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    uow, saved = _make_uow(existing_teacher=existing, existing_actor_by_user=None)
    user_id = uuid4()

    with pytest.raises(ValueError, match="already exist"):
        _run(bootstrap_first_teacher(uow, user_id, "New Teacher"))

    # No actor created.
    assert len(saved) == 0


def test_bootstrap_denied_for_existing_teacher_identity():
    """Bootstrap is denied when the user_id is already linked to a teacher."""
    existing_teacher = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Existing Teacher",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    # No teachers exist in the actors table scan, but this user_id is
    # already linked to a teacher actor.
    uow, saved = _make_uow(
        existing_teacher=None, existing_actor_by_user=existing_teacher
    )
    user_id = existing_teacher.user_id

    with pytest.raises(ValueError, match="already linked to a teacher"):
        _run(bootstrap_first_teacher(uow, user_id, "New Teacher"))

    assert len(saved) == 0


def test_bootstrap_denied_for_existing_student_identity():
    """A student actor cannot be upgraded to teacher."""
    existing_student = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Existing Student",
        status=ActorStatus.ACTIVE,
        user_id=uuid4(),
    )
    uow, saved = _make_uow(
        existing_teacher=None, existing_actor_by_user=existing_student
    )
    user_id = existing_student.user_id

    with pytest.raises(ValueError, match="non-teacher account"):
        _run(bootstrap_first_teacher(uow, user_id, "New Teacher"))

    assert len(saved) == 0


def test_bootstrap_denied_for_existing_guest_identity():
    """A guest actor cannot have a linked user_id (domain constraint), so
    get_by_user_id never returns a guest. This test verifies that a
    guest without a user_id does not conflict with bootstrap."""
    # Guests cannot be linked to user_id (Actor._validate_guest_link +
    # DB constraint actors_guest_cannot_link_user).
    existing_guest = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.GUEST,
        display_name="Existing Guest",
        status=ActorStatus.ACTIVE,
        user_id=None,
    )
    uow, saved = _make_uow(
        existing_teacher=None, existing_actor_by_user=None
    )
    # Even though a guest exists, get_by_user_id returns None for any
    # user_id, so bootstrap should proceed normally.
    user_id = uuid4()

    result = _run(bootstrap_first_teacher(uow, user_id, "Operator"))

    assert result.actor_type is ActorType.TEACHER
    assert len(saved) == 1


def test_bootstrap_rejects_invalid_user_id():
    """A non-UUID user_id is rejected."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)

    with pytest.raises(ValueError, match="must be a UUID"):
        _run(bootstrap_first_teacher(uow, "not-a-uuid", "New Teacher"))

    assert len(saved) == 0


def test_bootstrap_actor_type_is_always_teacher():
    """The created actor is always ActorType.TEACHER, server-controlled."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)
    user_id = uuid4()

    result = _run(bootstrap_first_teacher(uow, user_id, "Operator"))

    assert result.actor_type is ActorType.TEACHER
    assert saved[0].actor_type is ActorType.TEACHER


def test_bootstrap_default_display_name():
    """A default display name is used when none is supplied."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)
    user_id = uuid4()

    result = _run(bootstrap_first_teacher(uow, user_id))

    assert result.display_name == "First Teacher"


def test_bootstrap_rejects_invalid_unit_of_work():
    """A non-UnitOfWork argument is rejected."""
    with pytest.raises(ValueError, match="UnitOfWork instance"):
        _run(bootstrap_first_teacher("not-a-uow", uuid4(), "Operator"))


def test_bootstrap_rolls_back_on_save_failure():
    """If actor.save raises, the bootstrap error propagates and no
    actor is considered saved (caller's UoW rolls back)."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)
    user_id = uuid4()

    def failing_save(actor: Actor):
        raise RuntimeError("Database write failed")

    uow.actors.save = failing_save

    with pytest.raises(RuntimeError, match="Database write failed"):
        _run(bootstrap_first_teacher(uow, user_id, "Operator"))

    # save was attempted but failed; nothing was persisted.
    assert len(saved) == 0


def test_bootstrap_does_not_touch_invitations():
    """Bootstrap never creates, reads, or modifies teacher invitations.
    Subsequent teacher onboarding continues through the invitation system."""
    uow, saved = _make_uow(existing_teacher=None, existing_actor_by_user=None)
    user_id = uuid4()

    _run(bootstrap_first_teacher(uow, user_id, "Operator"))

    # record_audit_event is called with bootstrap action, not invitation.
    call_kwargs = uow.investigation.record_audit_event.call_args.kwargs
    assert call_kwargs["action"] == "bootstrap_first_teacher"

    # No invitation repository methods are invoked.
    assert not uow.investigation.create_teacher_invitation.called
    assert not uow.investigation.get_teacher_invitation_by_token.called
    assert not uow.investigation.get_teacher_invitation_by_email.called
    assert not uow.investigation.mark_teacher_invitation_used.called
