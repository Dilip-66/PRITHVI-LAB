"""Tests for classroom session request schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.classroom import ClassroomSessionCreateRequest


def test_default_duration_is_240_minutes():
    request = ClassroomSessionCreateRequest()
    assert request.duration_minutes == 240


@pytest.mark.parametrize("duration", [15, 240, 1440])
def test_valid_duration(duration):
    request = ClassroomSessionCreateRequest(duration_minutes=duration)
    assert request.duration_minutes == duration


@pytest.mark.parametrize(
    "duration", [14, 1441, True, False, 240.5, "240", None]
)
def test_invalid_duration_is_rejected(duration):
    with pytest.raises(ValidationError):
        ClassroomSessionCreateRequest(duration_minutes=duration)


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        ClassroomSessionCreateRequest(
            duration_minutes=240,
            owner_actor_id="00000000-0000-0000-0000-000000000000",
        )
