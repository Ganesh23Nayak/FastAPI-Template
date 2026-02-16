"""
Pydantic schemas for Project model.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectBase(BaseModel):
    """Base schema for Project."""

    name: str = Field(..., description="Project name", min_length=1, max_length=255)


class ProjectCreate(ProjectBase):
    """Schema for creating a project (user_id set from current user)."""

    pass


class ProjectUpdate(BaseModel):
    """Schema for updating a project (all fields optional)."""

    name: Optional[str] = Field(None, description="Project name", min_length=1, max_length=255)


class ProjectResponse(ProjectBase):
    """Schema for project response."""

    id: UUID = Field(..., description="Project ID")
    user_id: UUID = Field(..., description="Owner user ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    """Schema for list of projects."""

    projects: List[ProjectResponse] = Field(..., description="List of projects")
    total: int = Field(..., description="Total count")


class ProjectWithDatasetResponse(BaseModel):
    """Response when creating a project with dataset (name + file in one request)."""

    project: ProjectResponse = Field(..., description="Created project")
    dataset: "DatasetResponse" = Field(..., description="Created dataset (file saved to storage)")


def _resolve_project_with_dataset_response() -> None:
    """Resolve forward reference for DatasetResponse (call after dataset schema is loaded)."""
    from app.schemas.dataset import DatasetResponse
    ProjectWithDatasetResponse.model_rebuild()
