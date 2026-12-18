"""Application service for transactional experiment operations."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from app.core.domain_errors import (
    ConflictError,
    NotFoundError,
)
from app.models.experiment import Experiment, ExperimentStatus

if TYPE_CHECKING:
    from app.core.unit_of_work import UnitOfWork
from app.services.experiment_lifecycle import transition_experiment
from app.services.idempotency import (
    IdempotencyKey,
    IdempotencyRecord,
    resolve_idempotent_request,
)
from app.services.revision import create_experiment_revision

class ExperimentApplicationService:
    """Coordinate experiment domain operations and repository persistence.

    All experiment updates should go through this service. Direct calls to
    experiments.save() bypass the application-level concurrency check that
    locks the experiment row and verifies the expected revision before writing.
    """

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def transition_experiment_status(
        self,
        experiment_id: UUID,
        new_status: ExperimentStatus,
        now: datetime,
        expected_revision_number: int,
        created_by_actor_id: UUID,
        reason: str,
    ) -> Experiment:
        """Lock, revision-snapshot, transition, and save an experiment atomically.

        Returns the updated experiment. Raises NotFoundError when the
        experiment does not exist and ConflictError when the expected
        revision does not match the current stored revision.
        """
        uow = self._unit_of_work
        uow._require_active()

        experiment = uow.experiments.get_by_id_for_update(experiment_id)
        if experiment is None:
            raise NotFoundError(f"Experiment {experiment_id} not found.")

        if experiment.revision_number != expected_revision_number:
            raise ConflictError(
                f"Experiment {experiment_id} has revision number "
                f"{experiment.revision_number}; expected "
                f"{expected_revision_number}."
            )

        transitioned = transition_experiment(
            experiment,
            new_status,
            now,
        )

        # Revision convention: the snapshot captures the post-change
        # aggregate and the aggregate's revision_number is bumped to the
        # revision's number, so the aggregate always equals the latest
        # immutable revision. The pre-change evidence remains in the
        # previous revisions; nothing is overwritten.
        revision = create_experiment_revision(
            transitioned,
            created_by_actor_id,
            reason,
            now,
        )
        transitioned = replace(
            transitioned,
            revision_number=revision.revision_number,
        )

        uow.experiments.save(transitioned)
        uow.experiment_revisions.save_revision(revision)

        return transitioned

    def execute_idempotently(
        self,
        idempotency_key: IdempotencyKey,
        request_fingerprint: str,
        result_reference: str,
        operation: Callable[[], object],
    ) -> str:
        """Execute an operation exactly once per idempotency key."""
        uow = self._unit_of_work
        uow._require_active()
        record = IdempotencyRecord(
            idempotency_key=idempotency_key,
            request_fingerprint=request_fingerprint,
            result_reference=result_reference,
        )
        if uow.idempotency.add_if_absent(record):
            operation()
            return result_reference
        existing = uow.idempotency.get_by_key(idempotency_key)
        if existing is None:
            raise RuntimeError(
                f"No idempotency record found for key {idempotency_key} "
                "after add_if_absent reported a duplicate."
            )
        return resolve_idempotent_request(
            existing,
            idempotency_key,
            request_fingerprint,
        )
