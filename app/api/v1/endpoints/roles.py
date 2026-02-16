"""
Role CRUD, role-permission assignment, user-role assignment, and "my roles/permissions".
Permission listing/CRUD lives in permissions.py and is mounted under this router.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user, require_permission, require_found
from app.db import get_db
from app.models.user import User
from app.services.role_service import has_role, has_permission
from app.services.audit_service import log_create, log_update, log_delete, log_execute
from app.schemas.role import (
    RoleCreate,
    RoleUpdate,
    RoleResponse,
    RoleListResponse,
    UserRoleAssign,
    UserRolesResponse,
    UserPermissionsResponse,
)
from app.schemas.permission import PermissionResponse
from app.services.role_service import (
    create_role,
    get_role_by_id,
    get_all_roles,
    count_roles,
    update_role,
    delete_role,
    assign_permission_to_role,
    remove_permission_from_role,
    get_role_permissions,
    assign_role_to_user,
    remove_role_from_user,
    get_user_roles,
    get_user_permissions,
    role_to_response,
    roles_to_response_bulk,
)
from app.utils.permissions import Permission

from . import permissions

router = APIRouter(prefix="/roles", tags=["roles"])
router.include_router(permissions.router)

RequireManageRoles = require_permission(Permission.MANAGE_ROLES.value)
RequireAssignRoles = require_permission(Permission.ASSIGN_ROLES.value)


# ==================== Current user roles/permissions (must be before /{role_id}) ====================

@router.get("/users/me/roles", response_model=UserRolesResponse)
def get_current_user_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRolesResponse:
    """Get current user's roles."""
    roles = get_user_roles(db, current_user.id)
    roles_with_permissions = roles_to_response_bulk(db, roles)
    return UserRolesResponse(
        user_id=current_user.id,
        roles=roles_with_permissions,
        total=len(roles_with_permissions),
    )


@router.get("/users/me/permissions", response_model=UserPermissionsResponse)
def get_current_user_permissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserPermissionsResponse:
    """Get current user's permissions (aggregated from all roles)."""
    permissions_list = get_user_permissions(db, current_user)
    return UserPermissionsResponse(
        user_id=current_user.id,
        permissions=[PermissionResponse.model_validate(p) for p in permissions_list],
        total=len(permissions_list),
    )


@router.get("/users/{user_id}/roles", response_model=UserRolesResponse)
def get_user_roles_endpoint(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserRolesResponse:
    """Get all roles for a user. Only the user themselves, Admins, or users with ASSIGN_ROLES can view another user's roles."""
    if user_id != current_user.id:
        if not has_role(db, current_user, "Admin") and not has_permission(db, current_user, Permission.ASSIGN_ROLES.value):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only the user, Admins, or users with assign_roles permission can view another user's roles",
            )
    roles = get_user_roles(db, user_id)
    roles_with_permissions = roles_to_response_bulk(db, roles)
    return UserRolesResponse(
        user_id=user_id,
        roles=roles_with_permissions,
        total=len(roles_with_permissions),
    )


# ==================== Role CRUD ====================

@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
def create_role_endpoint(
    role_data: RoleCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> RoleResponse:
    """Create a new role (requires MANAGE_ROLES)."""
    role = create_role(db, role_data)
    log_create(db, current_user.id, "Role", role.id, role, description="Created role", request=request)
    return role_to_response(db, role)


@router.get("", response_model=RoleListResponse)
def list_roles(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoleListResponse:
    """List all roles."""
    roles = get_all_roles(db, skip=skip, limit=limit)
    total = count_roles(db)
    roles_with_permissions = roles_to_response_bulk(db, roles)
    return RoleListResponse(roles=roles_with_permissions, total=total)


@router.get("/{role_id}", response_model=RoleResponse)
def get_role(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoleResponse:
    """Get role by ID."""
    role = require_found(get_role_by_id(db, role_id), "Role")
    return role_to_response(db, role)


@router.put("/{role_id}", response_model=RoleResponse)
def update_role_endpoint(
    role_id: UUID,
    role_data: RoleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> RoleResponse:
    """Update a role (requires MANAGE_ROLES)."""
    role_before = require_found(get_role_by_id(db, role_id), "Role")
    role = update_role(db, role_id, role_data)
    log_update(db, current_user.id, "Role", role_id, role_before, role, description="Updated role", request=request)
    return role_to_response(db, role)


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role_endpoint(
    role_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> None:
    """Delete a role (requires MANAGE_ROLES)."""
    role = require_found(get_role_by_id(db, role_id), "Role")
    if role.is_system_role:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete system role")
    log_delete(db, current_user.id, "Role", role_id, role, description="Deleted role", request=request)
    success = delete_role(db, role_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role not found or cannot be deleted",
        )


# ==================== Role-Permission Assignment (MANAGE_ROLES) ====================

@router.post("/{role_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def assign_permission_to_role_endpoint(
    role_id: UUID,
    permission_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> None:
    """Assign a permission to a role (requires MANAGE_ROLES)."""
    success = assign_permission_to_role(db, role_id, permission_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to assign permission to role",
        )
    log_execute(
        db, current_user.id, "Role", role_id,
        description="Assigned permission to role",
        metadata={"permission_id": str(permission_id)},
        request=request,
    )


@router.delete("/{role_id}/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_permission_from_role_endpoint(
    role_id: UUID,
    permission_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> None:
    """Remove a permission from a role (requires MANAGE_ROLES)."""
    success = remove_permission_from_role(db, role_id, permission_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission assignment not found",
        )
    log_execute(
        db, current_user.id, "Role", role_id,
        description="Removed permission from role",
        metadata={"permission_id": str(permission_id)},
        request=request,
    )


@router.get("/{role_id}/permissions", response_model=list[PermissionResponse])
def get_role_permissions_endpoint(
    role_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PermissionResponse]:
    """Get all permissions for a role."""
    permissions_list = get_role_permissions(db, role_id)
    return [PermissionResponse.model_validate(p) for p in permissions_list]


# ==================== User-Role Assignment (ASSIGN_ROLES) ====================

@router.post("/{role_id}/assign", status_code=status.HTTP_204_NO_CONTENT)
def assign_role_to_user_endpoint(
    role_id: UUID,
    user_data: UserRoleAssign,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAssignRoles),
) -> None:
    """Assign a role to a user (requires ASSIGN_ROLES)."""
    success = assign_role_to_user(db, user_data.user_id, role_id, assigned_by=current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to assign role to user",
        )
    log_execute(
        db, current_user.id, "User", user_data.user_id,
        description="Assigned role to user",
        metadata={"role_id": str(role_id)},
        request=request,
    )


@router.delete("/{role_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_role_from_user_endpoint(
    role_id: UUID,
    user_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAssignRoles),
) -> None:
    """Remove a role from a user (requires ASSIGN_ROLES)."""
    success = remove_role_from_user(db, user_id, role_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Role assignment not found",
        )
    log_execute(
        db, current_user.id, "User", user_id,
        description="Removed role from user",
        metadata={"role_id": str(role_id)},
        request=request,
    )
