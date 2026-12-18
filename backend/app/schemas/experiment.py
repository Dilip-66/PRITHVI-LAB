
from datetime import datetime
from enum import Enum
from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


PositiveFiniteFloat = Annotated[
    float,
    Field(gt=0, allow_inf_nan=False, strict=True),
]

PositiveInteger = Annotated[
    int,
    Field(gt=0, strict=True),
]


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    REVIEWED = "reviewed"


class StrictSchema(BaseModel):
    """Base schema that rejects undeclared fields."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
    )


class PendulumConfiguration(StrictSchema):
    """Physical and simulation configuration for a pendulum investigation."""

    length_m: PositiveFiniteFloat
    gravity_m_s2: PositiveFiniteFloat = 9.81
    release_angle_deg: Annotated[
        float,
        Field(gt=0, le=90, allow_inf_nan=False, strict=True),
    ] = 10.0


class PredictionSubmission(StrictSchema):
    """A student's prediction and/or reasoning before the investigation."""

    predicted_period_s: PositiveFiniteFloat | None = None
    reasoning: Annotated[str, Field(min_length=1, max_length=1000)] | None = None

    @field_validator("reasoning")
    @classmethod
    def normalize_reasoning(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        if not normalized:
            raise ValueError("Reasoning cannot contain only whitespace.")

        return normalized

    @model_validator(mode="after")
    def require_prediction_or_reasoning(self):
        if self.predicted_period_s is None and self.reasoning is None:
            raise ValueError(
                "Provide a predicted period, reasoning, or both."
            )

        return self


class TrialMeasurement(StrictSchema):
    """One physical trial; measured_time_s is the total time for N oscillations."""

    trial_number: PositiveInteger
    oscillations_count: PositiveInteger
    measured_time_s: PositiveFiniteFloat
    observation_note: Annotated[str, Field(max_length=500)] | None = None

    @field_validator("observation_note")
    @classmethod
    def normalize_observation_note(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None


class ExperimentCreateRequest(StrictSchema):
    """Input used to create a new pendulum investigation."""

    title: Annotated[str, Field(min_length=1, max_length=120)] = (
        "Simple Pendulum Investigation"
    )
    group_label: Annotated[str, Field(max_length=80)] | None = None
    configuration: PendulumConfiguration

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Experiment title cannot be empty.")

        return normalized

    @field_validator("group_label")
    @classmethod
    def normalize_group_label(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None


class ExperimentRecord(StrictSchema):
    """Complete experiment representation returned by the backend."""

    id: UUID
    title: Annotated[str, Field(min_length=1, max_length=120)]
    status: ExperimentStatus
    configuration: PendulumConfiguration

    group_label: Annotated[str, Field(max_length=80)] | None = None
    prediction: PredictionSubmission | None = None

    simulated_period_s: PositiveFiniteFloat | None = None
    trials: list[TrialMeasurement] = Field(default_factory=list)

    explanation: Annotated[str, Field(max_length=2000)] | None = None

    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at")
    @classmethod
    def require_timezone_aware_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Experiment timestamps must include a timezone.")

        return value

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()
        return normalized or None

    @model_validator(mode="after")
    def validate_trial_numbers(self):
        trial_numbers = [trial.trial_number for trial in self.trials]

        if len(trial_numbers) != len(set(trial_numbers)):
            raise ValueError(
                "Trial numbers must be unique within an experiment."
            )

        return self

    @model_validator(mode="after")
    def validate_timestamps(self):
        if self.updated_at < self.created_at:
            raise ValueError(
                "Updated timestamp cannot precede creation timestamp."
            )

        return self
