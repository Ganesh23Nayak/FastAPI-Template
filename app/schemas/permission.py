"""
Pydantic schemas for Permission model
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class PermissionBase(BaseModel):
    """Base schema for Permission"""
    name: str = Field(..., description="Permission name (e.g., 'create_blog')", max_length=100)
    description: Optional[str] = Field(None, description="Permission description")
    category: Optional[str] = Field(None, description="Permission category (e.g., 'Blog', 'Announcement')", max_length=50)


class PermissionCreate(PermissionBase):
    """Schema for creating a new permission"""
    pass


class PermissionUpdate(BaseModel):
    """Schema for updating a permission"""
    description: Optional[str] = Field(None, description="Permission description")
    category: Optional[str] = Field(None, description="Permission category", max_length=50)


class PermissionResponse(PermissionBase):
    """Schema for permission response"""
    id: UUID = Field(..., description="Permission ID")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    model_config = {"from_attributes": True}


class PermissionListResponse(BaseModel):
    """Schema for list of permissions"""
    permissions: List[PermissionResponse] = Field(..., description="List of permissions")
    total: int = Field(..., description="Total count of permissions")


class PermissionCategoryResponse(BaseModel):
    """Schema for permissions grouped by category"""
    category: str = Field(..., description="Category name")
    permissions: List[PermissionResponse] = Field(..., description="Permissions in this category")
