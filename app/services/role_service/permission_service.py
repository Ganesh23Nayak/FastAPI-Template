"""
Permission CRUD with validation (exists check, not-found handling).
Low-level DB operations live in crud/; this module composes them and enforces business rules.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    PermissionAlreadyExistsError,
    PermissionNotFoundError,
    PermissionUpdateFailedError,
)
from app.models.permission import Permission
from app.schemas.permission import PermissionCreate, PermissionUpdate

from .crud import (
    create_permission as _create_permission,
    delete_permission as _delete_permission,
    get_all_permissions as _get_all_permissions,
    get_permission_by_id as _get_permission_by_id,
    get_permission_by_name as _get_permission_by_name,
    count_permissions as _count_permissions,
    permission_exists as _permission_exists,
    update_permission as _update_permission,
)


def create_permission(db: Session, permission_data: PermissionCreate) -> Permission:
    """Create a new permission with validation."""
    if _permission_exists(db, permission_data.name):
        raise PermissionAlreadyExistsError(permission_data.name)
    return _create_permission(
        db=db,
        name=permission_data.name,
        description=permission_data.description,
        category=permission_data.category,
    )


def get_permission_by_id(db: Session, permission_id: UUID) -> Optional[Permission]:
    """Get permission by ID."""
    return _get_permission_by_id(db, permission_id)


def get_permission_by_name(db: Session, name: str) -> Optional[Permission]:
    """Get permission by name."""
    return _get_permission_by_name(db, name)


def get_all_permissions(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
) -> List[Permission]:
    """Get all permissions with optional filtering."""
    return _get_all_permissions(db, skip=skip, limit=limit, category=category)


def count_permissions(db: Session, category: Optional[str] = None) -> int:
    """Count total permissions."""
    return _count_permissions(db, category=category)


def update_permission(
    db: Session,
    permission_id: UUID,
    permission_data: PermissionUpdate,
) -> Permission:
    """Update permission with validation."""
    permission = _get_permission_by_id(db, permission_id)
    if not permission:
        raise PermissionNotFoundError(str(permission_id))
    updated = _update_permission(
        db=db,
        permission_id=permission_id,
        description=permission_data.description,
        category=permission_data.category,
    )
    if not updated:
        raise PermissionUpdateFailedError()
    return updated


def delete_permission(db: Session, permission_id: UUID) -> bool:
    """Delete permission."""
    permission = _get_permission_by_id(db, permission_id)
    if not permission:
        raise PermissionNotFoundError(str(permission_id))
    return _delete_permission(db, permission_id)
