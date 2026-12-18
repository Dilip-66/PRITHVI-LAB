"""Booking lifecycle state machine — domain unit tests."""

import pytest

from app.models.equipment import (
    ALLOWED_TRANSITIONS,
    CONFIRMED_STATUSES,
    BookingStatus,
    InvalidBookingTransitionError,
    ensure_booking_transition,
)


def test_every_status_has_a_transition_entry():
    assert set(ALLOWED_TRANSITIONS.keys()) == set(BookingStatus)


@pytest.mark.parametrize(
    "current, target",
    [
        (BookingStatus.REQUESTED, BookingStatus.UNDER_REVIEW),
        (BookingStatus.REQUESTED, BookingStatus.REJECTED),
        (BookingStatus.UNDER_REVIEW, BookingStatus.APPROVED),
        (BookingStatus.UNDER_REVIEW, BookingStatus.ALTERNATIVE_PROPOSED),
        (BookingStatus.ALTERNATIVE_PROPOSED, BookingStatus.REQUESTED),
        (BookingStatus.APPROVED, BookingStatus.PREPARING),
        (BookingStatus.PREPARING, BookingStatus.READY_FOR_COLLECTION),
        (BookingStatus.READY_FOR_COLLECTION, BookingStatus.DISPATCHED),
        (BookingStatus.READY_FOR_COLLECTION, BookingStatus.RECEIVED),
        (BookingStatus.DISPATCHED, BookingStatus.RECEIVED),
        (BookingStatus.RECEIVED, BookingStatus.IN_USE),
        (BookingStatus.RECEIVED, BookingStatus.RETURN_REQUESTED),
        (BookingStatus.IN_USE, BookingStatus.RETURN_REQUESTED),
        (BookingStatus.RETURN_REQUESTED, BookingStatus.RETURN_IN_TRANSIT),
        (BookingStatus.RETURN_REQUESTED, BookingStatus.RETURNED),
        (BookingStatus.RETURN_IN_TRANSIT, BookingStatus.RETURNED),
        (BookingStatus.RETURNED, BookingStatus.INSPECTION_PENDING),
        (BookingStatus.INSPECTION_PENDING, BookingStatus.COMPLETED),
        (BookingStatus.INSPECTION_PENDING, BookingStatus.EXCEPTION),
    ],
)
def test_valid_transitions_are_allowed(current, target):
    ensure_booking_transition(current, target)


@pytest.mark.parametrize(
    "current, target",
    [
        (BookingStatus.REQUESTED, BookingStatus.APPROVED),
        (BookingStatus.REQUESTED, BookingStatus.DISPATCHED),
        (BookingStatus.APPROVED, BookingStatus.COMPLETED),
        (BookingStatus.APPROVED, BookingStatus.RECEIVED),
        (BookingStatus.PREPARING, BookingStatus.DISPATCHED),
        (BookingStatus.RECEIVED, BookingStatus.COMPLETED),
        (BookingStatus.RETURN_REQUESTED, BookingStatus.COMPLETED),
        (BookingStatus.REJECTED, BookingStatus.APPROVED),
        (BookingStatus.CANCELLED, BookingStatus.REQUESTED),
        (BookingStatus.COMPLETED, BookingStatus.REQUESTED),
    ],
)
def test_invalid_transitions_are_rejected(current, target):
    with pytest.raises(InvalidBookingTransitionError):
        ensure_booking_transition(current, target)


def test_terminal_states_allow_nothing():
    for status in (BookingStatus.REJECTED, BookingStatus.CANCELLED, BookingStatus.COMPLETED):
        assert ALLOWED_TRANSITIONS[status] == frozenset()


def test_waiting_states_do_not_reserve_inventory():
    # Per the spec, waiting requests must not be treated as reservations.
    for status in (BookingStatus.REQUESTED, BookingStatus.UNDER_REVIEW, BookingStatus.ALTERNATIVE_PROPOSED):
        assert status not in CONFIRMED_STATUSES


def test_confirmed_states_reserve_inventory():
    for status in (
        BookingStatus.APPROVED,
        BookingStatus.PREPARING,
        BookingStatus.READY_FOR_COLLECTION,
        BookingStatus.DISPATCHED,
        BookingStatus.RECEIVED,
        BookingStatus.IN_USE,
        BookingStatus.RETURN_REQUESTED,
        BookingStatus.RETURN_IN_TRANSIT,
    ):
        assert status in CONFIRMED_STATUSES
