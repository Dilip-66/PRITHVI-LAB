"""Request/response schemas for solution calorimetry experiments."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CalorimetryConfigurationRequest(StrictSchema):
    solution_mass_g: Annotated[float, Field(gt=0, le=100000)]
    specific_heat_capacity_j_g_k: Annotated[float, Field(gt=0, le=100)]
    calorimeter_heat_capacity_j_k: Annotated[
        float, Field(ge=0, le=100000)
    ] = 0.0
    acid_concentration_mol_l: Annotated[float, Field(gt=0, le=100)]
    acid_volume_ml: Annotated[float, Field(gt=0, le=100000)]
    base_concentration_mol_l: Annotated[float, Field(gt=0, le=100)]
    base_volume_ml: Annotated[float, Field(gt=0, le=100000)]


class CalorimetryCreateRequest(StrictSchema):
    title: Annotated[str, Field(min_length=1, max_length=160)] = (
        "Solution Calorimetry Investigation"
    )
    configuration: CalorimetryConfigurationRequest | None = None


class CalorimetryConfigurationPayload(StrictSchema):
    """Partial specification update before any observation exists."""

    solution_mass_g: Annotated[float, Field(gt=0, le=100000)] | None = None
    specific_heat_capacity_j_g_k: (
        Annotated[float, Field(gt=0, le=100)] | None
    ) = None
    calorimeter_heat_capacity_j_k: (
        Annotated[float, Field(ge=0, le=100000)] | None
    ) = None
    acid_concentration_mol_l: (
        Annotated[float, Field(gt=0, le=100)] | None
    ) = None
    acid_volume_ml: Annotated[float, Field(gt=0, le=100000)] | None = None
    base_concentration_mol_l: (
        Annotated[float, Field(gt=0, le=100)] | None
    ) = None
    base_volume_ml: Annotated[float, Field(gt=0, le=100000)] | None = None


class CalorimetryPredictionRequest(StrictSchema):
    predicted_molar_enthalpy_kj_mol: Annotated[
        float, Field(allow_inf_nan=False)
    ]
    explanation: Annotated[str, Field(max_length=1000)] | None = None
    confidence: Annotated[float, Field(ge=0, le=1)] | None = None


class CalorimetryObservationRequest(StrictSchema):
    initial_temperature_c: Annotated[float, Field(gt=-273.15, le=1000)]
    final_temperature_c: Annotated[float, Field(gt=-273.15, le=1000)]
    trial_number: Annotated[int, Field(gt=0)] | None = None
    note: Annotated[str, Field(max_length=500)] | None = None


class CalorimetryConfigurationView(BaseModel):
    solution_mass_g: float
    specific_heat_capacity_j_g_k: float
    calorimeter_heat_capacity_j_k: float
    acid_concentration_mol_l: float
    acid_volume_ml: float
    base_concentration_mol_l: float
    base_volume_ml: float
    acid_mol: float
    base_mol: float
    limiting_reagent: str
    moles_neutralized_mol: float


class CalorimetryPredictionView(BaseModel):
    submitted_at: datetime
    predicted_molar_enthalpy_kj_mol: float
    explanation: str | None = None
    confidence: float | None = None


class CalorimetryObservationView(BaseModel):
    trial_number: int
    initial_temperature_c: float
    final_temperature_c: float
    delta_t_c: float
    status: str
    note: str | None = None
    created_at: datetime


class CalorimetryExperimentResponse(BaseModel):
    id: UUID
    group_id: UUID
    title: str
    experiment_type: str
    status: str
    revision_number: int
    configuration: CalorimetryConfigurationView | None = None
    prediction: CalorimetryPredictionView | None = None
    observations: list[CalorimetryObservationView] = Field(
        default_factory=list
    )
    explanation: str | None = None
    created_at: datetime
    updated_at: datetime


class CalorimetryExplanationRequest(StrictSchema):
    explanation: Annotated[str, Field(min_length=1, max_length=4000)]

    @field_validator("explanation")
    @classmethod
    def normalize_explanation(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Explanation cannot be empty.")
        return normalized
