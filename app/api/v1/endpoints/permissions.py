"""
Permission CRUD and listing endpoints. Mounted under /roles so URLs remain /api/v1/roles/permissions/...
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.v1.dependencies import get_current_user, require_permission
from app.db import get_db
from app.models.user import User
from app.services.audit_service import log_create, log_update, log_delete
from app.schemas.permission import (
    PermissionCreate,
    PermissionUpdate,
    PermissionResponse,
    PermissionListResponse,
    PermissionCategoryResponse,
)
from app.api.v1.dependencies import require_found
from app.services.role_service import (
    create_permission,
    get_permission_by_id,
    get_permissions_by_names,
    get_all_permissions,
    count_permissions,
    update_permission,
    delete_permission,
)
from app.utils.permissions import (
    Permission,
    get_all_permissions as get_all_permission_constants,
)
from app.utils.permission_catalog import (
    get_permission_categories,
    get_all_catalog_permission_names,
)

router = APIRouter(tags=["permissions"])

RequireManageRoles = require_permission(Permission.MANAGE_ROLES.value)


# ==================== List / Get (authenticated) ====================

@router.get("/permissions", response_model=PermissionListResponse)
def list_permissions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    category: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PermissionListResponse:
    """List all permissions."""
    permissions = get_all_permissions(db, skip=skip, limit=limit, category=category)
    total = count_permissions(db, category=category)
    return PermissionListResponse(
        permissions=[PermissionResponse.model_validate(p) for p in permissions],
        total=total,
    )


@router.get("/permissions/constants", response_model=List[str])
def list_permission_constants(
    current_user: User = Depends(get_current_user),
) -> List[str]:
    """List all available permission constants."""
    return get_all_permission_constants()


@router.get("/permissions/categories", response_model=List[PermissionCategoryResponse])
def list_permissions_by_category(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[PermissionCategoryResponse]:
    """List permissions grouped by category."""
    categories = get_permission_categories()
    all_names = get_all_catalog_permission_names()
    permissions_list = get_permissions_by_names(db, all_names)
    name_to_permission = {p.name: p for p in permissions_list}
    result: List[PermissionCategoryResponse] = []
    for category_name, permission_names in categories.items():
        permissions = [
            PermissionResponse.model_validate(name_to_permission[name])
            for name in permission_names
            if name in name_to_permission
        ]
        result.append(
            PermissionCategoryResponse(category=category_name, permissions=permissions)
        )
    return result


@router.get("/permissions/{permission_id}", response_model=PermissionResponse)
def get_permission(
    permission_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PermissionResponse:
    """Get permission by ID."""
    permission = require_found(get_permission_by_id(db, permission_id), "Permission")
    return PermissionResponse.model_validate(permission)


# ==================== Create / Update / Delete (require MANAGE_ROLES) ====================

@router.post("/permissions", response_model=PermissionResponse, status_code=status.HTTP_201_CREATED)
def create_permission_endpoint(
    permission_data: PermissionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> PermissionResponse:
    """Create a new permission (requires MANAGE_ROLES)."""
    permission = create_permission(db, permission_data)
    log_create(db, current_user.id, "Permission", permission.id, permission, description="Created permission", request=request)
    return PermissionResponse.model_validate(permission)


@router.put("/permissions/{permission_id}", response_model=PermissionResponse)
def update_permission_endpoint(
    permission_id: UUID,
    permission_data: PermissionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> PermissionResponse:
    """Update a permission (requires MANAGE_ROLES)."""
    permission_before = require_found(get_permission_by_id(db, permission_id), "Permission")
    permission = update_permission(db, permission_id, permission_data)
    log_update(db, current_user.id, "Permission", permission_id, permission_before, permission, description="Updated permission", request=request)
    return PermissionResponse.model_validate(permission)


@router.delete("/permissions/{permission_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_permission_endpoint(
    permission_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireManageRoles),
) -> None:
    """Delete a permission (requires MANAGE_ROLES)."""
    permission = require_found(get_permission_by_id(db, permission_id), "Permission")
    log_delete(db, current_user.id, "Permission", permission_id, permission, description="Deleted permission", request=request)
    success = delete_permission(db, permission_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found",
        )
