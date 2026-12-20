"""Bisection experiment service tests.

Uses a mocked Unit of Work: no database is touched.
"""

from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.core.domain_errors import ConflictError
from app.models.classroom import GroupStatus
from app.models.experiment import (
    BisectionConfiguration,
    Experiment,
    ExperimentStatus,
    ExperimentType,
)
from app.models.identity import Actor, ActorStatus, ActorType
from app.services.bisection_experiment import BisectionExperimentService

NOW = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def _student() -> Actor:
    return Actor(
        actor_id=uuid4(),
        actor_type=ActorType.STUDENT,
        display_name="Asha",
        status=ActorStatus.ACTIVE,
        user_id=None,
    )


def _group(actor: Actor) -> MagicMock:
    group = MagicMock()
    group.group_id = uuid4()
    group.status = GroupStatus.ACTIVE
    group.accepts_new_members.return_value = True
    return group


def _uow(actor: Actor, group: MagicMock, experiment: Experiment | None = None) -> MagicMock:
    membership = MagicMock()
    membership.is_active = True
    membership.group_id = group.group_id
    membership.actor_id = actor.actor_id

    uow = MagicMock()
    uow.groups.get_by_id_for_update.return_value = group
    uow.groups.get_by_id.return_value = group
    uow.groups.get_membership.return_value = membership
    uow.experiments.get_by_id.return_value = experiment
    uow.experiments.get_by_id_for_update.return_value = experiment
    return uow


def _experiment(group_id, *, status=ExperimentStatus.DRAFT, configuration=None, result=None, prediction=None):
    return Experiment(
        experiment_id=uuid4(),
        group_id=group_id,
        title="Bisection Investigation",
        configuration=None,
        created_at=NOW,
        updated_at=NOW,
        status=status,
        revision_number=1,
        experiment_type=ExperimentType.BISECTION_METHOD,
        bisection_configuration=configuration,
        bisection_result=result,
        bisection_prediction=prediction,
    )


def test_create_without_configuration_starts_empty():
    actor = _student()
    group = _group(actor)
    service = BisectionExperimentService(_uow(actor, group))

    experiment = service.create_experiment(actor, group.group_id, title="Bisection Investigation")

    assert experiment.experiment_type is ExperimentType.BISECTION_METHOD
    assert experiment.bisection_configuration is None
    assert experiment.bisection_result is None
    assert experiment.status is ExperimentStatus.DRAFT
    assert experiment.revision_number == 1


def test_create_with_valid_configuration_stores_it():
    actor = _student()
    group = _group(actor)
    service = BisectionExperimentService(_uow(actor, group))

    experiment = service.create_experiment(
        actor,
        group.group_id,
        title="Bisection Investigation",
        expression="x**3 - x - 2",
        lower_bound=1.0,
        upper_bound=2.0,
        tolerance=0.001,
        max_iterations=50,
    )

    cfg = experiment.bisection_configuration
    assert cfg is not None
    assert cfg.expression == "x**3 - x - 2"
    assert cfg.lower_bound == 1.0
    assert cfg.upper_bound == 2.0
    assert cfg.tolerance == 0.001


def test_create_rejects_partial_configuration():
    actor = _student()
    group = _group(actor)
    service = BisectionExperimentService(_uow(actor, group))

    with pytest.raises(ValueError, match="together"):
        service.create_experiment(actor, group.group_id, title="Bisection", expression="x")


def test_run_bisection_computes_and_persists_result():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(group.group_id)
    uow = _uow(actor, group, experiment)
    service = BisectionExperimentService(uow)

    updated = service.run_bisection(
        experiment.experiment_id,
        actor,
        expression="x**3 - x - 2",
        lower_bound=1.0,
        upper_bound=2.0,
        tolerance=0.001,
        max_iterations=100,
        now=NOW,
    )

    assert updated.bisection_configuration is not None
    result = updated.bisection_result
    assert result is not None
    assert result.converged is True
    assert abs(result.root - 1.5213797) <= 0.001
    assert result.error_estimate <= 0.001
    assert len(result.iterations) > 0
    row = result.iterations[0]
    assert row.iteration == 1
    assert row.left_endpoint == 1.0
    assert row.right_endpoint == 2.0
    uow.experiments.save.assert_called()
    uow.experiment_revisions.save_revision.assert_called()


def test_run_bisection_rejects_invalid_sign_interval():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(group.group_id)
    service = BisectionExperimentService(_uow(actor, group, experiment))

    with pytest.raises(ValueError, match="opposite signs"):
        service.run_bisection(
            experiment.experiment_id,
            actor,
            expression="x**2 + 1",
            lower_bound=-1.0,
            upper_bound=1.0,
            tolerance=0.01,
            max_iterations=10,
            now=NOW,
        )


def test_run_bisection_rejects_unsafe_expression():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(group.group_id)
    service = BisectionExperimentService(_uow(actor, group, experiment))

    with pytest.raises(ValueError):
        service.run_bisection(
            experiment.experiment_id,
            actor,
            expression="__import__('os').system('ls')",
            lower_bound=0.0,
            upper_bound=1.0,
            tolerance=0.01,
            max_iterations=10,
            now=NOW,
        )


def test_run_bisection_requires_configuration():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(group.group_id)
    service = BisectionExperimentService(_uow(actor, group, experiment))

    with pytest.raises(ValueError, match="Provide a function"):
        service.run_bisection(experiment.experiment_id, actor, now=NOW)


def test_save_prediction_and_explanation():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(
        group.group_id,
        configuration=BisectionConfiguration(
            expression="x**3 - x - 2",
            lower_bound=1.0,
            upper_bound=2.0,
            tolerance=0.001,
            max_iterations=50,
        ),
    )
    service = BisectionExperimentService(_uow(actor, group, experiment))

    predicted = service.save_prediction(
        experiment.experiment_id,
        actor,
        predicted_root=1.5,
        explanation="Between 1 and 2",
        confidence=0.7,
        now=NOW,
    )
    assert predicted.bisection_prediction is not None
    assert predicted.bisection_prediction.predicted_root == 1.5

    explained = service.save_explanation(
        experiment.experiment_id,
        actor,
        explanation="The sign change shows a root exists.",
        now=NOW,
    )
    assert explained.explanation == "The sign change shows a root exists."


def test_mutation_blocked_after_submission():
    actor = _student()
    group = _group(actor)
    experiment = _experiment(group.group_id, status=ExperimentStatus.SUBMITTED)
    service = BisectionExperimentService(_uow(actor, group, experiment))

    with pytest.raises(ConflictError):
        service.run_bisection(
            experiment.experiment_id,
            actor,
            expression="x - 0.5",
            lower_bound=0.0,
            upper_bound=1.0,
            tolerance=0.01,
            max_iterations=10,
            now=NOW,
        )
