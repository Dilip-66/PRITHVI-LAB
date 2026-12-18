
"""Unit of Work for atomic PostgreSQL operations in PRITHVI LAB."""

from types import TracebackType
from typing import Self

from psycopg import Connection

from app.core.database import Database
from app.repositories.postgres import PostgresActorRepository
from app.repositories.postgres_experiment import (
    PostgresExperimentRepository,
)
from app.repositories.postgres_experiment_revision import (
    PostgresExperimentRevisionRepository,
)
from app.repositories.postgres_group import PostgresGroupRepository
from app.repositories.postgres_classroom_membership import (
    PostgresClassroomMembershipRepository,
)
from app.repositories.postgres_equipment import (
    PostgresEquipmentRepository,
)
from app.repositories.postgres_idempotency import (
    PostgresIdempotencyRepository,
)
from app.repositories.postgres_investigation import (
    PostgresInvestigationRepository,
)
from app.repositories.postgres_review_grant import (
    PostgresTeacherReviewGrantRepository,
)
from app.repositories.postgres_session import PostgresSessionRepository
from app.repositories.postgres_teacher_review import (
    PostgresTeacherReviewRepository,
)


class UnitOfWork:
    """Coordinate repositories within one database transaction.

    The Database owns the connection pool and transaction lifecycle.
    This class owns repository construction and exposes those repositories
    while the borrowed connection is active.
    """

    def __init__(self, database: Database) -> None:
        if not isinstance(database, Database):
            raise ValueError("database must be a Database instance.")

        self._database = database
        self._connection_context = None
        self._connection: Connection | None = None
        self._entered = False

        self._actors = None
        self._sessions = None
        self._groups = None
        self._review_grants = None
        self._experiments = None
        self._experiment_revisions = None
        self._teacher_reviews = None
        self._idempotency = None
        self._investigation = None
        self._memberships = None
        self._equipment = None

    def __enter__(self) -> Self:
        if self._entered:
            raise RuntimeError("UnitOfWork cannot be entered more than once.")

        self._connection_context = self._database.connection()
        connection = self._connection_context.__enter__()

        try:
            self._connection = connection

            self._actors = PostgresActorRepository(connection)
            self._sessions = PostgresSessionRepository(connection)
            self._groups = PostgresGroupRepository(connection)
            self._review_grants = PostgresTeacherReviewGrantRepository(
                connection
            )
            self._experiments = PostgresExperimentRepository(connection)
            self._experiment_revisions = (
                PostgresExperimentRevisionRepository(connection)
            )
            self._teacher_reviews = PostgresTeacherReviewRepository(
                connection
            )
            self._idempotency = PostgresIdempotencyRepository(connection)
            self._investigation = PostgresInvestigationRepository(
                connection
            )
            self._memberships = PostgresClassroomMembershipRepository(
                connection
            )
            self._equipment = PostgresEquipmentRepository(
                connection
            )

            self._entered = True
            return self

        except BaseException as error:
            self._connection_context.__exit__(
                type(error),
                error,
                error.__traceback__,
            )
            self._connection_context = None
            self._connection = None
            raise

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if not self._entered or self._connection_context is None:
            raise RuntimeError("UnitOfWork is not active.")

        context = self._connection_context

        self._entered = False
        self._connection_context = None
        self._connection = None

        self._actors = None
        self._sessions = None
        self._groups = None
        self._review_grants = None
        self._experiments = None
        self._experiment_revisions = None
        self._teacher_reviews = None
        self._idempotency = None
        self._investigation = None
        self._memberships = None
        self._equipment = None

        return context.__exit__(exc_type, exc_value, traceback)

    def _require_active(self):
        if not self._entered:
            raise RuntimeError(
                "Repository access requires an active UnitOfWork context."
            )

    @property
    def connection(self) -> Connection:
        self._require_active()
        return self._connection

    @property
    def actors(self) -> PostgresActorRepository:
        self._require_active()
        return self._actors

    @property
    def sessions(self) -> PostgresSessionRepository:
        self._require_active()
        return self._sessions

    @property
    def groups(self) -> PostgresGroupRepository:
        self._require_active()
        return self._groups

    @property
    def review_grants(self) -> PostgresTeacherReviewGrantRepository:
        self._require_active()
        return self._review_grants

    @property
    def experiments(self) -> PostgresExperimentRepository:
        self._require_active()
        return self._experiments

    @property
    def experiment_revisions(self) -> PostgresExperimentRevisionRepository:
        self._require_active()
        return self._experiment_revisions

    @property
    def teacher_reviews(self) -> PostgresTeacherReviewRepository:
        self._require_active()
        return self._teacher_reviews

    @property
    def idempotency(self) -> PostgresIdempotencyRepository:
        self._require_active()
        return self._idempotency

    @property
    def equipment(self) -> PostgresEquipmentRepository:
        self._require_active()
        return self._equipment

    @property
    def memberships(self) -> PostgresClassroomMembershipRepository:
        self._require_active()
        return self._memberships

    @property
    def investigation(self) -> PostgresInvestigationRepository:
        self._require_active()
        return self._investigation

    @property
    def experiment_application(self):
        """Return the experiment application service."""
        self._require_active()
        from app.services.experiment_application import (
            ExperimentApplicationService,
        )

        return ExperimentApplicationService(self)
