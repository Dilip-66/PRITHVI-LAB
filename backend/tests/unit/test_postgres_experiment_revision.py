
from datetime import datetime, timezone
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from app.models.experiment import (
    ExperimentEvidenceSnapshot,
    ExperimentRevision,
    PendulumConfiguration,
)
from app.repositories.postgres_experiment_revision import (
    PostgresExperimentRevisionRepository,
)


@pytest.fixture
def connection():
    return MagicMock()


@pytest.fixture
def repository(connection):
    return PostgresExperimentRevisionRepository(connection)


@pytest.fixture
def revision():
    now = datetime.now(timezone.utc)

    snapshot = ExperimentEvidenceSnapshot(
        title="Pendulum Investigation",
        configuration=PendulumConfiguration(length_m=1.0),
    )

    return ExperimentRevision(
        revision_id=uuid4(),
        experiment_id=uuid4(),
        revision_number=1,
        snapshot=snapshot,
        created_by_actor_id=uuid4(),
        reason="Initial evidence submission",
        created_at=now,
    )


def test_get_by_id_returns_revision(
    repository,
    connection,
    revision,
):
    connection.execute.return_value.fetchone.return_value = (
        revision.revision_id,
        revision.experiment_id,
        revision.revision_number,
        {
            "title": revision.snapshot.title,
            "configuration": {
                "length_m": 1.0,
                "gravity_m_s2": 9.81,
                "release_angle_deg": 10.0,
            },
            "prediction": None,
            "simulation": None,
            "theory": None,
            "trials": [],
            "explanation": None,
        },
        revision.created_by_actor_id,
        revision.reason,
        revision.created_at,
    )

    result = repository.get_by_id(revision.revision_id)

    assert result == revision

    sql, parameters = connection.execute.call_args.args
    assert "FROM public.experiment_revisions" in sql
    assert "WHERE revision_id = %s" in sql
    assert parameters == (revision.revision_id,)


def test_get_by_id_returns_none_when_missing(repository, connection):
    connection.execute.return_value.fetchone.return_value = None

    assert repository.get_by_id(uuid4()) is None


def test_get_by_id_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="revision_id must be a UUID"):
        repository.get_by_id("invalid")


def test_save_revision_inserts_immutable_revision(
    repository,
    connection,
    revision,
):
    repository.save_revision(revision)

    sql, parameters = connection.execute.call_args.args

    assert "INSERT INTO public.experiment_revisions" in sql
    assert "UPDATE" not in sql.upper()
    assert "DELETE" not in sql.upper()

    assert parameters[0] == revision.revision_id
    assert parameters[1] == revision.experiment_id
    assert parameters[2] == revision.revision_number
    assert isinstance(parameters[3], Jsonb)
    assert parameters[3].obj["title"] == revision.snapshot.title
    assert parameters[4] == revision.created_by_actor_id
    assert parameters[5] == revision.reason
    assert parameters[6] == revision.created_at


def test_save_revision_rejects_invalid_revision(repository):
    with pytest.raises(
        ValueError,
        match="ExperimentRevision instance",
    ):
        repository.save_revision("invalid")


def test_list_revisions_returns_ordered_revisions(
    repository,
    connection,
    revision,
):
    connection.execute.return_value.fetchall.return_value = [
        (
            revision.revision_id,
            revision.experiment_id,
            revision.revision_number,
            {
                "title": revision.snapshot.title,
                "configuration": {
                    "length_m": 1.0,
                    "gravity_m_s2": 9.81,
                    "release_angle_deg": 10.0,
                },
                "prediction": None,
                "simulation": None,
                "theory": None,
                "trials": [],
                "explanation": None,
            },
            revision.created_by_actor_id,
            revision.reason,
            revision.created_at,
        )
    ]

    result = repository.list_revisions(revision.experiment_id)

    assert result == (revision,)
    assert isinstance(result, tuple)

    sql, parameters = connection.execute.call_args.args
    assert "WHERE experiment_id = %s" in sql
    assert "ORDER BY revision_number ASC" in sql
    assert parameters == (revision.experiment_id,)


def test_list_revisions_returns_empty_tuple(repository, connection):
    connection.execute.return_value.fetchall.return_value = []

    assert repository.list_revisions(uuid4()) == ()


def test_list_revisions_rejects_non_uuid(repository):
    with pytest.raises(ValueError, match="experiment_id must be a UUID"):
        repository.list_revisions("invalid")


def test_repository_does_not_manage_connection_lifecycle(
    repository,
    connection,
    revision,
):
    row = (
        revision.revision_id,
        revision.experiment_id,
        revision.revision_number,
        {
            "title": revision.snapshot.title,
            "configuration": {
                "length_m": 1.0,
                "gravity_m_s2": 9.81,
                "release_angle_deg": 10.0,
            },
            "prediction": None,
            "simulation": None,
            "theory": None,
            "trials": [],
            "explanation": None,
        },
        revision.created_by_actor_id,
        revision.reason,
        revision.created_at,
    )

    connection.execute.side_effect = [
        MagicMock(fetchone=MagicMock(return_value=row)),
        MagicMock(),
        MagicMock(fetchall=MagicMock(return_value=[row])),
    ]

    repository.get_by_id(revision.revision_id)
    repository.save_revision(revision)
    repository.list_revisions(revision.experiment_id)

    connection.commit.assert_not_called()
    connection.rollback.assert_not_called()
    connection.close.assert_not_called()
