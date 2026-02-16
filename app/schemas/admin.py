"""
Pydantic schemas for admin user management.
"""
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from app.schemas.role import RoleResponse


class AdminCreateUserRequest(BaseModel):
    """Request body for admin creating a user."""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=6, description="Password (min 6 characters)")
    name: Optional[str] = Field(None, max_length=255, description="Full name")
    role_ids: Optional[List[UUID]] = Field(default=None, description="Role IDs to assign; if empty, Member is assigned")


class AdminUserResponse(BaseModel):
    """User as returned by admin endpoints."""
    id: UUID
    name: Optional[str] = None
    email: str
    is_active: bool
    provider: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    roles: List[RoleResponse] = Field(default_factory=list)

    model_config = {"from_attributes": True}


class AdminUserListResponse(BaseModel):
    """Paginated list of users."""
    users: List[AdminUserResponse] = Field(..., description="List of users")
    total: int = Field(..., description="Total count (or lower bound when count_total=False)")
    skip: int = Field(0, description="Offset")
    limit: int = Field(50, description="Page size")
    has_more: Optional[bool] = Field(None, description="True if more pages exist (only when count_total=False)")
