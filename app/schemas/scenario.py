"""
Pydantic schemas for Scenario model.
"""
from datetime import date, datetime
from typing import Optional, List, Any
from uuid import UUID

from pydantic import BaseModel, Field


class ScenarioBase(BaseModel):
    """Base schema for Scenario."""

    status: str = Field("active", description="Scenario state: active or inactive", max_length=20)
    name: str = Field(..., description="Scenario name", max_length=255)
    granularity: str = Field(..., description="Granularity", max_length=100)
    event: str = Field(..., description="Event", max_length=100)
    test_control_flag: str = Field(..., description="Test/control flag", max_length=100)
    measured_metric: str = Field(..., description="Measured metric", max_length=100)

    event_date: date = Field(..., description="Event date")
    analysis_pre_period_start: date = Field(..., description="Analysis pre-period start")
    analysis_post_period_end: date = Field(..., description="Analysis post-period end")

    matching_method: str = Field(..., description="Matching method", max_length=100)
    control_id_matches: Optional[int] = Field(None, description="Control ID matches (1-10)")
    limit_repetitions_enabled: bool = Field(False, description="Limit repetitions enabled")
    limit_repetitions_value: Optional[int] = Field(None, description="Limit repetitions value")

    numeric_matching_vars: Optional[List[str]] = Field(None, description="Numeric matching variables")
    categorical_matching_vars: Optional[List[str]] = Field(None, description="Categorical matching variables")
    reporting_segments: Optional[List[str]] = Field(None, description="Reporting segments")
    numerical_month_selection_vars: Optional[List[str]] = Field(None, description="Numerical month selection variables")
    aggregated_matching_vars: Optional[List[str]] = Field(None, description="Aggregated matching variables")

    month_on_month_config: Optional[dict[str, Any]] = Field(None, description="Month-on-month config (JSONB)")
    aggregated_months_config: Optional[dict[str, Any]] = Field(None, description="Aggregated months config (JSONB)")
    final_matching_vars: Optional[dict[str, Any]] = Field(None, description="Final matching vars config (JSONB)")


class ScenarioCreate(ScenarioBase):
    """Schema for creating a scenario."""

    project_id: UUID = Field(..., description="Project ID")


class ScenarioUpdate(BaseModel):
    """Schema for updating a scenario (all fields optional)."""

    status: Optional[str] = Field(None, description="Scenario state", max_length=20)
    name: Optional[str] = Field(None, description="Scenario name", max_length=255)
    granularity: Optional[str] = Field(None, description="Granularity", max_length=100)
    event: Optional[str] = Field(None, description="Event", max_length=100)
    test_control_flag: Optional[str] = Field(None, description="Test/control flag", max_length=100)
    measured_metric: Optional[str] = Field(None, description="Measured metric", max_length=100)

    event_date: Optional[date] = Field(None, description="Event date")
    analysis_pre_period_start: Optional[date] = Field(None, description="Analysis pre-period start")
    analysis_post_period_end: Optional[date] = Field(None, description="Analysis post-period end")

    matching_method: Optional[str] = Field(None, description="Matching method", max_length=100)
    control_id_matches: Optional[int] = Field(None, description="Control ID matches (1-10)")
    limit_repetitions_enabled: Optional[bool] = Field(None, description="Limit repetitions enabled")
    limit_repetitions_value: Optional[int] = Field(None, description="Limit repetitions value")

    numeric_matching_vars: Optional[List[str]] = Field(None, description="Numeric matching variables")
    categorical_matching_vars: Optional[List[str]] = Field(None, description="Categorical matching variables")
    reporting_segments: Optional[List[str]] = Field(None, description="Reporting segments")
    numerical_month_selection_vars: Optional[List[str]] = Field(None, description="Numerical month selection variables")
    aggregated_matching_vars: Optional[List[str]] = Field(None, description="Aggregated matching variables")

    month_on_month_config: Optional[dict[str, Any]] = Field(None, description="Month-on-month config (JSONB)")
    aggregated_months_config: Optional[dict[str, Any]] = Field(None, description="Aggregated months config (JSONB)")
    final_matching_vars: Optional[dict[str, Any]] = Field(None, description="Final matching vars config (JSONB)")


class ScenarioResponse(ScenarioBase):
    """Schema for scenario response."""

    id: UUID = Field(..., description="Scenario ID")
    project_id: UUID = Field(..., description="Project ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ScenarioListResponse(BaseModel):
    """Schema for list of scenarios."""

    scenarios: List[ScenarioResponse] = Field(..., description="List of scenarios")
    total: int = Field(..., description="Total count")
