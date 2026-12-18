"""Immutable experiment, evidence, and revision models for PRITHVI LAB.

The models keep theory, simulation, and physical trial evidence separate.
Physical measurements are never overwritten. Corrections are represented by
new immutable ``ExperimentRevision`` records rather than mutation.
"""

import math
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import TypeVar
from uuid import UUID


E = TypeVar("E", bound=Enum)


class ExperimentStatus(str, Enum):
    """Lifecycle status of a pendulum experiment."""

    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    REVIEWED = "reviewed"


class TrialStatus(str, Enum):
    """Status of a preserved physical trial observation."""

    VALID = "valid"
    FAILED = "failed"
    EXCLUDED = "excluded"


def _require_uuid(value: object, field_name: str) -> UUID:
    if not isinstance(value, UUID):
        raise ValueError(
            f"{field_name} must be a uuid.UUID instance, "
            f"got {type(value).__name__}."
        )

    return value


def _optional_uuid(value: object, field_name: str) -> UUID | None:
    if value is None:
        return None

    return _require_uuid(value, field_name)


def _require_aware(value: object, field_name: str) -> datetime:
    if not isinstance(value, datetime):
        raise ValueError(
            f"{field_name} must be a timezone-aware datetime, "
            f"got {type(value).__name__}."
        )

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware.")

    return value


def _require_non_empty_string(value: object, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a non-empty string, "
            f"got {type(value).__name__}."
        )

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string.")

    return normalized


def _optional_text(value: object, field_name: str) -> str | None:
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError(
            f"{field_name} must be a string or None, "
            f"got {type(value).__name__}."
        )

    normalized = value.strip()
    return normalized or None


def _require_bool(value: object, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(
            f"{field_name} must be a bool, "
            f"got {type(value).__name__}."
        )

    return value


def _require_finite_number(value: object, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number.")

    try:
        finite = math.isfinite(value)
    except (OverflowError, TypeError):
        raise ValueError(
            f"{field_name} must be a finite number."
        ) from None

    if not finite:
        raise ValueError(f"{field_name} must be a finite number.")

    return float(value)


def _require_positive_finite_number(
    value: object,
    field_name: str,
) -> float:
    number = _require_finite_number(value, field_name)

    if number <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return number


def _require_positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} must be a whole number.")

    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return value


def _require_collection(value: object, field_name: str) -> tuple:
    if not isinstance(value, (tuple, list)):
        raise ValueError(
            f"{field_name} must be a tuple or list."
        )

    return tuple(value)


def _coerce_enum(value: object, enum_type: type[E], field_name: str) -> E:
    if isinstance(value, enum_type):
        return value

    if isinstance(value, str):
        try:
            return enum_type(value)
        except ValueError:
            pass

    valid_values = ", ".join(
        repr(member.value) for member in enum_type
    )
    raise ValueError(
        f"{field_name} must be a valid {enum_type.__name__}; "
        f"valid values are: {valid_values}."
    )


@dataclass(frozen=True, slots=True)
class PendulumConfiguration:
    """Validated physical inputs for a pendulum investigation."""

    length_m: float
    gravity_m_s2: float = 9.81
    release_angle_deg: float = 10.0

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "length_m",
            _require_positive_finite_number(
                self.length_m, "length_m"
            ),
        )
        object.__setattr__(
            self,
            "gravity_m_s2",
            _require_positive_finite_number(
                self.gravity_m_s2, "gravity_m_s2"
            ),
        )

        angle = _require_positive_finite_number(
            self.release_angle_deg, "release_angle_deg"
        )
        if angle > 90:
            raise ValueError(
                "release_angle_deg must be at most 90 degrees."
            )

        object.__setattr__(self, "release_angle_deg", angle)


@dataclass(frozen=True, slots=True)
class PredictionEvidence:
    """Original prediction evidence captured before investigation."""

    submitted_at: datetime
    predicted_period_s: float | None = None
    explanation: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "submitted_at",
            _require_aware(self.submitted_at, "submitted_at"),
        )

        if self.predicted_period_s is not None:
            object.__setattr__(
                self,
                "predicted_period_s",
                _require_positive_finite_number(
                    self.predicted_period_s, "predicted_period_s"
                ),
            )

        object.__setattr__(
            self,
            "explanation",
            _optional_text(self.explanation, "explanation"),
        )

        if self.confidence is not None:
            confidence = _require_finite_number(
                self.confidence, "confidence"
            )
            if not 0 <= confidence <= 1:
                raise ValueError(
                    "confidence must be between 0 and 1."
                )
            object.__setattr__(self, "confidence", confidence)

        if (
            self.predicted_period_s is None
            and self.explanation is None
        ):
            raise ValueError(
                "Provide a predicted period, explanation, or both."
            )


@dataclass(frozen=True, slots=True)
class SimulationProvenance:
    """Provenance for simulated (never physical) period evidence."""

    configuration: PendulumConfiguration
    simulated_period_s: float
    simulation_version: str
    created_at: datetime
    observations: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.configuration, PendulumConfiguration):
            raise ValueError(
                "configuration must be a PendulumConfiguration instance."
            )

        object.__setattr__(
            self,
            "simulated_period_s",
            _require_positive_finite_number(
                self.simulated_period_s, "simulated_period_s"
            ),
        )
        object.__setattr__(
            self,
            "simulation_version",
            _require_non_empty_string(
                self.simulation_version, "simulation_version"
            ),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self,
            "observations",
            tuple(
                _require_finite_number(value, "observations")
                for value in _require_collection(
                    self.observations, "observations"
                )
            ),
        )


@dataclass(frozen=True, slots=True)
class TheoryProvenance:
    """Provenance for the theoretical model and its documented assumptions."""

    configuration: PendulumConfiguration
    theoretical_period_s: float
    model_name: str
    model_version: str
    created_at: datetime | None = None
    assumptions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.configuration, PendulumConfiguration):
            raise ValueError(
                "configuration must be a PendulumConfiguration instance."
            )

        object.__setattr__(
            self,
            "theoretical_period_s",
            _require_positive_finite_number(
                self.theoretical_period_s, "theoretical_period_s"
            ),
        )
        object.__setattr__(
            self,
            "model_name",
            _require_non_empty_string(self.model_name, "model_name"),
        )
        object.__setattr__(
            self,
            "model_version",
            _require_non_empty_string(
                self.model_version, "model_version"
            ),
        )
        if self.created_at is not None:
            object.__setattr__(
                self,
                "created_at",
                _require_aware(self.created_at, "created_at"),
            )

        assumptions = []
        for assumption in _require_collection(
            self.assumptions, "assumptions"
        ):
            assumptions.append(
                _require_non_empty_string(assumption, "assumptions")
            )

        object.__setattr__(self, "assumptions", tuple(assumptions))


@dataclass(frozen=True, slots=True)
class TrialEvidence:
    """One preserved physical trial, including originally entered values."""

    trial_number: int
    entered_length: float
    length_unit: str
    entered_time: float
    time_unit: str
    oscillations_count: int
    created_at: datetime
    calculated_period_s: float | None = None
    status: TrialStatus = TrialStatus.VALID
    has_issue: bool = False
    issue_note: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "trial_number",
            _require_positive_int(self.trial_number, "trial_number"),
        )
        object.__setattr__(
            self,
            "entered_length",
            _require_positive_finite_number(
                self.entered_length, "entered_length"
            ),
        )
        object.__setattr__(
            self,
            "length_unit",
            _require_non_empty_string(self.length_unit, "length_unit"),
        )
        object.__setattr__(
            self,
            "entered_time",
            _require_positive_finite_number(
                self.entered_time, "entered_time"
            ),
        )
        object.__setattr__(
            self,
            "time_unit",
            _require_non_empty_string(self.time_unit, "time_unit"),
        )
        object.__setattr__(
            self,
            "oscillations_count",
            _require_positive_int(
                self.oscillations_count, "oscillations_count"
            ),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )

        if self.calculated_period_s is not None:
            object.__setattr__(
                self,
                "calculated_period_s",
                _require_positive_finite_number(
                    self.calculated_period_s, "calculated_period_s"
                ),
            )

        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, TrialStatus, "status"),
        )
        object.__setattr__(
            self,
            "has_issue",
            _require_bool(self.has_issue, "has_issue"),
        )
        object.__setattr__(
            self,
            "issue_note",
            _optional_text(self.issue_note, "issue_note"),
        )


def _require_trials(value: object, field_name: str) -> tuple[TrialEvidence, ...]:
    trials = _require_collection(value, field_name)

    for trial in trials:
        if not isinstance(trial, TrialEvidence):
            raise ValueError(
                f"{field_name} must contain TrialEvidence instances."
            )

    trial_numbers = [trial.trial_number for trial in trials]
    if len(trial_numbers) != len(set(trial_numbers)):
        raise ValueError(
            "Trial numbers must be unique within an experiment."
        )

    return trials


@dataclass(frozen=True, slots=True)
class ExperimentEvidenceSnapshot:
    """Immutable evidence captured from an experiment revision."""

    title: str
    configuration: PendulumConfiguration
    prediction: PredictionEvidence | None = None
    simulation: SimulationProvenance | None = None
    theory: TheoryProvenance | None = None
    trials: tuple[TrialEvidence, ...] = ()
    explanation: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "title",
            _require_non_empty_string(self.title, "title"),
        )

        if not isinstance(self.configuration, PendulumConfiguration):
            raise ValueError(
                "configuration must be a PendulumConfiguration instance."
            )

        if self.prediction is not None and not isinstance(
            self.prediction, PredictionEvidence
        ):
            raise ValueError(
                "prediction must be PredictionEvidence or None."
            )

        if self.simulation is not None and not isinstance(
            self.simulation, SimulationProvenance
        ):
            raise ValueError(
                "simulation must be SimulationProvenance or None."
            )

        if self.theory is not None and not isinstance(
            self.theory, TheoryProvenance
        ):
            raise ValueError(
                "theory must be TheoryProvenance or None."
            )

        object.__setattr__(
            self, "trials", _require_trials(self.trials, "trials")
        )
        object.__setattr__(
            self,
            "explanation",
            _optional_text(self.explanation, "explanation"),
        )


@dataclass(frozen=True, slots=True)
class Experiment:
    """An immutable pendulum experiment aggregate."""

    experiment_id: UUID
    group_id: UUID
    title: str
    configuration: PendulumConfiguration
    created_at: datetime
    updated_at: datetime
    prediction: PredictionEvidence | None = None
    simulation: SimulationProvenance | None = None
    theory: TheoryProvenance | None = None
    trials: tuple[TrialEvidence, ...] = ()
    explanation: str | None = None
    status: ExperimentStatus = ExperimentStatus.DRAFT
    revision_number: int = 1

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "experiment_id",
            _require_uuid(self.experiment_id, "experiment_id"),
        )
        object.__setattr__(
            self,
            "group_id",
            _require_uuid(self.group_id, "group_id"),
        )
        object.__setattr__(
            self,
            "title",
            _require_non_empty_string(self.title, "title"),
        )

        if not isinstance(self.configuration, PendulumConfiguration):
            raise ValueError(
                "configuration must be a PendulumConfiguration instance."
            )

        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(
            self,
            "updated_at",
            _require_aware(self.updated_at, "updated_at"),
        )

        if self.prediction is not None and not isinstance(
            self.prediction, PredictionEvidence
        ):
            raise ValueError(
                "prediction must be PredictionEvidence or None."
            )

        if self.simulation is not None and not isinstance(
            self.simulation, SimulationProvenance
        ):
            raise ValueError(
                "simulation must be SimulationProvenance or None."
            )

        if self.theory is not None and not isinstance(
            self.theory, TheoryProvenance
        ):
            raise ValueError(
                "theory must be TheoryProvenance or None."
            )

        object.__setattr__(
            self, "trials", _require_trials(self.trials, "trials")
        )
        object.__setattr__(
            self,
            "explanation",
            _optional_text(self.explanation, "explanation"),
        )
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, ExperimentStatus, "status"),
        )
        object.__setattr__(
            self,
            "revision_number",
            _require_positive_int(
                self.revision_number, "revision_number"
            ),
        )

        if self.updated_at < self.created_at:
            raise ValueError(
                "updated_at cannot precede created_at."
            )


@dataclass(frozen=True, slots=True)
class ExperimentRevision:
    """An immutable historical revision of experiment evidence."""

    revision_id: UUID
    experiment_id: UUID
    revision_number: int
    snapshot: ExperimentEvidenceSnapshot
    created_by_actor_id: UUID
    reason: str
    created_at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "revision_id",
            _require_uuid(self.revision_id, "revision_id"),
        )
        object.__setattr__(
            self,
            "experiment_id",
            _require_uuid(self.experiment_id, "experiment_id"),
        )
        object.__setattr__(
            self,
            "revision_number",
            _require_positive_int(
                self.revision_number, "revision_number"
            ),
        )

        if not isinstance(self.snapshot, ExperimentEvidenceSnapshot):
            raise ValueError(
                "snapshot must be an ExperimentEvidenceSnapshot instance."
            )

        object.__setattr__(
            self,
            "created_by_actor_id",
            _require_uuid(
                self.created_by_actor_id, "created_by_actor_id"
            ),
        )
        object.__setattr__(
            self,
            "reason",
            _require_non_empty_string(self.reason, "reason"),
        )
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
