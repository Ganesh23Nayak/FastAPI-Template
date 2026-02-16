"""
Pydantic schemas for Dataset model.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class DatasetBase(BaseModel):
    """Base schema for Dataset."""

    name: str = Field(..., description="Dataset name", min_length=1, max_length=255)


class DatasetCreate(DatasetBase):
    """Schema for creating a dataset (project_id and raw_csv_path set by service)."""

    pass


class DatasetResponse(DatasetBase):
    """Schema for dataset response."""

    id: UUID = Field(..., description="Dataset ID")
    project_id: UUID = Field(..., description="Project ID")
    raw_csv_path: str = Field(..., description="Path to raw CSV in storage")
    parquet_path: Optional[str] = Field(None, description="Path to parquet in storage")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}
