"""
Pydantic schemas for Role model
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.schemas.permission import PermissionResponse


class RoleBase(BaseModel):
    """Base schema for Role"""
    name: str = Field(..., description="Role name (e.g., 'Admin', 'Content Creator')", max_length=100)
    description: Optional[str] = Field(None, description="Role description")


class RoleCreate(RoleBase):
    """Schema for creating a new role"""
    permission_ids: Optional[List[UUID]] = Field(default_factory=list, description="List of permission IDs to assign to the role")


class RoleUpdate(BaseModel):
    """Schema for updating a role"""
    name: Optional[str] = Field(None, description="Role name", max_length=100)
    description: Optional[str] = Field(None, description="Role description")
    permission_ids: Optional[List[UUID]] = Field(None, description="List of permission IDs to assign to the role")


class RoleResponse(RoleBase):
    """Schema for role response"""
    id: UUID = Field(..., description="Role ID")
    is_system_role: bool = Field(..., description="Whether this is a system role (cannot be deleted)")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    permissions: List[PermissionResponse] = Field(default_factory=list, description="List of permissions assigned to this role")
    
    model_config = {"from_attributes": True}


class RoleListResponse(BaseModel):
    """Schema for list of roles"""
    roles: List[RoleResponse] = Field(..., description="List of roles")
    total: int = Field(..., description="Total count of roles")


class RolePermissionAssign(BaseModel):
    """Schema for assigning permission to role"""
    permission_id: UUID = Field(..., description="Permission ID to assign")


class RolePermissionRemove(BaseModel):
    """Schema for removing permission from role"""
    permission_id: UUID = Field(..., description="Permission ID to remove")


class UserRoleAssign(BaseModel):
    """Schema for assigning role to user"""
    user_id: UUID = Field(..., description="User ID to assign role to")


class UserRoleResponse(BaseModel):
    """Schema for user-role assignment response"""
    id: UUID = Field(..., description="Assignment ID")
    user_id: UUID = Field(..., description="User ID")
    role_id: UUID = Field(..., description="Role ID")
    role_name: str = Field(..., description="Role name")
    assigned_at: datetime = Field(..., description="Assignment timestamp")
    assigned_by: Optional[UUID] = Field(None, description="User ID who assigned the role")
    
    model_config = {"from_attributes": True}


class UserRolesResponse(BaseModel):
    """Schema for user's roles"""
    user_id: UUID = Field(..., description="User ID")
    roles: List[RoleResponse] = Field(..., description="List of roles assigned to user")
    total: int = Field(..., description="Total count of roles")


class UserPermissionsResponse(BaseModel):
    """Schema for user's permissions (aggregated from all roles)"""
    user_id: UUID = Field(..., description="User ID")
    permissions: List[PermissionResponse] = Field(..., description="List of all permissions from user's roles")
    total: int = Field(..., description="Total count of permissions")
