
from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from app.models.experiment import (
    CalorimetryConfiguration,
    Experiment,
    ExperimentStatus,
    ExperimentType,
    PendulumConfiguration,
)
from app.repositories.postgres_experiment import (
    PostgresExperimentRepository,
)


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresExperimentRepository(connection)


@pytest.fixture
def experiment():
    now = datetime.now(timezone.utc)

    return Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Pendulum Investigation",
        configuration=PendulumConfiguration(length_m=1.0),
        created_at=now,
        updated_at=now,
    )


def test_get_by_id_returns_experiment(
    repository,
    connection,
    experiment,
):
    connection.execute.return_value.fetchone.return_value = (
        experiment.experiment_id,
        uuid4(),
        experiment.group_id,
        experiment.title,
        {
            "length_m": 1.0,
            "gravity_m_s2": 9.81,
            "release_angle_deg": 10.0,
        },
        None,
        None,
        None,
        [],
        None,
        "draft",
        1,
        experiment.created_at,
        experiment.updated_at,
        "simple-pendulum",
        None,
    )

    result = repository.get_by_id(experiment.experiment_id)

    assert result == experiment

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.experiments" in sql
    assert "WHERE experiment_id = %s" in sql
    assert parameters == (experiment.experiment_id,)


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_by_id(uuid4()) is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="experiment_id must be a UUID"):
        repository.get_by_id("invalid")


def test_get_by_id_for_update_locks_experiment(
    repository,
    connection,
    experiment,
):
    connection.execute.return_value.fetchone.return_value = (
        experiment.experiment_id,
        uuid4(),
        experiment.group_id,
        experiment.title,
        {
            "length_m": 1.0,
            "gravity_m_s2": 9.81,
            "release_angle_deg": 10.0,
        },
        None,
        None,
        None,
        [],
        None,
        "draft",
        1,
        experiment.created_at,
        experiment.updated_at,
        "simple-pendulum",
        None,
    )
    result = repository.get_by_id_for_update(
        experiment.experiment_id
    )
    assert result == experiment
    sql, parameters = connection.execute.call_args.args
    assert "FROM public.experiments" in sql
    assert "WHERE experiment_id = %s" in sql


def test_save_inserts_experiment_and_resolves_session_from_group(
    repository,
    connection,
    experiment,
):
    connection.execute.return_value.fetchone.return_value = (
        experiment.experiment_id,
    )

    repository.save(experiment)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.experiments" in sql
    assert "FROM public.classroom_groups AS cg" in sql
    assert "cg.session_id" in sql
    assert "WHERE cg.group_id = %s" in sql
    assert "ON CONFLICT (experiment_id)" in sql

    assert parameters[0] == experiment.experiment_id
    assert parameters[1] == experiment.group_id
    assert parameters[2] == experiment.title

    assert isinstance(parameters[3], Jsonb)
    assert parameters[3].obj == {
        "length_m": 1.0,
        "gravity_m_s2": 9.81,
        "release_angle_deg": 10.0,
    }

    assert parameters[4] is None
    assert parameters[5] is None
    assert parameters[6] is None

    assert isinstance(parameters[7], Jsonb)
    assert parameters[7].obj == []

    assert parameters[8] is None
    assert parameters[9] == "draft"
    assert parameters[10] == 1
    assert parameters[11] == experiment.created_at
    assert parameters[12] == experiment.updated_at
    assert parameters[13] == "simple-pendulum"
    assert parameters[14] is None  # measurement_evidence
    assert parameters[15] == experiment.group_id


def test_save_rejects_missing_group(repository, connection, experiment):
    connection.execute.return_value.fetchone.return_value = None

    with pytest.raises(ValueError, match="could not be saved"):
        repository.save(experiment)


def test_save_rejects_invalid_experiment(repository):
    with pytest.raises(ValueError, match="Experiment instance"):
        repository.save("invalid")


def test_save_does_not_allow_group_transfer(
    repository,
    connection,
    experiment,
):
    connection.execute.return_value.fetchone.return_value = None

    with pytest.raises(ValueError, match="group assignment cannot be changed"):
        repository.save(experiment)

    sql, _ = connection.execute.call_args.args
    assert (
        "public.experiments.group_id = EXCLUDED.group_id"
        in sql
    )
    assert (
        "public.experiments.session_id = EXCLUDED.session_id"
        in sql
    )


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    experiment,
):
    connection.execute.side_effect = [
        MagicMock(
            fetchone=MagicMock(return_value=(1,))
        ),
        MagicMock(
            fetchone=MagicMock(
                return_value=(
                    experiment.experiment_id,
                    uuid4(),
                    experiment.group_id,
                    experiment.title,
                    {
                        "length_m": 1.0,
                        "gravity_m_s2": 9.81,
                        "release_angle_deg": 10.0,
                    },
                    None,
                    None,
                    None,
                    [],
                    None,
                    "draft",
                    1,
                    experiment.created_at,
                    experiment.updated_at,
                    "simple-pendulum",
                    None,
                )
            )
        ),
        MagicMock(
            fetchone=MagicMock(
                return_value=(experiment.experiment_id,)
            )
        ),
    ]

    repository.get_by_id(experiment.experiment_id)
    repository.save(experiment)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()


def _calorimetry_experiment() -> Experiment:
    now = datetime.now(timezone.utc)
    return Experiment(
        experiment_id=uuid4(),
        group_id=uuid4(),
        title="Calorimetry Investigation",
        configuration=None,
        created_at=now,
        updated_at=now,
        status=ExperimentStatus.DRAFT,
        experiment_type=ExperimentType.SOLUTION_CALORIMETRY,
        calorimetry_configuration=CalorimetryConfiguration(
            solution_mass_g=100.0,
            specific_heat_capacity_j_g_k=4.18,
            acid_concentration_mol_l=1.0,
            acid_volume_ml=50.0,
            base_concentration_mol_l=1.0,
            base_volume_ml=50.0,
        ),
    )


def test_save_rejects_calorimetry_until_its_migration_is_applied(
    repository,
    connection,
):
    experiment = _calorimetry_experiment()
    # measurement columns exist...
    connection.execute.return_value.fetchone.return_value = (1,)
    # ...but the experiment_type CHECK does not include calorimetry.
    connection.execute.return_value.fetchall.return_value = [
        (
            "CHECK ((experiment_type = ANY (ARRAY['simple-pendulum'::text, "
            "'vernier-caliper'::text, 'micrometer'::text])))",
        )
    ]

    with pytest.raises(ValueError, match="202612200002_solution_calorimetry"):
        repository.save(experiment)

    sql = connection.execute.call_args.args[0]
    assert "INSERT INTO public.experiments" not in sql


def test_save_allows_calorimetry_once_constraint_supports_it(
    repository,
    connection,
):
    experiment = _calorimetry_experiment()
    connection.execute.return_value.fetchone.return_value = (1,)
    connection.execute.return_value.fetchall.return_value = [
        (
            "CHECK ((experiment_type = ANY (ARRAY['simple-pendulum'::text, "
            "'vernier-caliper'::text, 'micrometer'::text, "
            "'solution-calorimetry'::text])))",
        )
    ]

    repository.save(experiment)

    sql, parameters = connection.execute.call_args.args
    assert "INSERT INTO public.experiments" in sql
    assert parameters[-3] == "solution-calorimetry"
