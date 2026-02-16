"""
Pydantic schemas for ScenarioResult and related models (Segment, Parameter, TrendData).
"""
from decimal import Decimal
from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field


# --- ScenarioResultSegment ---


class ScenarioResultSegmentBase(BaseModel):
    """Base schema for scenario result segment."""

    segment_name: str = Field(..., description="Segment name", max_length=255)
    tests_count: Optional[int] = Field(None, description="Tests count")
    controls_count: Optional[int] = Field(None, description="Controls count")
    lift_pct: Optional[Decimal] = Field(None, description="Lift percentage")
    p_value: Optional[Decimal] = Field(None, description="P-value")
    test_ids_before: Optional[int] = Field(None, description="Test IDs before")
    test_ids_after: Optional[int] = Field(None, description="Test IDs after")
    control_ids_before: Optional[int] = Field(None, description="Control IDs before")
    control_ids_after: Optional[int] = Field(None, description="Control IDs after")
    test_pre: Optional[Decimal] = Field(None, description="Test pre")
    test_post: Optional[Decimal] = Field(None, description="Test post")
    control_pre: Optional[Decimal] = Field(None, description="Control pre")
    control_post: Optional[Decimal] = Field(None, description="Control post")
    double_diff: Optional[Decimal] = Field(None, description="Double difference")


class ScenarioResultSegmentCreate(ScenarioResultSegmentBase):
    """Schema for creating a scenario result segment."""

    scenario_result_id: UUID = Field(..., description="Scenario result ID")


class ScenarioResultSegmentResponse(ScenarioResultSegmentBase):
    """Schema for scenario result segment response."""

    id: UUID = Field(..., description="Segment ID")
    scenario_result_id: UUID = Field(..., description="Scenario result ID")

    model_config = {"from_attributes": True}


# --- ScenarioResultParameter ---


class ScenarioResultParameterBase(BaseModel):
    """Base schema for scenario result parameter."""

    segment_name: Optional[str] = Field(None, description="Segment name", max_length=255)
    parameter_name: str = Field(..., description="Parameter name", max_length=255)
    test_value: Optional[Decimal] = Field(None, description="Test value")
    control_value: Optional[Decimal] = Field(None, description="Control value")


class ScenarioResultParameterCreate(ScenarioResultParameterBase):
    """Schema for creating a scenario result parameter."""

    scenario_result_id: UUID = Field(..., description="Scenario result ID")


class ScenarioResultParameterResponse(ScenarioResultParameterBase):
    """Schema for scenario result parameter response."""

    id: UUID = Field(..., description="Parameter ID")
    scenario_result_id: UUID = Field(..., description="Scenario result ID")

    model_config = {"from_attributes": True}


# --- ScenarioTrendData ---


class ScenarioTrendDataBase(BaseModel):
    """Base schema for scenario trend data."""

    segment_name: Optional[str] = Field(None, description="Segment name", max_length=255)
    period: str = Field(..., description="Period", max_length=100)
    group_type: str = Field(..., description="Group type", max_length=50)
    metric_name: str = Field(..., description="Metric name", max_length=100)
    value: Optional[Decimal] = Field(None, description="Value")


class ScenarioTrendDataCreate(ScenarioTrendDataBase):
    """Schema for creating scenario trend data."""

    scenario_result_id: UUID = Field(..., description="Scenario result ID")


class ScenarioTrendDataResponse(ScenarioTrendDataBase):
    """Schema for scenario trend data response."""

    id: UUID = Field(..., description="Trend data ID")
    scenario_result_id: UUID = Field(..., description="Scenario result ID")

    model_config = {"from_attributes": True}


# --- ScenarioResult ---


class ScenarioResultBase(BaseModel):
    """Base schema for scenario result."""

    status: str = Field(..., description="Run status: pending, queued, running, completed, failed, canceled", max_length=50)
    lift_pct: Optional[Decimal] = Field(None, description="Lift percentage")
    p_value: Optional[Decimal] = Field(None, description="P-value")
    execution_time_secs: Optional[Decimal] = Field(None, description="Execution time in seconds")
    started_at: Optional[datetime] = Field(None, description="Started at")
    completed_at: Optional[datetime] = Field(None, description="Completed at")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class ScenarioResultCreate(ScenarioResultBase):
    """Schema for creating a scenario result."""

    scenario_id: UUID = Field(..., description="Scenario ID")


class ScenarioResultUpdate(BaseModel):
    """Schema for updating a scenario result (all fields optional)."""

    status: Optional[str] = Field(None, description="Run status", max_length=50)
    lift_pct: Optional[Decimal] = Field(None, description="Lift percentage")
    p_value: Optional[Decimal] = Field(None, description="P-value")
    execution_time_secs: Optional[Decimal] = Field(None, description="Execution time in seconds")
    started_at: Optional[datetime] = Field(None, description="Started at")
    completed_at: Optional[datetime] = Field(None, description="Completed at")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class ScenarioResultResponse(ScenarioResultBase):
    """Schema for scenario result response with optional nested relations."""

    id: UUID = Field(..., description="Scenario result ID")
    scenario_id: UUID = Field(..., description="Scenario ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    segments: List[ScenarioResultSegmentResponse] = Field(
        default_factory=list,
        description="Per-segment summary data",
    )
    parameters: List[ScenarioResultParameterResponse] = Field(
        default_factory=list,
        description="Parameters (test/control values per segment)",
    )
    trend_data: List[ScenarioTrendDataResponse] = Field(
        default_factory=list,
        description="Trend chart data",
    )

    model_config = {"from_attributes": True}


class ScenarioResultListResponse(BaseModel):
    """Schema for list of scenario results."""

    results: List[ScenarioResultResponse] = Field(..., description="List of scenario results")
    total: int = Field(..., description="Total count")
