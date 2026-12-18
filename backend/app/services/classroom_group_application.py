"""Application service for classroom group management."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    SessionNotJoinableError,
)
from app.core.unit_of_work import UnitOfWork
from app.models.classroom import (
    ClassroomGroup,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
def _session_manageable(session) -> bool:
    """A classroom session accepts group management while it is a
    draft, active or paused and not expired.

    Joining (students entering) still requires a fully ACTIVE session;
    this predicate only governs teacher roster/group management.
    """
    if session is None:
        return False

    from datetime import datetime, timezone

    from app.models.classroom import SessionStatus

    now = datetime.now(timezone.utc)
    return (
        session.status in (
            SessionStatus.DRAFT,
            SessionStatus.ACTIVE,
            SessionStatus.PAUSED,
        )
        and session.expires_at > now
    )

from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    PENDING_RESULT_REFERENCE,
    resolve_idempotent_request,
)

_OPERATION_PREFIX = "classroom-group-"


@dataclass(frozen=True, slots=True)
class GroupOperationResult:
    """JSON-safe result of a group mutation."""

    data: dict
    replayed: bool = False


class ClassroomGroupApplicationService:
    """Manage classroom groups, memberships, and leadership."""

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _require_teacher(self, actor: Actor) -> None:
        if actor.actor_type is not ActorType.TEACHER:
            raise PermissionDeniedError(
                "Only teachers can manage classroom groups."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise PermissionDeniedError(
                "Actor must be active to manage groups."
            )

    def _require_student(self, actor: Actor) -> None:
        if actor.actor_type is not ActorType.STUDENT:
            raise PermissionDeniedError(
                "Only students can be assigned to groups."
            )
        if actor.status is not ActorStatus.ACTIVE:
            raise PermissionDeniedError(
                "Student must be active to be assigned to a group."
            )

    def _require_session_owner(
        self,
        session_id: UUID,
        actor: Actor,
    ) -> None:
        """Verify the actor owns the classroom session."""
        uow = self._unit_of_work
        session = uow.sessions.get_by_id(session_id)
        if session is None:
            raise NotFoundError("Classroom session not found.")
        if session.owner_actor_id != actor.actor_id:
            raise PermissionDeniedError(
                "Only the session owner can manage its groups."
            )

    def _require_active_group(self, group: ClassroomGroup) -> None:
        if group.status is GroupStatus.ARCHIVED:
            raise ConflictError(
                "Archived groups cannot be modified."
            )

    def _require_active_session_member(
        self,
        session_id: UUID,
        actor_id: UUID,
    ) -> None:
        """Verify the actor is an active member of the classroom session."""
        uow = self._unit_of_work
        membership = uow.sessions.get_membership(session_id, actor_id)
        if membership is None or not membership.is_active:
            raise SessionNotJoinableError(
                "Actor is not an active member of this classroom session."
            )

    def _require_target_student(
        self,
        student_actor_id: UUID,
    ) -> Actor:
        """Look up the target actor and verify they are an active student."""
        uow = self._unit_of_work
        target = uow.actors.get_by_id(student_actor_id)
        if target is None:
            raise NotFoundError("Student actor not found.")
        self._require_student(target)
        return target

    def _compute_fingerprint(
        self,
        operation: str,
        **fields: object,
    ) -> str:
        """Compute a SHA-256 fingerprint from canonical request data."""
        payload = {"operation": operation}
        payload.update(fields)
        canonical = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _build_result_reference(
        self,
        operation: str,
        **fields: object,
    ) -> str:
        payload = {"operation": operation}
        payload.update(fields)
        return json.dumps(payload, default=str)

    def _parse_result_reference(
        self,
        result_reference: str,
    ) -> dict:
        try:
            return json.loads(result_reference)
        except (json.JSONDecodeError, TypeError) as exc:
            raise ValueError(
                "Invalid idempotency result reference."
            ) from exc

    # ------------------------------------------------------------------
    # Create group
    # ------------------------------------------------------------------

    def create_group(
        self,
        actor: Actor,
        session_id: UUID,
        name: str,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Create a classroom group (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)
        self._require_session_owner(session_id, actor)

        fingerprint = self._compute_fingerprint(
            "create_group",
            session_id=str(session_id),
            name=name,
        )
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            # Placeholder is valid per contract; replaced via
            # set_result_reference once the group is resolved.
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            # Lock the session to serialize group mutations.
            if not uow.groups.lock_session(session_id):
                raise NotFoundError("Classroom session not found.")

            session = uow.sessions.get_by_id(session_id)
            if not _session_manageable(session):
                raise SessionNotJoinableError(
                    "Session is closed or expired and cannot have groups created."
                )

            group_id = uuid4()
            now = datetime.now(timezone.utc)
            result_reference = self._build_result_reference(
                "create_group",
                group_id=str(group_id),
                session_id=str(session_id),
                name=name,
                status="active",
                created_at=now.isoformat(),
            )
            group = ClassroomGroup(
                group_id=group_id,
                session_id=session_id,
                name=name,
                created_at=now,
                status=GroupStatus.ACTIVE,
            )
            uow.groups.save(group)
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "group_id": str(group_id),
                    "session_id": str(session_id),
                    "name": name,
                    "status": "active",
                    "created_at": now.isoformat(),
                },
                replayed=False,
            )

        existing = uow.idempotency.get_by_key(idempotency_key)
        if existing is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing.result_reference)
        return GroupOperationResult(
            data={
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "name": ref["name"],
                "status": ref["status"],
                "created_at": ref["created_at"],
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Rename group
    # ------------------------------------------------------------------

    def rename_group(
        self,
        actor: Actor,
        group_id: UUID,
        name: str,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Rename a classroom group (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        group = uow.groups.get_by_id_for_update(group_id)
        if group is None:
            raise NotFoundError("Group not found.")

        self._require_session_owner(group.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "rename_group",
            group_id=str(group_id),
            name=name,
        )
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            # Placeholder is valid per contract; replaced via
            # set_result_reference once the group is resolved.
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            # Lock the session.
            if not uow.groups.lock_session(group.session_id):
                raise NotFoundError("Classroom session not found.")

            session = uow.sessions.get_by_id(group.session_id)
            if not _session_manageable(session):
                raise SessionNotJoinableError(
                    "Session is closed or expired."
                )

            self._require_active_group(group)

            result_reference = self._build_result_reference(
                "rename_group",
                group_id=str(group_id),
                session_id=str(group.session_id),
                name=name,
            )
            group = ClassroomGroup(
                group_id=group.group_id,
                session_id=group.session_id,
                name=name,
                created_at=group.created_at,
                status=group.status,
                archived_at=group.archived_at,
            )
            uow.groups.save(group)
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "group_id": str(group_id),
                    "session_id": str(group.session_id),
                    "name": name,
                    "status": group.status.value,
                },
                replayed=False,
            )

        existing = uow.idempotency.get_by_key(idempotency_key)
        if existing is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing.result_reference)
        return GroupOperationResult(
            data={
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "name": ref["name"],
                "status": ref.get("status", "active"),
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Archive group
    # ------------------------------------------------------------------

    def archive_group(
        self,
        actor: Actor,
        group_id: UUID,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Archive a group and deactivate its memberships (idempotent).

        Archiving an already archived group with a fresh idempotency
        key deterministically raises ConflictError (HTTP 409). Retrying
        the original archive request with the same key replays the
        stored result instead.
        """
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        group = uow.groups.get_by_id_for_update(group_id)
        if group is None:
            raise NotFoundError("Group not found.")

        self._require_session_owner(group.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "archive_group",
            group_id=str(group_id),
        )
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            # Placeholder is valid per contract; replaced via
            # set_result_reference once the group is resolved.
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            if not uow.groups.lock_session(group.session_id):
                raise NotFoundError("Classroom session not found.")

            self._require_active_group(group)
            now = datetime.now(timezone.utc)
            archived_group = ClassroomGroup(
                group_id=group.group_id,
                session_id=group.session_id,
                name=group.name,
                created_at=group.created_at,
                status=GroupStatus.ARCHIVED,
                archived_at=now,
            )
            uow.groups.save(archived_group)

            # Deactivate all memberships in the group.
            memberships = uow.groups.list_memberships(group_id)
            for membership in memberships:
                if membership.is_active:
                    updated = GroupMembership(
                        membership_id=membership.membership_id,
                        group_id=membership.group_id,
                        session_id=membership.session_id,
                        actor_id=membership.actor_id,
                        joined_at=membership.joined_at,
                        role=membership.role,
                        is_active=False,
                    )
                    uow.groups.save_membership(updated)

            result_reference = self._build_result_reference(
                "archive_group",
                group_id=str(group_id),
                session_id=str(group.session_id),
                archived_at=now.isoformat(),
            )
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "group_id": str(group_id),
                    "session_id": str(group.session_id),
                    "status": "archived",
                    "archived_at": now.isoformat(),
                },
                replayed=False,
            )

        existing = uow.idempotency.get_by_key(idempotency_key)
        if existing is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing.result_reference)
        return GroupOperationResult(
            data={
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "status": "archived",
                "archived_at": ref.get("archived_at"),
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Assign student to group
    # ------------------------------------------------------------------

    def assign_student(
        self,
        actor: Actor,
        group_id: UUID,
        student_actor_id: UUID,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Assign a student to a group (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        group = uow.groups.get_by_id_for_update(group_id)
        if group is None:
            raise NotFoundError("Group not found.")

        self._require_session_owner(group.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "assign_student",
            group_id=str(group_id),
            student_actor_id=str(student_actor_id),
        )
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            # Placeholder is valid per contract; replaced via
            # set_result_reference once the membership is resolved.
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            self._require_active_group(group)

            # Lock the session.
            if not uow.groups.lock_session(group.session_id):
                raise NotFoundError("Classroom session not found.")

            session = uow.sessions.get_by_id(group.session_id)
            if not _session_manageable(session):
                raise SessionNotJoinableError(
                    "Session is closed or expired."
                )

            # Verify the target student exists and is active.
            self._require_target_student(student_actor_id)

            # Verify the student is an active session member.
            self._require_active_session_member(
                group.session_id, student_actor_id
            )

            # Check if student already has an active group in this session.
            existing = uow.groups.get_active_membership_for_session(
                group.session_id, student_actor_id
            )
            if existing is not None:
                if existing.group_id == group_id:
                    # Already in this group - idempotent.
                    pass
                else:
                    raise ConflictError(
                        "Student already belongs to another group in this "
                        "session. Use the move endpoint to transfer."
                    )

            if existing is None:
                membership = GroupMembership(
                    membership_id=uuid4(),
                    group_id=group_id,
                    session_id=group.session_id,
                    actor_id=student_actor_id,
                    joined_at=datetime.now(timezone.utc),
                    role=GroupMemberRole.MEMBER,
                    is_active=True,
                )
                uow.groups.add_membership(membership)
                membership_id = membership.membership_id
                role = membership.role.value
            else:
                # Reactivate the existing membership.
                membership_id = existing.membership_id
                role = existing.role.value
                updated = GroupMembership(
                    membership_id=existing.membership_id,
                    group_id=group_id,
                    session_id=group.session_id,
                    actor_id=student_actor_id,
                    joined_at=existing.joined_at,
                    role=existing.role,
                    is_active=True,
                )
                uow.groups.save_membership(updated)

            result_reference = self._build_result_reference(
                "assign_student",
                membership_id=str(membership_id),
                group_id=str(group_id),
                session_id=str(group.session_id),
                student_actor_id=str(student_actor_id),
                role=role,
            )
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "membership_id": str(membership_id),
                    "group_id": str(group_id),
                    "session_id": str(group.session_id),
                    "student_actor_id": str(student_actor_id),
                    "role": role,
                    "status": "active",
                },
                replayed=False,
            )

        existing_record = uow.idempotency.get_by_key(idempotency_key)
        if existing_record is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing_record,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing_record.result_reference)
        return GroupOperationResult(
            data={
                "membership_id": ref["membership_id"],
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "student_actor_id": ref["student_actor_id"],
                "role": ref.get("role", "member"),
                "status": "active",
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Remove student from group
    # ------------------------------------------------------------------

    def remove_student(
        self,
        actor: Actor,
        group_id: UUID,
        student_actor_id: UUID,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Remove a student from a group (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        group = uow.groups.get_by_id_for_update(group_id)
        if group is None:
            raise NotFoundError("Group not found.")

        self._require_session_owner(group.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "remove_student",
            group_id=str(group_id),
            student_actor_id=str(student_actor_id),
        )

        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            if not uow.groups.lock_session(group.session_id):
                raise NotFoundError("Classroom session not found.")

            self._require_active_group(group)
            membership = uow.groups.get_membership(group_id, student_actor_id)
            if membership is None or not membership.is_active:
                raise NotFoundError(
                    "Student is not an active member of this group."
                )
            updated = GroupMembership(
                membership_id=membership.membership_id,
                group_id=membership.group_id,
                session_id=membership.session_id,
                actor_id=student_actor_id,
                joined_at=membership.joined_at,
                role=membership.role,
                is_active=False,
            )
            uow.groups.save_membership(updated)
            result_reference = self._build_result_reference(
                "remove_student",
                membership_id=str(membership.membership_id),
                group_id=str(group_id),
                session_id=str(group.session_id),
                student_actor_id=str(student_actor_id),
            )
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "membership_id": str(membership.membership_id),
                    "group_id": str(group_id),
                    "session_id": str(group.session_id),
                    "student_actor_id": str(student_actor_id),
                    "status": "inactive",
                },
                replayed=False,
            )

        existing_record = uow.idempotency.get_by_key(idempotency_key)
        if existing_record is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing_record,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing_record.result_reference)
        return GroupOperationResult(
            data={
                "membership_id": ref["membership_id"],
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "student_actor_id": ref["student_actor_id"],
                "status": "inactive",
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Appoint leader
    # ------------------------------------------------------------------

    def appoint_leader(
        self,
        actor: Actor,
        group_id: UUID,
        student_actor_id: UUID,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Appoint a student as group leader (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        group = uow.groups.get_by_id_for_update(group_id)
        if group is None:
            raise NotFoundError("Group not found.")

        self._require_session_owner(group.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "appoint_leader",
            group_id=str(group_id),
            student_actor_id=str(student_actor_id),
        )

        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            if not uow.groups.lock_session(group.session_id):
                raise NotFoundError("Classroom session not found.")

            self._require_active_group(group)

            # Verify the student is an active session member.
            self._require_active_session_member(
                group.session_id, student_actor_id
            )

            # Verify the target student exists and is active.
            self._require_target_student(student_actor_id)

            membership = uow.groups.get_membership(group_id, student_actor_id)
            if membership is None or not membership.is_active:
                raise NotFoundError(
                    "Student is not an active member of this group."
                )

            # Demote any existing active leader in the group.
            memberships = uow.groups.list_memberships(group_id)
            for m in memberships:
                if m.is_active and m.role is GroupMemberRole.LEADER:
                    updated = GroupMembership(
                        membership_id=m.membership_id,
                        group_id=m.group_id,
                        session_id=m.session_id,
                        actor_id=m.actor_id,
                        joined_at=m.joined_at,
                        role=GroupMemberRole.MEMBER,
                        is_active=m.is_active,
                    )
                    uow.groups.save_membership(updated)

            # Appoint the new leader.
            updated = GroupMembership(
                membership_id=membership.membership_id,
                group_id=membership.group_id,
                session_id=membership.session_id,
                actor_id=student_actor_id,
                joined_at=membership.joined_at,
                role=GroupMemberRole.LEADER,
                is_active=True,
            )
            uow.groups.save_membership(updated)

            result_reference = self._build_result_reference(
                "appoint_leader",
                membership_id=str(membership.membership_id),
                group_id=str(group_id),
                session_id=str(group.session_id),
                student_actor_id=str(student_actor_id),
            )
            uow.idempotency.set_result_reference(
                idempotency_key,
                result_reference,
            )
            return GroupOperationResult(
                data={
                    "membership_id": str(membership.membership_id),
                    "group_id": str(group_id),
                    "session_id": str(group.session_id),
                    "student_actor_id": str(student_actor_id),
                    "role": "leader",
                    "status": "active",
                },
                replayed=False,
            )

        existing_record = uow.idempotency.get_by_key(idempotency_key)
        if existing_record is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing_record,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing_record.result_reference)
        return GroupOperationResult(
            data={
                "membership_id": ref["membership_id"],
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "student_actor_id": ref["student_actor_id"],
                "role": "leader",
                "status": "active",
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # Move student between groups
    # ------------------------------------------------------------------

    def move_student(
        self,
        actor: Actor,
        source_group_id: UUID,
        target_group_id: UUID,
        student_actor_id: UUID,
        idempotency_key: IdempotencyKey,
    ) -> GroupOperationResult:
        """Move a student from one group to another (idempotent)."""
        uow = self._unit_of_work
        uow._require_active()

        self._require_teacher(actor)

        source = uow.groups.get_by_id_for_update(source_group_id)
        if source is None:
            raise NotFoundError("Source group not found.")

        target = uow.groups.get_by_id_for_update(target_group_id)
        if target is None:
            raise NotFoundError("Target group not found.")

        if source.session_id != target.session_id:
            raise ConflictError(
                "Cannot move a student between groups in different "
                "sessions."
            )

        self._require_session_owner(source.session_id, actor)

        fingerprint = self._compute_fingerprint(
            "move_student",
            source_group_id=str(source_group_id),
            target_group_id=str(target_group_id),
            student_actor_id=str(student_actor_id),
        )
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=fingerprint,
            result_reference=PENDING_RESULT_REFERENCE,
        )

        if uow.idempotency.add_if_absent(record):
            if not uow.groups.lock_session(source.session_id):
                raise NotFoundError("Classroom session not found.")

            session = uow.sessions.get_by_id(source.session_id)
            if not _session_manageable(session):
                raise SessionNotJoinableError(
                    "Session is closed or expired."
                )

            # Verify the student is an active session member.
            self._require_active_session_member(
                source.session_id, student_actor_id
            )

            # Verify the target student exists and is active.
            self._require_target_student(student_actor_id)

            self._require_active_group(source)
            self._require_active_group(target)

            source_membership = uow.groups.get_membership(
                source_group_id, student_actor_id
            )
            if source_membership is None or not source_membership.is_active:
                raise NotFoundError(
                    "Student is not an active member of the source group."
                )
            now = datetime.now(timezone.utc)

            # Deactivate the source membership.
            deactivated = GroupMembership(
                membership_id=source_membership.membership_id,
                group_id=source_group_id,
                session_id=source.session_id,
                actor_id=student_actor_id,
                joined_at=source_membership.joined_at,
                role=source_membership.role,
                is_active=False,
            )
            uow.groups.save_membership(deactivated)

            # Check if student already has a membership in the target group.
            target_membership = uow.groups.get_membership(
                target_group_id, student_actor_id
            )
            if target_membership is not None and target_membership.is_active:
                # Already in target group - just deactivated source.
                final_reference = self._build_result_reference(
                    "move_student",
                    membership_id=str(target_membership.membership_id),
                    group_id=str(target_group_id),
                    session_id=str(source.session_id),
                    student_actor_id=str(student_actor_id),
                    role=target_membership.role.value,
                    moved=False,
                )
                uow.idempotency.set_result_reference(
                    idempotency_key,
                    final_reference,
                )
                return GroupOperationResult(
                    data={
                        "membership_id": str(target_membership.membership_id),
                        "group_id": str(target_group_id),
                        "session_id": str(source.session_id),
                        "student_actor_id": str(student_actor_id),
                        "role": target_membership.role.value,
                        "status": "active",
                        "moved": False,
                    },
                    replayed=False,
                )

            if target_membership is not None and not target_membership.is_active:
                # Reactivate the existing target membership.
                reactivated = GroupMembership(
                    membership_id=target_membership.membership_id,
                    group_id=target_group_id,
                    session_id=target.session_id,
                    actor_id=student_actor_id,
                    joined_at=target_membership.joined_at,
                    role=target_membership.role,
                    is_active=True,
                )
                uow.groups.save_membership(reactivated)
                membership_id = target_membership.membership_id
                role = target_membership.role.value
            else:
                # Create a new membership in the target group.
                new_membership = GroupMembership(
                    membership_id=uuid4(),
                    group_id=target_group_id,
                    session_id=target.session_id,
                    actor_id=student_actor_id,
                    joined_at=now,
                    role=GroupMemberRole.MEMBER,
                    is_active=True,
                )
                uow.groups.add_membership(new_membership)
                membership_id = new_membership.membership_id
                role = new_membership.role.value

            final_reference = self._build_result_reference(
                "move_student",
                membership_id=str(membership_id),
                group_id=str(target_group_id),
                session_id=str(source.session_id),
                student_actor_id=str(student_actor_id),
                role=role,
                moved=True,
            )
            uow.idempotency.set_result_reference(
                idempotency_key,
                final_reference,
            )
            return GroupOperationResult(
                data={
                    "membership_id": str(membership_id),
                    "group_id": str(target_group_id),
                    "session_id": str(source.session_id),
                    "student_actor_id": str(student_actor_id),
                    "role": role,
                    "status": "active",
                    "moved": True,
                },
                replayed=False,
            )

        existing_record = uow.idempotency.get_by_key(idempotency_key)
        if existing_record is None:
            raise RuntimeError(
                "Idempotency record missing after add_if_absent "
                "returned False."
            )
        resolve_idempotent_request(
            existing_record,
            idempotency_key,
            fingerprint,
        )

        ref = self._parse_result_reference(existing_record.result_reference)
        return GroupOperationResult(
            data={
                "membership_id": ref["membership_id"],
                "group_id": ref["group_id"],
                "session_id": ref["session_id"],
                "student_actor_id": ref["student_actor_id"],
                "role": ref.get("role", "member"),
                "status": "active",
                "moved": ref.get("moved", True),
            },
            replayed=True,
        )

    # ------------------------------------------------------------------
    # List groups
    # ------------------------------------------------------------------

    def list_groups(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> list[dict]:
        """List groups and their memberships for a session."""
        uow = self._unit_of_work
        uow._require_active()

        # Authorize: only the session owner may list its groups.
        self._require_session_owner(session_id, actor)

        groups = uow.groups.list_by_session(session_id)
        result = []
        for group in groups:
            memberships = uow.groups.list_memberships(group.group_id)
            members = []
            for m in memberships:
                members.append({
                    "membership_id": str(m.membership_id),
                    "actor_id": str(m.actor_id),
                    "joined_at": m.joined_at.isoformat(),
                    "role": m.role.value,
                    "is_active": m.is_active,
                })
            result.append({
                "group_id": str(group.group_id),
                "session_id": str(group.session_id),
                "name": group.name,
                "status": group.status.value,
                "created_at": group.created_at.isoformat(),
                "archived_at": group.archived_at.isoformat()
                if group.archived_at
                else None,
                "members": members,
            })
        return result
