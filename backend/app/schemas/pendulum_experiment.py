"""Request and response schemas for the Simple Pendulum workflow."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

PositiveFloat = Annotated[
    float,
    Field(gt=0, allow_inf_nan=False, strict=True),
]

PositiveInt = Annotated[int, Field(gt=0, strict=True)]

NonNegativeFloat = Annotated[
    float,
    Field(ge=0, allow_inf_nan=False, strict=True),
]

ExplanationText = Annotated[str, Field(min_length=1, max_length=2000)]


class StrictSchema(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )


class PendulumCreateRequest(StrictSchema):
    title: Annotated[str, Field(min_length=1, max_length=120)] = (
        "Simple Pendulum Investigation"
    )
    length_m: PositiveFloat
    gravity_m_s2: PositiveFloat = 9.81
    release_angle_deg: Annotated[
        float,
        Field(gt=0, le=90, allow_inf_nan=False, strict=True),
    ] = 10.0

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Title cannot be empty.")

        return normalized


class PredictionRequest(StrictSchema):
    """A student's committed prediction before experimenting.

    At least one of ``predicted_period_s`` and ``explanation`` must be
    provided; a bare confidence score is not a prediction.
    """

    predicted_period_s: PositiveFloat | None = None
    explanation: Annotated[str, Field(min_length=1, max_length=1000)] | None = None
    confidence: Annotated[
        float,
        Field(ge=0, le=1, allow_inf_nan=False, strict=True),
    ] | None = None

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        if not normalized:
            raise ValueError("Explanation cannot be only whitespace.")

        return normalized

    @model_validator(mode="after")
    def require_period_or_explanation(self):
        if (
            self.predicted_period_s is None
            and self.explanation is None
        ):
            raise ValueError(
                "Provide a predicted period, an explanation, or both."
            )

        return self


class TrialRequest(StrictSchema):
    """One physical trial entered by the student.

    ``measured_time_s`` is the total time for ``oscillations_count``
    oscillations, exactly as the student measured it. The backend
    derives the trial period from these real measurements.
    """

    trial_number: PositiveInt | None = None
    oscillations_count: PositiveInt
    measured_time_s: PositiveFloat
    observation_note: Annotated[str, Field(max_length=500)] | None = None

    @field_validator("observation_note")
    @classmethod
    def normalize_observation_note(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None


class ExplanationRequest(StrictSchema):
    explanation: ExplanationText

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Explanation cannot be only whitespace.")

        return normalized


class SubmitRequest(StrictSchema):
    """Optional reason recorded with the submission revision."""

    reason: Annotated[str, Field(min_length=1, max_length=280)] | None = None

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None


class PendulumConfigurationView(StrictSchema):
    length_m: PositiveFloat
    gravity_m_s2: PositiveFloat = 9.81
    release_angle_deg: float


class PredictionView(StrictSchema):
    submitted_at: datetime
    predicted_period_s: PositiveFloat | None = None
    explanation: str | None = None
    confidence: float | None = None


class TrialView(StrictSchema):
    trial_number: PositiveInt
    entered_length: PositiveFloat
    length_unit: str
    entered_time: PositiveFloat
    time_unit: str
    oscillations_count: PositiveInt
    calculated_period_s: PositiveFloat | None = None
    status: str
    has_issue: bool
    issue_note: str | None = None
    created_at: datetime


class TheoryView(StrictSchema):
    theoretical_period_s: PositiveFloat
    model_name: str
    model_version: str
    created_at: datetime | None = None
    assumptions: tuple[str, ...] = ()


class PendulumExperimentResponse(StrictSchema):
    """Complete student-facing view of a pendulum experiment."""

    id: UUID
    group_id: UUID
    title: str
    status: str
    revision_number: PositiveInt
    configuration: PendulumConfigurationView
    prediction: PredictionView | None = None
    theory: TheoryView | None = None
    trials: list[TrialView] = Field(default_factory=list)
    explanation: str | None = None
    created_at: datetime
    updated_at: datetime


class PendulumResults(StrictSchema):
    """Statistics computed exclusively from real measured trials."""

    experiment_id: UUID
    theoretical_period_s: PositiveFloat
    number_of_trials: PositiveInt
    trial_periods_s: list[PositiveFloat]
    average_period_s: PositiveFloat
    frequency_hz: PositiveFloat
    standard_deviation_s: NonNegativeFloat | None = None
    standard_error_s: NonNegativeFloat | None = None
    relative_uncertainty_percent: NonNegativeFloat | None = None
    absolute_difference_s: NonNegativeFloat | None = None
    percentage_error_percent: NonNegativeFloat | None = None
    prediction_absolute_error_s: NonNegativeFloat | None = None
    prediction_percentage_error_percent: NonNegativeFloat | None = None
