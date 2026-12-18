
"""Repository protocol contracts for PRITHVI LAB.

These protocols define persistence boundaries only. No concrete database
implementation, ORM mapping, or Supabase integration is provided here.
"""

from app.services.idempotency import IdempotencyKey, IdempotencyRecord
from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from app.models.classroom import (
    ClassroomGroup,
    ClassroomSession,
    GroupMembership,
    SessionMembership,
    TeacherReviewGrant,
)
from app.models.experiment import Experiment, ExperimentRevision
from app.models.identity import Actor
from app.models.review import TeacherReview


class ActorRepository(Protocol):
    """Persistence contract for actor identities."""

    def get_by_id(self, actor_id: UUID) -> Actor | None: ...

    def get_by_user_id(self, user_id: UUID) -> Actor | None: ...

    def save(self, actor: Actor) -> None: ...


class SessionRepository(Protocol):
    """Persistence contract for classroom sessions and memberships."""

    def get_by_id(self, session_id: UUID) -> ClassroomSession | None: ...

    def get_by_join_code_digest(
        self,
        join_code_digest: str,
    ) -> ClassroomSession | None: ...

    def get_by_join_code_digest_for_update(
        self,
        join_code_digest: str,
    ) -> ClassroomSession | None: ...

    def get_membership(
        self,
        session_id: UUID,
        actor_id: UUID,
    ) -> SessionMembership | None: ...

    def save(self, session: ClassroomSession) -> None: ...

    def add_membership(
        self,
        membership: SessionMembership,
    ) -> None: ...

    def list_memberships(
        self,
        session_id: UUID,
    ) -> Sequence[SessionMembership]: ...


class GroupRepository(Protocol):
    """Persistence contract for classroom groups and memberships."""

    def lock_session(self, session_id: UUID) -> bool: ...

    def get_by_id(self, group_id: UUID) -> ClassroomGroup | None: ...

    def get_by_id_for_update(
        self,
        group_id: UUID,
    ) -> ClassroomGroup | None: ...

    def list_by_session(
        self,
        session_id: UUID,
    ) -> Sequence[ClassroomGroup]: ...

    def save(self, group: ClassroomGroup) -> None: ...

    def get_membership(
        self,
        group_id: UUID,
        actor_id: UUID,
    ) -> GroupMembership | None: ...

    def get_active_membership_for_session(
        self,
        session_id: UUID,
        actor_id: UUID,
    ) -> GroupMembership | None: ...

    def add_membership(
        self,
        membership: GroupMembership,
    ) -> None: ...

    def save_membership(self, membership: GroupMembership) -> None: ...

    def list_memberships(
        self,
        group_id: UUID,
    ) -> Sequence[GroupMembership]: ...


class TeacherReviewGrantRepository(Protocol):
    """Persistence contract for explicit teacher-review grants."""

    def get_by_id(
        self,
        grant_id: UUID,
    ) -> TeacherReviewGrant | None: ...

    def add_review_grant(self, grant: TeacherReviewGrant) -> None: ...

    def list_by_session(
        self,
        session_id: UUID,
    ) -> Sequence[TeacherReviewGrant]: ...


class ExperimentRepository(Protocol):
    """Persistence contract for experiment aggregates."""

    def get_by_id(
        self,
        experiment_id: UUID,
    ) -> Experiment | None: ...

    def get_by_id_for_update(
        self,
        experiment_id: UUID,
    ) -> Experiment | None: ...

    def save(self, experiment: Experiment) -> None: ...


class ExperimentRevisionRepository(Protocol):
    """Persistence contract for immutable experiment revisions."""

    def get_by_id(
        self,
        revision_id: UUID,
    ) -> ExperimentRevision | None: ...

    def save_revision(self, revision: ExperimentRevision) -> None: ...

    def list_revisions(
        self,
        experiment_id: UUID,
    ) -> Sequence[ExperimentRevision]: ...


class TeacherReviewRepository(Protocol):
    """Persistence contract for explicit teacher reviews."""

    def get_by_id(
        self,
        review_id: UUID,
    ) -> TeacherReview | None: ...

    def save(self, review: TeacherReview) -> None: ...

    def list_by_experiment(
        self,
        experiment_id: UUID,
    ) -> Sequence[TeacherReview]: ...


class IdempotencyRepository(Protocol):
    """Persistence contract for durable request deduplication."""

    def get_by_key(
        self,
        idempotency_key: IdempotencyKey,
    ) -> IdempotencyRecord | None: ...

    def add_if_absent(
        self,
        record: IdempotencyRecord,
    ) -> bool: ...

    def set_result_reference(
        self,
        idempotency_key: IdempotencyKey,
        result_reference: str,
    ) -> None: ...
