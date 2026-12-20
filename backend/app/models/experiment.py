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


class ExperimentType(str, Enum):
    """Which scientific investigation an experiment aggregate represents."""

    PENDULUM = "simple-pendulum"
    VERNIER_CALIPER = "vernier-caliper"
    MICROMETER = "micrometer"
    SOLUTION_CALORIMETRY = "solution-calorimetry"
    BISECTION_METHOD = "bisection-method"

    @property
    def is_measurement(self) -> bool:
        """Whether evidence is stored in the measurement_evidence column."""
        return self is not ExperimentType.PENDULUM

    @property
    def is_precision_measurement(self) -> bool:
        """Vernier caliper / micrometer length metrology."""
        return self in (
            ExperimentType.VERNIER_CALIPER,
            ExperimentType.MICROMETER,
        )

    @property
    def is_calorimetry(self) -> bool:
        return self is ExperimentType.SOLUTION_CALORIMETRY

    @property
    def is_bisection(self) -> bool:
        return self is ExperimentType.BISECTION_METHOD


class MeasurementInstrument(str, Enum):
    """Precision length instruments supported by the measurement engine."""

    VERNIER_CALIPER = "vernier_caliper"
    MICROMETER = "micrometer"


MEASUREMENT_INSTRUMENT_TO_TYPE = {
    MeasurementInstrument.VERNIER_CALIPER: ExperimentType.VERNIER_CALIPER,
    MeasurementInstrument.MICROMETER: ExperimentType.MICROMETER,
}

SUPPORTED_MEASUREMENT_UNITS = ("mm", "cm")


@dataclass(frozen=True, slots=True)
class MeasurementConfiguration:
    """Instrument specification for a precision measurement experiment.

    Least count is never assumed: it is derived from the stated
    main-scale division / vernier divisions (caliper) or pitch /
    thimble divisions (micrometer).
    """

    instrument: MeasurementInstrument
    unit: str = "mm"
    zero_error_mm: float = 0.0
    main_scale_division_mm: float = 1.0
    vernier_divisions: int = 50
    pitch_mm: float = 0.5
    thimble_divisions: int = 50
    max_range_mm: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "instrument",
            _coerce_enum(
                self.instrument, MeasurementInstrument, "instrument"
            ),
        )
        unit = _require_non_empty_string(self.unit, "unit").lower()
        if unit not in SUPPORTED_MEASUREMENT_UNITS:
            raise ValueError(
                "unit must be one of: "
                + ", ".join(SUPPORTED_MEASUREMENT_UNITS)
                + "."
            )
        object.__setattr__(self, "unit", unit)

        zero_error = _require_finite_number(
            self.zero_error_mm, "zero_error_mm"
        )
        if abs(zero_error) >= 1:
            raise ValueError(
                "zero_error_mm must be smaller than one millimetre."
            )

        object.__setattr__(
            self,
            "main_scale_division_mm",
            _require_positive_finite_number(
                self.main_scale_division_mm, "main_scale_division_mm"
            ),
        )
        object.__setattr__(
            self,
            "pitch_mm",
            _require_positive_finite_number(self.pitch_mm, "pitch_mm"),
        )
        for field_name in ("vernier_divisions", "thimble_divisions"):
            value = getattr(self, field_name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{field_name} must be a whole number.")
            if value <= 0:
                raise ValueError(f"{field_name} must be greater than zero.")

        if self.max_range_mm is not None:
            object.__setattr__(
                self,
                "max_range_mm",
                _require_positive_finite_number(
                    self.max_range_mm, "max_range_mm"
                ),
            )

    @property
    def least_count_mm(self) -> float:
        if self.instrument is MeasurementInstrument.VERNIER_CALIPER:
            return self.main_scale_division_mm / self.vernier_divisions
        return self.pitch_mm / self.thimble_divisions

    @property
    def zero_correction_mm(self) -> float:
        """Correction added to a raw reading: the negative of zero error."""
        return -self.zero_error_mm


@dataclass(frozen=True, slots=True)
class MeasurementPrediction:
    """A student's expected measurement, committed before readings."""

    submitted_at: datetime
    predicted_value_mm: float
    explanation: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "submitted_at",
            _require_aware(self.submitted_at, "submitted_at"),
        )
        object.__setattr__(
            self,
            "predicted_value_mm",
            _require_positive_finite_number(
                self.predicted_value_mm, "predicted_value_mm"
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
                raise ValueError("confidence must be between 0 and 1.")
            object.__setattr__(self, "confidence", confidence)


@dataclass(frozen=True, slots=True)
class MeasurementReading:
    """One preserved precision reading.

    Raw scale inputs are kept separate from the derived observed and
    corrected values so the original evidence is never overwritten.
    """

    trial_number: int
    main_scale_reading_mm: float
    scale_division: int
    observed_mm: float
    zero_error_mm: float
    corrected_mm: float
    created_at: datetime
    note: str | None = None
    status: TrialStatus = TrialStatus.VALID

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "trial_number",
            _require_positive_int(self.trial_number, "trial_number"),
        )
        main = _require_finite_number(
            self.main_scale_reading_mm, "main_scale_reading_mm"
        )
        if main < 0:
            raise ValueError("main_scale_reading_mm cannot be negative.")
        if isinstance(self.scale_division, bool) or not isinstance(
            self.scale_division, int
        ):
            raise ValueError("scale_division must be a whole number.")
        if self.scale_division < 0:
            raise ValueError("scale_division cannot be negative.")

        for field_name in ("observed_mm", "zero_error_mm", "corrected_mm"):
            value = _require_finite_number(
                getattr(self, field_name), field_name
            )
            if field_name != "zero_error_mm" and value < 0:
                raise ValueError(f"{field_name} cannot be negative.")

        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(self, "note", _optional_text(self.note, "note"))
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, TrialStatus, "status"),
        )



@dataclass(frozen=True, slots=True)
class CalorimetryConfiguration:
    """Stated solution and calorimeter specification for neutralization.

    Nothing is assumed: the solution mass, its specific heat capacity and
    the calorimeter heat capacity are entered by the investigation owner.
    Reactant concentrations and volumes determine the limiting reagent.
    """

    solution_mass_g: float
    specific_heat_capacity_j_g_k: float
    acid_concentration_mol_l: float
    acid_volume_ml: float
    base_concentration_mol_l: float
    base_volume_ml: float
    calorimeter_heat_capacity_j_k: float = 0.0

    def __post_init__(self) -> None:
        for field_name in (
            "solution_mass_g",
            "specific_heat_capacity_j_g_k",
            "acid_concentration_mol_l",
            "acid_volume_ml",
            "base_concentration_mol_l",
            "base_volume_ml",
        ):
            object.__setattr__(
                self,
                field_name,
                _require_positive_finite_number(
                    getattr(self, field_name), field_name
                ),
            )

        calorimeter = _require_finite_number(
            self.calorimeter_heat_capacity_j_k,
            "calorimeter_heat_capacity_j_k",
        )
        if calorimeter < 0:
            raise ValueError(
                "calorimeter_heat_capacity_j_k cannot be negative."
            )
        object.__setattr__(
            self, "calorimeter_heat_capacity_j_k", calorimeter
        )


@dataclass(frozen=True, slots=True)
class CalorimetryPrediction:
    """A student's expected molar enthalpy, committed before mixing."""

    submitted_at: datetime
    predicted_molar_enthalpy_kj_mol: float
    explanation: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "submitted_at",
            _require_aware(self.submitted_at, "submitted_at"),
        )
        predicted = _require_finite_number(
            self.predicted_molar_enthalpy_kj_mol,
            "predicted_molar_enthalpy_kj_mol",
        )
        if predicted == 0:
            raise ValueError(
                "predicted_molar_enthalpy_kj_mol cannot be zero."
            )
        object.__setattr__(
            self, "predicted_molar_enthalpy_kj_mol", predicted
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
                raise ValueError("confidence must be between 0 and 1.")
            object.__setattr__(self, "confidence", confidence)


@dataclass(frozen=True, slots=True)
class CalorimetryObservation:
    """One preserved temperature observation.

    Only the raw initial and final temperatures are stored; every derived
    quantity (temperature change, heats, molar enthalpy) is recomputed by
    the scientific engine from these values and the locked configuration.
    """

    trial_number: int
    initial_temperature_c: float
    final_temperature_c: float
    created_at: datetime
    note: str | None = None
    status: TrialStatus = TrialStatus.VALID

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "trial_number",
            _require_positive_int(self.trial_number, "trial_number"),
        )
        for field_name in (
            "initial_temperature_c",
            "final_temperature_c",
        ):
            value = _require_finite_number(
                getattr(self, field_name), field_name
            )
            if value <= -273.15:
                raise ValueError(
                    f"{field_name} must be above absolute zero (-273.15 °C)."
                )
            object.__setattr__(self, field_name, value)
        object.__setattr__(
            self,
            "created_at",
            _require_aware(self.created_at, "created_at"),
        )
        object.__setattr__(self, "note", _optional_text(self.note, "note"))
        object.__setattr__(
            self,
            "status",
            _coerce_enum(self.status, TrialStatus, "status"),
        )


def _require_calorimetry_observations(
    value: object,
) -> tuple[CalorimetryObservation, ...]:
    observations = _require_collection(
        value, "calorimetry_observations"
    )
    for observation in observations:
        if not isinstance(observation, CalorimetryObservation):
            raise ValueError(
                "calorimetry_observations must contain "
                "CalorimetryObservation instances."
            )
    trial_numbers = [
        observation.trial_number for observation in observations
    ]
    if len(trial_numbers) != len(set(trial_numbers)):
        raise ValueError(
            "Calorimetry trial numbers must be unique within an experiment."
        )
    return observations


@dataclass(frozen=True, slots=True)
class BisectionConfiguration:
    """Student-supplied function, bracket and numerical settings.

    The expression is validated by the scientific engine's safe parser
    when the investigation runs; the model only enforces size/type
    bounds so no unbounded text reaches storage.
    """

    expression: str
    lower_bound: float
    upper_bound: float
    tolerance: float
    max_iterations: int = 50

    def __post_init__(self) -> None:
        expression = _require_non_empty_string(
            self.expression, "expression"
        )
        if len(expression) > 200:
            raise ValueError(
                "expression is too long (maximum 200 characters)."
            )
        object.__setattr__(self, "expression", expression)

        lower = _require_finite_number(self.lower_bound, "lower_bound")
        upper = _require_finite_number(self.upper_bound, "upper_bound")
        if lower >= upper:
            raise ValueError("lower_bound must be smaller than upper_bound.")
        object.__setattr__(self, "lower_bound", lower)
        object.__setattr__(self, "upper_bound", upper)

        object.__setattr__(
            self,
            "tolerance",
            _require_positive_finite_number(self.tolerance, "tolerance"),
        )

        if isinstance(self.max_iterations, bool) or not isinstance(
            self.max_iterations, int
        ):
            raise ValueError("max_iterations must be a whole number.")
        if not 1 <= self.max_iterations <= 200:
            raise ValueError(
                "max_iterations must be between 1 and 200."
            )


@dataclass(frozen=True, slots=True)
class BisectionPrediction:
    """A student's expected root, committed before running the method."""

    submitted_at: datetime
    predicted_root: float
    explanation: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "submitted_at",
            _require_aware(self.submitted_at, "submitted_at"),
        )
        object.__setattr__(
            self,
            "predicted_root",
            _require_finite_number(self.predicted_root, "predicted_root"),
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
                raise ValueError("confidence must be between 0 and 1.")
            object.__setattr__(self, "confidence", confidence)


@dataclass(frozen=True, slots=True)
class BisectionIteration:
    """One preserved halving step of the Bisection Method."""

    iteration: int
    left_endpoint: float
    right_endpoint: float
    midpoint: float
    f_left: float
    f_right: float
    f_mid: float
    interval_width: float
    error_estimate: float

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "iteration",
            _require_positive_int(self.iteration, "iteration"),
        )
        for field_name in (
            "left_endpoint",
            "right_endpoint",
            "midpoint",
            "f_left",
            "f_right",
            "f_mid",
            "interval_width",
            "error_estimate",
        ):
            object.__setattr__(
                self,
                field_name,
                _require_finite_number(
                    getattr(self, field_name), field_name
                ),
            )
        if self.left_endpoint >= self.right_endpoint:
            raise ValueError(
                "left_endpoint must be smaller than right_endpoint."
            )
        if self.interval_width < 0 or self.error_estimate < 0:
            raise ValueError("Widths cannot be negative.")


_BISECTION_STATUSES = ("converged", "max_iterations_reached")
_BISECTION_TERMINATIONS = (
    "tolerance_reached",
    "exact_root",
    "max_iterations",
    "endpoint_root",
)


@dataclass(frozen=True, slots=True)
class BisectionResult:
    """Derived outcome of one run, preserved with the aggregate."""

    root: float
    residual: float
    absolute_residual: float
    converged: bool
    convergence_status: str
    termination_reason: str
    iterations: tuple[BisectionIteration, ...]
    final_lower: float
    final_upper: float
    final_interval_width: float
    error_estimate: float

    def __post_init__(self) -> None:
        for field_name in (
            "root",
            "residual",
            "absolute_residual",
            "final_lower",
            "final_upper",
            "final_interval_width",
            "error_estimate",
        ):
            object.__setattr__(
                self,
                field_name,
                _require_finite_number(
                    getattr(self, field_name), field_name
                ),
            )
        if self.absolute_residual < 0 or self.final_interval_width < 0:
            raise ValueError("Widths cannot be negative.")
        object.__setattr__(
            self,
            "converged",
            _require_bool(self.converged, "converged"),
        )
        if self.convergence_status not in _BISECTION_STATUSES:
            raise ValueError(
                "convergence_status must be one of: "
                + ", ".join(_BISECTION_STATUSES)
                + "."
            )
        if self.termination_reason not in _BISECTION_TERMINATIONS:
            raise ValueError(
                "termination_reason must be one of: "
                + ", ".join(_BISECTION_TERMINATIONS)
                + "."
            )
        iterations = _require_collection(self.iterations, "iterations")
        for item in iterations:
            if not isinstance(item, BisectionIteration):
                raise ValueError(
                    "iterations must contain BisectionIteration instances."
                )
        numbers = [item.iteration for item in iterations]
        if len(numbers) != len(set(numbers)):
            raise ValueError("Iteration numbers must be unique.")
        object.__setattr__(self, "iterations", iterations)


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


def _require_measurement_readings(
    value: object,
) -> tuple[MeasurementReading, ...]:
    readings = _require_collection(value, "measurement_readings")
    for reading in readings:
        if not isinstance(reading, MeasurementReading):
            raise ValueError(
                "measurement_readings must contain MeasurementReading "
                "instances."
            )
    trial_numbers = [reading.trial_number for reading in readings]
    if len(trial_numbers) != len(set(trial_numbers)):
        raise ValueError(
            "Measurement trial numbers must be unique within an experiment."
        )
    return readings


def _validate_experiment_evidence(
    experiment_type: ExperimentType,
    configuration,
    measurement_configuration,
    measurement_prediction,
    measurement_readings,
    calorimetry_configuration=None,
    calorimetry_prediction=None,
    calorimetry_observations=(),
    bisection_configuration=None,
    bisection_prediction=None,
    bisection_result=None,
) -> None:
    """Enforce one coherent evidence shape per experiment type.

    Pendulum experiments keep their original contract exactly; every other
    experiment type must never carry pendulum configuration or trials, and
    the measurement, calorimetry and bisection evidence shapes are
    mutually exclusive.
    """
    has_measurement = (
        measurement_configuration is not None
        or measurement_prediction is not None
        or bool(measurement_readings)
    )
    has_calorimetry = (
        calorimetry_configuration is not None
        or calorimetry_prediction is not None
        or bool(calorimetry_observations)
    )
    has_bisection = (
        bisection_configuration is not None
        or bisection_prediction is not None
        or bisection_result is not None
    )

    if experiment_type is ExperimentType.PENDULUM:
        if not isinstance(configuration, PendulumConfiguration):
            raise ValueError(
                "configuration must be a PendulumConfiguration for "
                "pendulum experiments."
            )
        if has_measurement:
            raise ValueError(
                "Pendulum experiments cannot carry measurement evidence."
            )
        if has_calorimetry:
            raise ValueError(
                "Pendulum experiments cannot carry calorimetry evidence."
            )
        if has_bisection:
            raise ValueError(
                "Pendulum experiments cannot carry bisection evidence."
            )
        return

    if configuration is not None:
        raise ValueError(
            "This experiment type does not use a pendulum configuration."
        )

    if experiment_type is ExperimentType.SOLUTION_CALORIMETRY:
        if has_measurement:
            raise ValueError(
                "Calorimetry experiments cannot carry precision "
                "measurement evidence."
            )
        if has_bisection:
            raise ValueError(
                "Calorimetry experiments cannot carry bisection evidence."
            )
        if (
            calorimetry_configuration is not None
            and not isinstance(
                calorimetry_configuration, CalorimetryConfiguration
            )
        ):
            raise ValueError(
                "calorimetry_configuration must be a "
                "CalorimetryConfiguration or None."
            )
        if (
            calorimetry_prediction is not None
            and not isinstance(
                calorimetry_prediction, CalorimetryPrediction
            )
        ):
            raise ValueError(
                "calorimetry_prediction must be a CalorimetryPrediction "
                "or None."
            )
        _require_calorimetry_observations(calorimetry_observations)
        return

    if experiment_type is ExperimentType.BISECTION_METHOD:
        if has_measurement:
            raise ValueError(
                "Bisection experiments cannot carry precision "
                "measurement evidence."
            )
        if has_calorimetry:
            raise ValueError(
                "Bisection experiments cannot carry calorimetry evidence."
            )
        if (
            bisection_configuration is not None
            and not isinstance(
                bisection_configuration, BisectionConfiguration
            )
        ):
            raise ValueError(
                "bisection_configuration must be a "
                "BisectionConfiguration or None."
            )
        if (
            bisection_prediction is not None
            and not isinstance(bisection_prediction, BisectionPrediction)
        ):
            raise ValueError(
                "bisection_prediction must be a BisectionPrediction or None."
            )
        if (
            bisection_result is not None
            and not isinstance(bisection_result, BisectionResult)
        ):
            raise ValueError(
                "bisection_result must be a BisectionResult or None."
            )
        return

    if not isinstance(measurement_configuration, MeasurementConfiguration):
        raise ValueError(
            "measurement_configuration is required for measurement "
            "experiments."
        )
    if (
        measurement_prediction is not None
        and not isinstance(measurement_prediction, MeasurementPrediction)
    ):
        raise ValueError(
            "measurement_prediction must be a MeasurementPrediction or None."
        )
    if has_calorimetry:
        raise ValueError(
            "Precision measurement experiments cannot carry calorimetry "
            "evidence."
        )
    if has_bisection:
        raise ValueError(
            "Precision measurement experiments cannot carry bisection "
            "evidence."
        )



@dataclass(frozen=True, slots=True)
class ExperimentEvidenceSnapshot:
    """Immutable evidence captured from an experiment revision."""

    title: str
    configuration: PendulumConfiguration | None
    prediction: PredictionEvidence | None = None
    simulation: SimulationProvenance | None = None
    theory: TheoryProvenance | None = None
    trials: tuple[TrialEvidence, ...] = ()
    explanation: str | None = None
    experiment_type: ExperimentType = ExperimentType.PENDULUM
    measurement_configuration: MeasurementConfiguration | None = None
    measurement_prediction: MeasurementPrediction | None = None
    measurement_readings: tuple[MeasurementReading, ...] = ()
    calorimetry_configuration: CalorimetryConfiguration | None = None
    calorimetry_prediction: CalorimetryPrediction | None = None
    calorimetry_observations: tuple[CalorimetryObservation, ...] = ()
    bisection_configuration: BisectionConfiguration | None = None
    bisection_prediction: BisectionPrediction | None = None
    bisection_result: BisectionResult | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "title",
            _require_non_empty_string(self.title, "title"),
        )
        object.__setattr__(
            self,
            "experiment_type",
            _coerce_enum(self.experiment_type, ExperimentType, "experiment_type"),
        )
        object.__setattr__(
            self,
            "measurement_readings",
            _require_measurement_readings(self.measurement_readings),
        )
        object.__setattr__(
            self,
            "calorimetry_observations",
            _require_calorimetry_observations(
                self.calorimetry_observations
            ),
        )
        _validate_experiment_evidence(
            self.experiment_type,
            self.configuration,
            self.measurement_configuration,
            self.measurement_prediction,
            self.measurement_readings,
            self.calorimetry_configuration,
            self.calorimetry_prediction,
            self.calorimetry_observations,
            self.bisection_configuration,
            self.bisection_prediction,
            self.bisection_result,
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
    configuration: PendulumConfiguration | None
    created_at: datetime
    updated_at: datetime
    prediction: PredictionEvidence | None = None
    simulation: SimulationProvenance | None = None
    theory: TheoryProvenance | None = None
    trials: tuple[TrialEvidence, ...] = ()
    explanation: str | None = None
    status: ExperimentStatus = ExperimentStatus.DRAFT
    revision_number: int = 1
    experiment_type: ExperimentType = ExperimentType.PENDULUM
    measurement_configuration: MeasurementConfiguration | None = None
    measurement_prediction: MeasurementPrediction | None = None
    measurement_readings: tuple[MeasurementReading, ...] = ()
    calorimetry_configuration: CalorimetryConfiguration | None = None
    calorimetry_prediction: CalorimetryPrediction | None = None
    calorimetry_observations: tuple[CalorimetryObservation, ...] = ()
    bisection_configuration: BisectionConfiguration | None = None
    bisection_prediction: BisectionPrediction | None = None
    bisection_result: BisectionResult | None = None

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
        object.__setattr__(
            self,
            "experiment_type",
            _coerce_enum(self.experiment_type, ExperimentType, "experiment_type"),
        )
        object.__setattr__(
            self,
            "measurement_readings",
            _require_measurement_readings(self.measurement_readings),
        )
        object.__setattr__(
            self,
            "calorimetry_observations",
            _require_calorimetry_observations(
                self.calorimetry_observations
            ),
        )
        _validate_experiment_evidence(
            self.experiment_type,
            self.configuration,
            self.measurement_configuration,
            self.measurement_prediction,
            self.measurement_readings,
            self.calorimetry_configuration,
            self.calorimetry_prediction,
            self.calorimetry_observations,
            self.bisection_configuration,
            self.bisection_prediction,
            self.bisection_result,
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
