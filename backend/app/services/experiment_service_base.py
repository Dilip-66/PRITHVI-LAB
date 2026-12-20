"""Shared application-service helpers for experiment evidence workflows.

Both the pendulum and the precision-measurement services reuse the same
authorization rules, mutable-state guards and append-only revision
convention. Only the scientific evidence differs.
"""

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID

from app.core.domain_errors import ConflictError, NotFoundError, PermissionDeniedError
from app.models.classroom import ClassroomGroup
from app.models.experiment import Experiment, ExperimentStatus, ExperimentType
from app.models.identity import Actor
from app.services.authorization import is_active_group_member
from app.services.revision import create_experiment_revision

_MUTABLE_STATUSES = (
    ExperimentStatus.DRAFT,
    ExperimentStatus.IN_PROGRESS,
)


class ExperimentServiceBase:
    """Authorization, state guards and revision persistence for experiments."""

    EXPERIMENT_TYPES: tuple[ExperimentType, ...] = ()

    def __init__(self, unit_of_work) -> None:
        self.uow = unit_of_work

    @staticmethod
    def _now() -> datetime:
        return datetime.now(timezone.utc)

    def _require_active_member(
        self,
        actor: Actor,
        group: ClassroomGroup | None,
    ) -> ClassroomGroup:
        if group is None:
            raise NotFoundError("The classroom group does not exist.")

        membership = self.uow.groups.get_membership(
            group.group_id,
            actor.actor_id,
        )

        if membership is None or not is_active_group_member(
            actor, group, membership
        ):
            raise PermissionDeniedError(
                "You must be an active member of this group to work on "
                "its experiments."
            )

        return group

    def _load_experiment_for_actor(
        self,
        experiment_id: UUID,
        actor: Actor,
        *,
        for_update: bool = False,
    ) -> tuple[Experiment, ClassroomGroup]:
        if for_update:
            experiment = self.uow.experiments.get_by_id_for_update(
                experiment_id
            )
        else:
            experiment = self.uow.experiments.get_by_id(experiment_id)

        if experiment is None:
            raise NotFoundError(
                f"Experiment {experiment_id} does not exist."
            )

        if (
            self.EXPERIMENT_TYPES
            and experiment.experiment_type not in self.EXPERIMENT_TYPES
        ):
            # Never let one experiment type's routes mutate another's
            # evidence; report it as not found for this resource.
            raise NotFoundError(
                f"Experiment {experiment_id} is not a "
                f"{self.EXPERIMENT_TYPES[0].value} investigation."
            )

        group = self._require_active_member(
            actor,
            self.uow.groups.get_by_id(experiment.group_id),
        )

        return experiment, group

    @staticmethod
    def _ensure_mutable(experiment: Experiment) -> None:
        if experiment.status not in _MUTABLE_STATUSES:
            raise ConflictError(
                f"This experiment is {experiment.status.value}; its "
                "evidence can no longer be changed."
            )

    def _advance_to_in_progress(
        self,
        experiment: Experiment,
        now: datetime,
    ) -> Experiment:
        if experiment.status is not ExperimentStatus.DRAFT:
            return experiment

        return replace(
            experiment,
            status=ExperimentStatus.IN_PROGRESS,
            updated_at=now,
        )

    def _record_revision(
        self,
        experiment: Experiment,
        actor: Actor,
        reason: str,
        now: datetime,
    ) -> Experiment:
        """Persist the post-change aggregate and its immutable revision."""
        revision = create_experiment_revision(
            experiment,
            actor.actor_id,
            reason,
            now,
        )
        experiment = replace(
            experiment,
            revision_number=revision.revision_number,
        )
        self.uow.experiments.save(experiment)
        self.uow.experiment_revisions.save_revision(revision)
        return experiment
