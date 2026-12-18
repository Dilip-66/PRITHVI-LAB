"""Group allocation, roster and role management for investigations."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
)
from app.models.classroom import (
    ClassroomGroup,
    GroupMemberRole,
    GroupMembership,
    GroupStatus,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.models.investigation import GroupRole
from app.services.classroom_group_application import (
    ClassroomGroupApplicationService,
)
from app.services.idempotency import IdempotencyKey
from app.services.investigation_support import (
    build_group_view,
    build_progress_view,
    ensure_runner_actors,
    ensure_session_membership,
    group_member_views,
    require_owned_session,
    require_teacher,
    session_completion_percent,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _internal_key(operation: str, actor: Actor) -> IdempotencyKey:
    return IdempotencyKey(
        actor_id=actor.actor_id,
        operation=operation,
        key=str(uuid4()),
    )


class InvestigationGroupApplicationService:
    """Manage groups inside an investigation session."""

    def __init__(self, unit_of_work) -> None:
        self._unit_of_work = unit_of_work
        self._groups = ClassroomGroupApplicationService(unit_of_work)

    # -------------------------------------------------------- #
    # Views
    # -------------------------------------------------------- #

    def _role_map(self, session_id: UUID) -> dict[UUID, str]:
        assignments = self._unit_of_work.investigation.list_role_assignments(
            session_id
        )
        return {
            assignment.actor_id: assignment.role.value
            for assignment in assignments
        }

    def list_groups(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> list[dict]:
        session = require_owned_session(self._unit_of_work, session_id, actor)
        role_map = self._role_map(session.session_id)
        groups = self._unit_of_work.groups.list_by_session(session.session_id)

        results = []
        for group in groups:
            view = build_group_view(
                self._unit_of_work,
                session.session_id,
                group,
                role_map,
            )
            results.append(view.model_dump())

        # Stable, natural ordering (Group 2 before Group 10).
        import re

        def _natural_key(item):
            return [
                part.zfill(8) if part.isdigit() else part.lower()
                for part in re.split(r"(\d+)", item["name"])
            ]

        results.sort(key=_natural_key)
        return results

    # -------------------------------------------------------- #
    # Group CRUD
    # -------------------------------------------------------- #

    def _require_group_in_session(
        self,
        session_id: UUID,
        group_id: UUID,
    ) -> ClassroomGroup:
        group = self._unit_of_work.groups.get_by_id(group_id)
        if group is None or group.session_id != session_id:
            raise NotFoundError("The group does not belong to this session.")
        return group

    def create_group(
        self,
        actor: Actor,
        session_id: UUID,
        name: str,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        result = self._groups.create_group(
            actor,
            session_id,
            name,
            _internal_key("create_investigation_group", actor),
        )
        return result.data

    def bulk_create_groups(
        self,
        actor: Actor,
        session_id: UUID,
        count: int,
        prefix: str,
    ) -> list[dict]:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)

        now = _now()
        existing = self._unit_of_work.groups.list_by_session(session_id)
        existing_names = {
            group.name.strip().lower()
            for group in existing
            if group.status is GroupStatus.ACTIVE
        }

        created: list[dict] = []
        index = 1
        while len(created) < count:
            name = f"{prefix.strip()} {index}"
            if name.lower() not in existing_names:
                group = ClassroomGroup(
                    group_id=uuid4(),
                    session_id=session_id,
                    name=name,
                    created_at=now,
                    status=GroupStatus.ACTIVE,
                )
                self._unit_of_work.groups.save(group)
                existing_names.add(name.lower())
                created.append(
                    {
                        "group_id": str(group.group_id),
                        "name": group.name,
                        "status": group.status.value,
                    }
                )
            index += 1
            if index > 500:
                raise ConflictError("Unable to allocate group names.")

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=None,
            action="groups_bulk_created",
            details={"created": [group["name"] for group in created]},
            created_at=now,
        )
        return created

    def rename_group(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        name: str,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)
        result = self._groups.rename_group(
            actor,
            group_id,
            name,
            _internal_key("rename_investigation_group", actor),
        )
        return result.data

    def archive_group(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)
        result = self._groups.archive_group(
            actor,
            group_id,
            _internal_key("archive_investigation_group", actor),
        )
        return result.data

    # -------------------------------------------------------- #
    # Membership
    # -------------------------------------------------------- #

    def add_member_by_name(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        display_name: str,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)

        now = _now()
        student = Actor(
            actor_id=uuid4(),
            actor_type=ActorType.STUDENT,
            display_name=display_name,
            status=ActorStatus.ACTIVE,
            user_id=None,
        )
        self._unit_of_work.actors.save(student)
        ensure_session_membership(
            self._unit_of_work,
            session_id,
            student.actor_id,
            now,
        )
        # Delegate through the domain service so ownership and
        # membership rules stay in one place.
        result = self._groups.assign_student(
            actor,
            group_id,
            student.actor_id,
            _internal_key("add_member_by_name", actor),
        )
        return {
            "actor_id": str(student.actor_id),
            "display_name": student.display_name,
            "group_id": str(group_id),
            "result": result.data,
        }

    def remove_member(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        student_actor_id: UUID,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)
        result = self._groups.remove_student(
            actor,
            group_id,
            student_actor_id,
            _internal_key("remove_member", actor),
        )
        return result.data

    def move_member(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        student_actor_id: UUID,
        target_group_id: UUID,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)
        self._require_group_in_session(session_id, target_group_id)
        result = self._groups.move_student(
            actor,
            group_id,
            target_group_id,
            student_actor_id,
            _internal_key("move_member", actor),
        )
        return result.data

    def distribute_students(
        self,
        actor: Actor,
        session_id: UUID,
        names: list[str],
        group_size: int,
    ) -> dict:
        """Distribute students round-robin into groups predictably.

        Existing active memberships are preserved; students without an
        active group assignment in this session are dealt into groups of
        at most ``group_size``, creating new groups when needed.
        """
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)

        now = _now()

        # Deterministic, natural ordering so the deal is predictable.
        import re

        def _natural_key(group):
            return [
                part.zfill(8) if part.isdigit() else part.lower()
                for part in re.split(r"(\d+)", group.name)
            ]

        # 1. Resolve a student actor for every supplied name, in the
        #    order given. A name that already belongs to an unassigned
        #    student in this session is reused; otherwise a new
        #    pseudonymous student actor is created.
        existing_groups = sorted(
            (
                group
                for group in self._unit_of_work.groups.list_by_session(
                    session_id
                )
                if group.status is GroupStatus.ACTIVE
            ),
            key=_natural_key,
        )
        assigned_actor_ids: set[UUID] = set()
        for group in existing_groups:
            for membership in self._unit_of_work.groups.list_memberships(
                group.group_id
            ):
                if membership.is_active:
                    assigned_actor_ids.add(membership.actor_id)

        pool: dict[str, list[UUID]] = {}
        for group in existing_groups:
            for membership in self._unit_of_work.groups.list_memberships(
                group.group_id
            ):
                if not membership.is_active:
                    continue
                actor = self._unit_of_work.actors.get_by_id(membership.actor_id)
                if actor is None:
                    continue
                pool.setdefault(actor.display_name.strip().lower(), []).append(
                    actor.actor_id
                )

        students: list[Actor] = []
        for name in names:
            key = name.strip().lower()
            candidate_ids = pool.get(key, [])
            reused: Actor | None = None
            while candidate_ids:
                candidate_id = candidate_ids.pop(0)
                if candidate_id not in assigned_actor_ids:
                    reused = self._unit_of_work.actors.get_by_id(candidate_id)
                    break
            if reused is not None:
                students.append(reused)
                continue
            student = Actor(
                actor_id=uuid4(),
                actor_type=ActorType.STUDENT,
                display_name=name,
                status=ActorStatus.ACTIVE,
                user_id=None,
            )
            self._unit_of_work.actors.save(student)
            ensure_session_membership(
                self._unit_of_work,
                session_id,
                student.actor_id,
                now,
            )
            students.append(student)

        # 2. Keep students who already belong to a group in this session;
        #    distribute only the unassigned ones.
        groups = [
            group
            for group in self._unit_of_work.groups.list_by_session(session_id)
            if group.status is GroupStatus.ACTIVE
        ]

        def active_count(group: ClassroomGroup) -> int:
            memberships = self._unit_of_work.groups.list_memberships(
                group.group_id
            )
            return sum(1 for membership in memberships if membership.is_active)

        assigned: list[tuple[Actor, ClassroomGroup]] = []
        unassigned: list[Actor] = []
        for student in students:
            # Belt and braces: every actor handed to the dealer must be
            # an active participant in the session. Idempotent.
            ensure_session_membership(
                self._unit_of_work,
                session_id,
                student.actor_id,
                now,
            )
            existing = self._unit_of_work.groups.get_active_membership_for_session(
                session_id,
                student.actor_id,
            )
            if existing is not None:
                continue  # never silently move a placed student
            unassigned.append(student)

        if groups:
            capacity = sum(max(0, group_size - active_count(group)) for group in groups)
        else:
            capacity = 0

        needed_groups = 0
        remaining = len(unassigned) - capacity
        if remaining > 0:
            needed_groups = -(-remaining // group_size)  # ceil

        new_groups: list[ClassroomGroup] = []
        existing_names = {group.name.strip().lower() for group in groups}
        index = len(groups) + 1
        for _ in range(needed_groups):
            while f"Group {index}".lower() in existing_names:
                index += 1
            name = f"Group {index}"
            new_group = ClassroomGroup(
                group_id=uuid4(),
                session_id=session_id,
                name=name,
                created_at=now,
                status=GroupStatus.ACTIVE,
            )
            self._unit_of_work.groups.save(new_group)
            new_groups.append(new_group)
            existing_names.add(name.lower())
            index += 1

        target_groups = groups + new_groups

        # 3. Deal unassigned students round-robin, group by group,
        #    respecting the target size. Predictable and stable.
        cursor_index = 0
        for student in unassigned:
            placed = False
            for _ in range(len(target_groups)):
                candidate = target_groups[cursor_index % len(target_groups)]
                cursor_index += 1
                if active_count(candidate) < group_size:
                    membership = GroupMembership(
                        membership_id=uuid4(),
                        group_id=candidate.group_id,
                        session_id=session_id,
                        actor_id=student.actor_id,
                        joined_at=now,
                        role=GroupMemberRole.MEMBER,
                        is_active=True,
                    )
                    self._unit_of_work.groups.add_membership(membership)
                    assigned.append((student, candidate))
                    placed = True
                    break
            if not placed:
                raise ConflictError(
                    "Could not place every student; no group has capacity."
                )

        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=None,
            action="students_distributed",
            details={
                "assigned": len(assigned),
                "unassigned": len(unassigned) - len(assigned),
                "groups_created": len(new_groups),
                "group_size": group_size,
            },
            created_at=now,
        )

        return {
            "assigned": [
                {
                    "actor_id": str(student.actor_id),
                    "display_name": student.display_name,
                    "group_id": str(group.group_id),
                    "group_name": group.name,
                }
                for student, group in assigned
            ],
            "groups_created": [
                {"group_id": str(group.group_id), "name": group.name}
                for group in new_groups
            ],
        }

    # -------------------------------------------------------- #
    # Roles
    # -------------------------------------------------------- #

    def set_roles(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        assignments: list[tuple[UUID, str]],
    ) -> list[dict]:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)

        memberships = self._unit_of_work.groups.list_memberships(group_id)
        member_ids = {
            membership.actor_id
            for membership in memberships
            if membership.is_active
        }

        # The group's pseudo runner actor must never receive a role.
        runner_id = self._unit_of_work.investigation.get_runner_actor_id(
            group_id
        )
        if runner_id is not None:
            member_ids.discard(runner_id)

        seen: set[UUID] = set()
        parsed: list[tuple[UUID, GroupRole]] = []
        for actor_id, role_value in assignments:
            if actor_id not in member_ids:
                raise ConflictError(
                    "Every assigned member must belong to this group."
                )
            if actor_id in seen:
                raise ConflictError(
                    "A member can hold only one role per session."
                )
            seen.add(actor_id)
            parsed.append((actor_id, GroupRole(role_value)))

        saved = self._unit_of_work.investigation.replace_role_assignments(
            session_id,
            group_id,
            parsed,
            _now(),
        )
        return [
            {
                "assignment_id": str(assignment.assignment_id),
                "actor_id": str(assignment.actor_id),
                "role": assignment.role.value,
            }
            for assignment in saved
        ]

    def rotate_roles(
        self,
        actor: Actor,
        session_id: UUID,
        group_id: UUID,
        steps: int,
    ) -> list[dict]:
        require_teacher(actor)
        session = require_owned_session(self._unit_of_work, session_id, actor)
        self._require_group_in_session(session_id, group_id)

        assignments = self._unit_of_work.investigation.list_role_assignments(
            session_id,
            group_id=group_id,
        )
        if len(assignments) < 2:
            raise ConflictError(
                "Assign at least two roles before rotating them."
            )

        ordered = list(assignments)
        roles = [assignment.role for assignment in ordered]
        shift = steps % len(roles)
        rotated = roles[shift:] + roles[:shift]

        updated = [
            (assignment.actor_id, role)
            for assignment, role in zip(ordered, rotated, strict=True)
        ]
        saved = self._unit_of_work.investigation.replace_role_assignments(
            session_id,
            group_id,
            updated,
            _now(),
        )
        self._unit_of_work.investigation.record_audit_event(
            actor_id=actor.actor_id,
            session_id=session_id,
            classroom_id=session.classroom_id,
            action="roles_rotated",
            details={"group_id": str(group_id), "steps": steps},
            created_at=_now(),
        )
        return [
            {
                "assignment_id": str(assignment.assignment_id),
                "actor_id": str(assignment.actor_id),
                "role": assignment.role.value,
            }
            for assignment in saved
        ]

    def list_roles(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> dict:
        require_teacher(actor)
        require_owned_session(self._unit_of_work, session_id, actor)
        assignments = self._unit_of_work.investigation.list_role_assignments(
            session_id
        )
        return {
            "assignments": [
                {
                    "assignment_id": str(assignment.assignment_id),
                    "group_id": str(assignment.group_id),
                    "actor_id": str(assignment.actor_id),
                    "role": assignment.role.value,
                }
                for assignment in assignments
            ]
        }

    # -------------------------------------------------------- #
    # Progress
    # -------------------------------------------------------- #

    def get_progress(
        self,
        actor: Actor,
        session_id: UUID,
    ) -> dict:
        session = require_owned_session(self._unit_of_work, session_id, actor)
        groups = [
            group
            for group in self._unit_of_work.groups.list_by_session(session_id)
            if group.status is GroupStatus.ACTIVE
        ]

        progress_rows = [
            build_progress_view(self._unit_of_work, session, group)
            for group in groups
        ]
        submitted = sum(
            1 for row in progress_rows if row.attempt_status == "submitted"
        )
        reviewed = sum(
            1 for row in progress_rows if row.attempt_status == "reviewed"
        )

        workspace = self._unit_of_work.investigation.get_workspace_state(
            session_id
        )

        return {
            "session_id": str(session.session_id),
            "status": session.status.value,
            "access_mode": session.access_mode.value,
            "active_group_id": (
                str(workspace.active_group_id)
                if workspace and workspace.active_group_id
                else None
            ),
            "workspace_locked": bool(workspace.locked) if workspace else False,
            "groups": [row.model_dump(mode="json") for row in progress_rows],
            "total_groups": len(progress_rows),
            "submitted_count": submitted,
            "reviewed_count": reviewed,
            "completion_percent": session_completion_percent(progress_rows),
        }
