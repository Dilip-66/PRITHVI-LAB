"""Request/response schemas for Bisection Method experiments."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BisectionConfigurationRequest(StrictSchema):
    expression: Annotated[str, Field(min_length=1, max_length=200)]
    lower_bound: Annotated[float, Field(allow_inf_nan=False)]
    upper_bound: Annotated[float, Field(allow_inf_nan=False)]
    tolerance: Annotated[float, Field(gt=0, le=1)]
    max_iterations: Annotated[int, Field(ge=1, le=200)] = 50

    @field_validator("expression")
    @classmethod
    def normalize_expression(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Function expression cannot be empty.")
        return normalized


class BisectionCreateRequest(StrictSchema):
    title: Annotated[str, Field(min_length=1, max_length=160)] = (
        "Bisection Method Investigation"
    )
    configuration: BisectionConfigurationRequest | None = None


class BisectionPredictionRequest(StrictSchema):
    predicted_root: Annotated[float, Field(allow_inf_nan=False)]
    explanation: Annotated[str, Field(max_length=1000)] | None = None
    confidence: Annotated[float, Field(ge=0, le=1)] | None = None


class BisectionRunRequest(StrictSchema):
    """Run the bisection method with the given (or saved) configuration."""

    expression: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    lower_bound: Annotated[float, Field(allow_inf_nan=False)] | None = None
    upper_bound: Annotated[float, Field(allow_inf_nan=False)] | None = None
    tolerance: Annotated[float, Field(gt=0, le=1)] | None = None
    max_iterations: Annotated[int, Field(ge=1, le=200)] | None = None

    @field_validator("expression")
    @classmethod
    def normalize_expression(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Function expression cannot be empty.")
        return normalized


class BisectionConfigurationView(BaseModel):
    expression: str
    lower_bound: float
    upper_bound: float
    tolerance: float
    max_iterations: int


class BisectionPredictionView(BaseModel):
    submitted_at: datetime
    predicted_root: float
    explanation: str | None = None
    confidence: float | None = None


class BisectionIterationView(BaseModel):
    iteration: int
    left_endpoint: float
    right_endpoint: float
    midpoint: float
    f_left: float
    f_right: float
    f_mid: float
    interval_width: float
    error_estimate: float


class BisectionResultView(BaseModel):
    root: float
    residual: float
    absolute_residual: float
    converged: bool
    convergence_status: str
    termination_reason: str
    iterations: list[BisectionIterationView] = Field(default_factory=list)
    final_lower: float
    final_upper: float
    final_interval_width: float
    error_estimate: float


class BisectionExperimentResponse(BaseModel):
    id: UUID
    group_id: UUID
    title: str
    experiment_type: str
    status: str
    revision_number: int
    configuration: BisectionConfigurationView | None = None
    prediction: BisectionPredictionView | None = None
    result: BisectionResultView | None = None
    explanation: str | None = None
    created_at: datetime
    updated_at: datetime


class BisectionExplanationRequest(StrictSchema):
    explanation: Annotated[str, Field(min_length=1, max_length=4000)]

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Explanation cannot be empty.")
        return normalized
