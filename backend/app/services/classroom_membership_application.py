"""Account-based classroom membership.

A classroom code grants membership only — it is never a login
credential and grants no other permissions. Students join with the
teacher-generated code; teachers generate, rotate and revoke.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from hmac import new as hmac_new
from hashlib import sha256
from secrets import choice as secrets_choice
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from app.models.classroom import ClassroomMembership, MembershipStatus
from app.models.identity import Actor, ActorType
from app.security.join_codes import (
    JOIN_CODE_ALPHABET,
    JOIN_CODE_LENGTH,
    normalize_join_code,
)
from app.security.rate_limit import SlidingWindowRateLimiter

_join_limiter = SlidingWindowRateLimiter(10, 60)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _classroom_digest(normalized_code: str, pepper: str) -> str:
    return hmac_new(
        pepper.encode("utf-8"),
        f"classroom:{normalized_code}".encode("utf-8"),
        sha256,
    ).hexdigest()


def _generate_classroom_code(pepper: str) -> tuple[str, str]:
    code = "".join(secrets_choice(JOIN_CODE_ALPHABET) for _ in range(JOIN_CODE_LENGTH))
    return code, _classroom_digest(code, pepper)


@dataclass(frozen=True)
class JoinClassroomResult:
    membership_id: UUID
    classroom_id: UUID
    classroom_name: str
    grade_level: str
    joined_at: datetime
    reactivated: bool


class ClassroomMembershipApplicationService:
    def __init__(self, unit_of_work) -> None:
        self._uow = unit_of_work

    # ---------- teacher: rotate code ---------- #
    def rotate_join_code(self, actor: Actor, classroom_id: UUID, pepper: str):
        classroom = self._uow.investigation.get_classroom_by_id(classroom_id)
        if classroom is None:
            raise NotFoundError("The classroom does not exist.")
        if classroom.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError("You do not have access to this classroom.")
        if classroom.status != "active":
            raise ConflictError("Archived classrooms cannot issue join codes.")

        code, digest = _generate_classroom_code(pepper)
        rotated_at = _now()
        self._uow.memberships.set_join_code(classroom_id, digest, rotated_at)
        self._uow.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=None,
            classroom_id=classroom_id,
            action="classroom_join_code_rotated",
            details={},
            created_at=rotated_at,
        )
        return code, rotated_at

    # ---------- teacher: roster ---------- #
    def list_members(self, actor: Actor, classroom_id: UUID):
        classroom = self._uow.investigation.get_classroom_by_id(classroom_id)
        if classroom is None:
            raise NotFoundError("The classroom does not exist.")
        if classroom.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError("You do not have access to this classroom.")

        members = []
        for membership in self._uow.memberships.list_active_by_classroom(classroom_id):
            member_actor = self._uow.actors.get_by_id(membership.actor_id)
            members.append({
                "membership_id": str(membership.membership_id),
                "actor_id": str(membership.actor_id),
                "display_name": member_actor.display_name if member_actor else "Student",
                "joined_at": membership.joined_at.isoformat(),
                "status": membership.status.value,
            })
        return members

    def remove_member(self, actor: Actor, classroom_id: UUID, membership_id: UUID) -> None:
        classroom = self._uow.investigation.get_classroom_by_id(classroom_id)
        if classroom is None:
            raise NotFoundError("The classroom does not exist.")
        if classroom.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError("You do not have access to this classroom.")

        membership = self._uow.memberships.get_membership_by_id(membership_id)
        if membership is None or membership.classroom_id != classroom_id:
            raise NotFoundError("That membership does not exist in this classroom.")

        removed = self._uow.memberships.remove_membership(membership_id, _now())
        if removed:
            self._uow.investigation.record_audit_event(
                actor_id=actor.actor_id,
                session_id=None,
                classroom_id=classroom_id,
                action="student_removed_from_classroom",
                details={"membership_id": str(membership_id)},
                created_at=_now(),
            )

    # ---------- student: join ---------- #
    def join_classroom(self, actor: Actor, raw_code: str, pepper: str) -> JoinClassroomResult:
        if actor.actor_type is not ActorType.STUDENT:
            raise PermissionDeniedError("Only student accounts can join a classroom.")
        if actor.status.value != "active":
            raise PermissionDeniedError("This student account is not active.")

        if not _join_limiter.hit(f"classroom-join:{actor.actor_id}"):
            raise ConflictError("Too many attempts — wait a minute and try again.")

        try:
            normalized = normalize_join_code(raw_code)
        except ValueError:
            raise NotFoundError("That code is not valid. Check it with your teacher.") from None

        digest = _classroom_digest(normalized, pepper)
        classroom = self._uow.memberships.get_classroom_by_join_digest(digest, for_update=True)
        if classroom is None or classroom.status != "active":
            raise NotFoundError("That code doesn't match an open classroom. Check it and try again.")

        existing = self._uow.memberships.get_membership(classroom.classroom_id, actor.actor_id)
        now = _now()
        if existing is not None:
            if existing.is_active:
                return JoinClassroomResult(
                    membership_id=existing.membership_id,
                    classroom_id=classroom.classroom_id,
                    classroom_name=classroom.name,
                    grade_level=classroom.grade_level,
                    joined_at=existing.joined_at,
                    reactivated=False,
                )
            self._uow.memberships.reactivate_membership(existing.membership_id, now)
            reactivated = True
            membership_id = existing.membership_id
        else:
            membership = ClassroomMembership(
                membership_id=uuid4(),
                classroom_id=classroom.classroom_id,
                actor_id=actor.actor_id,
                role="student",
                status=MembershipStatus.ACTIVE,
                joined_at=now,
            )
            self._uow.memberships.insert_membership(membership)
            reactivated = False
            membership_id = membership.membership_id

        self._uow.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=None,
            classroom_id=classroom.classroom_id,
            action="student_joined_classroom",
            details={"reactivated": reactivated},
            created_at=now,
        )

        return JoinClassroomResult(
            membership_id=membership_id,
            classroom_id=classroom.classroom_id,
            classroom_name=classroom.name,
            grade_level=classroom.grade_level,
            joined_at=now,
            reactivated=reactivated,
        )

    # ---------- student: own classrooms ---------- #
    def list_student_classrooms(self, actor: Actor):
        pairs = self._uow.memberships.list_active_classrooms_by_actor(actor.actor_id)
        return [{
            "membership_id": str(membership.membership_id),
            "classroom_id": str(classroom.classroom_id),
            "name": classroom.name,
            "grade_level": classroom.grade_level,
            "academic_year": classroom.academic_year,
            "joined_at": membership.joined_at.isoformat(),
        } for membership, classroom in pairs]
