"""Request/response schemas for precision measurement experiments."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

InstrumentKind = Literal["vernier_caliper", "micrometer"]


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MeasurementConfigurationRequest(StrictSchema):
    instrument: InstrumentKind
    unit: Literal["mm", "cm"] = "mm"
    zero_error_mm: Annotated[float, Field(ge=-1, le=1, allow_inf_nan=False)] = 0.0
    main_scale_division_mm: Annotated[float, Field(gt=0, le=10)] = 1.0
    vernier_divisions: Annotated[int, Field(gt=0, le=200)] = 50
    pitch_mm: Annotated[float, Field(gt=0, le=10)] = 0.5
    thimble_divisions: Annotated[int, Field(gt=0, le=200)] = 50
    max_range_mm: Annotated[float, Field(gt=0, le=1000)] | None = None


class MeasurementCreateRequest(StrictSchema):
    title: Annotated[str, Field(min_length=1, max_length=160)] = (
        "Precision Measurement Investigation"
    )
    configuration: MeasurementConfigurationRequest


class MeasurementConfigurationPayload(StrictSchema):
    """Partial instrument-specification update before any reading."""

    unit: Literal["mm", "cm"] | None = None
    zero_error_mm: Annotated[float, Field(ge=-1, le=1)] | None = None
    main_scale_division_mm: Annotated[float, Field(gt=0, le=10)] | None = None
    vernier_divisions: Annotated[int, Field(gt=0, le=200)] | None = None
    pitch_mm: Annotated[float, Field(gt=0, le=10)] | None = None
    thimble_divisions: Annotated[int, Field(gt=0, le=200)] | None = None
    max_range_mm: Annotated[float, Field(gt=0, le=1000)] | None = None


class MeasurementReadingRequest(StrictSchema):
    main_scale_reading_mm: Annotated[float, Field(ge=0, le=1000)]
    scale_division: Annotated[int, Field(ge=0, le=199)]
    trial_number: Annotated[int, Field(gt=0)] | None = None
    note: Annotated[str, Field(max_length=500)] | None = None


class MeasurementPredictionRequest(StrictSchema):
    predicted_value_mm: Annotated[float, Field(gt=0, le=1000)]
    explanation: Annotated[str, Field(max_length=1000)] | None = None
    confidence: Annotated[float, Field(ge=0, le=1)] | None = None


class MeasurementConfigurationView(BaseModel):
    instrument: str
    unit: str
    zero_error_mm: float
    zero_correction_mm: float
    least_count_mm: float
    main_scale_division_mm: float
    vernier_divisions: int
    pitch_mm: float
    thimble_divisions: int
    max_range_mm: float | None = None


class MeasurementPredictionView(BaseModel):
    submitted_at: datetime
    predicted_value_mm: float
    explanation: str | None = None
    confidence: float | None = None


class MeasurementReadingView(BaseModel):
    trial_number: int
    main_scale_reading_mm: float
    scale_division: int
    observed_mm: float
    zero_error_mm: float
    corrected_mm: float
    status: str
    note: str | None = None
    created_at: datetime


class MeasurementExperimentResponse(BaseModel):
    id: UUID
    group_id: UUID
    title: str
    experiment_type: str
    status: str
    revision_number: int
    configuration: MeasurementConfigurationView
    prediction: MeasurementPredictionView | None = None
    trials: list[MeasurementReadingView] = Field(default_factory=list)
    explanation: str | None = None
    created_at: datetime
    updated_at: datetime


class MeasurementExplanationRequest(StrictSchema):
    explanation: Annotated[str, Field(min_length=1, max_length=4000)]

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Explanation cannot be empty.")
        return normalized
