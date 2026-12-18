from dataclasses import FrozenInstanceError
from uuid import UUID, uuid4

import pytest

from app.models.identity import Actor, ActorStatus, ActorType


def test_teacher_actor_creation():
    actor_id = uuid4()
    user_id = uuid4()

    actor = Actor(
        actor_id=actor_id,
        actor_type=ActorType.TEACHER,
        display_name="Ada Lovelace",
        user_id=user_id,
    )

    assert actor.actor_id == actor_id
    assert actor.actor_type is ActorType.TEACHER
    assert actor.display_name == "Ada Lovelace"
    assert actor.user_id == user_id


def test_student_actor_creation():
    actor_id = uuid4()

    actor = Actor(
        actor_id=actor_id,
        actor_type=ActorType.STUDENT,
        display_name="Grace Hopper",
    )

    assert actor.actor_id == actor_id
    assert actor.actor_type is ActorType.STUDENT
    assert actor.display_name == "Grace Hopper"
    assert actor.user_id is None


def test_guest_actor_creation():
    actor_id = uuid4()

    actor = Actor(
        actor_id=actor_id,
        actor_type=ActorType.GUEST,
        display_name="Guest 42",
    )

    assert actor.actor_id == actor_id
    assert actor.actor_type is ActorType.GUEST
    assert actor.display_name == "Guest 42"
    assert actor.user_id is None


def test_default_status_is_active():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
    )

    assert actor.status is ActorStatus.ACTIVE


def test_suspended_status_is_preserved():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
        status=ActorStatus.SUSPENDED,
    )

    assert actor.status is ActorStatus.SUSPENDED


def test_deactivated_status_is_preserved():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
        status=ActorStatus.DEACTIVATED,
    )

    assert actor.status is ActorStatus.DEACTIVATED


@pytest.mark.parametrize(
    "value",
    [None, "not-a-uuid", "123e4567e89b12d3a456426614174000", 123, True],
)
def test_invalid_actor_id_is_rejected(value):
    with pytest.raises(ValueError, match="actor_id"):
        Actor(
            actor_id=value,
            actor_type=ActorType.STUDENT,
            display_name="Student",
        )


@pytest.mark.parametrize(
    "value",
    [None, "invalid", "Teacher", 123, True, object()],
)
def test_invalid_actor_type_is_rejected(value):
    with pytest.raises(ValueError, match="actor_type"):
        Actor(
            actor_id=uuid4(),
            actor_type=value,
            display_name="Student",
        )


@pytest.mark.parametrize(
    "value",
    [None, "invalid", "ACTIVE", 123, True, object()],
)
def test_invalid_status_is_rejected(value):
    with pytest.raises(ValueError, match="status"):
        Actor(
            actor_id=uuid4(),
            actor_type=ActorType.STUDENT,
            display_name="Student",
            status=value,
        )


@pytest.mark.parametrize(
    "value",
    ["", "   ", "\t\n", None, 123, True],
)
def test_empty_or_invalid_display_name_is_rejected(value):
    with pytest.raises(ValueError, match="display_name"):
        Actor(
            actor_id=uuid4(),
            actor_type=ActorType.STUDENT,
            display_name=value,
        )


@pytest.mark.parametrize(
    "value",
    ["not-a-uuid", "123e4567e89b12d3a456426614174000", 123, True, object()],
)
def test_invalid_user_id_is_rejected(value):
    with pytest.raises(ValueError, match="user_id"):
        Actor(
            actor_id=uuid4(),
            actor_type=ActorType.STUDENT,
            display_name="Student",
            user_id=value,
        )


def test_guest_cannot_be_linked_to_a_user_account():
    with pytest.raises(ValueError, match="Guest actors"):
        Actor(
            actor_id=uuid4(),
            actor_type=ActorType.GUEST,
            display_name="Guest 7",
            user_id=uuid4(),
        )


def test_display_name_is_normalized():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="  Grace Hopper  ",
    )

    assert actor.display_name == "Grace Hopper"


def test_string_enum_values_are_coerced():
    actor = Actor(
        actor_id=uuid4(),
        actor_type="teacher",
        display_name="Teacher",
        status="suspended",
    )

    assert actor.actor_type is ActorType.TEACHER
    assert actor.status is ActorStatus.SUSPENDED


def test_actor_is_immutable():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Student",
    )

    with pytest.raises(FrozenInstanceError):
        actor.display_name = "Changed"

    with pytest.raises(FrozenInstanceError):
        actor.status = ActorStatus.DEACTIVATED


def test_actor_id_is_a_uuid():
    actor = Actor(
        actor_id=uuid4(),
        actor_type=ActorType.TEACHER,
        display_name="Teacher",
    )

    assert isinstance(actor.actor_id, UUID)
