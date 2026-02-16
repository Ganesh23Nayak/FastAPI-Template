"""
Role CRUD with validation (system role guards, permission assignment).
Low-level DB operations live in crud/; this module composes them and enforces business rules.
"""
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import (
    CannotChangeSystemRoleNameError,
    CannotDeleteSystemRoleError,
    InvalidPermissionIdsError,
    RoleAlreadyExistsError,
    RoleNotFoundError,
    RoleUpdateFailedError,
)
from app.models.role import Role
from app.schemas.role import RoleCreate, RoleUpdate

from .crud import (
    add_permissions_to_role_bulk as _add_permissions_to_role_bulk,
    create_role as _create_role,
    delete_role as _delete_role,
    get_all_roles as _get_all_roles,
    get_permissions_by_ids as _get_permissions_by_ids,
    get_role_by_id as _get_role_by_id,
    get_role_by_name as _get_role_by_name,
    get_roles_by_ids as _get_roles_by_ids,
    count_roles as _count_roles,
    replace_role_permissions as _replace_role_permissions,
    role_exists as _role_exists,
    update_role as _update_role,
)


def create_role(db: Session, role_data: RoleCreate) -> Role:
    """Create a new role with permissions."""
    if _role_exists(db, role_data.name):
        raise RoleAlreadyExistsError(role_data.name)
    role = _create_role(
        db=db,
        name=role_data.name,
        description=role_data.description,
        is_system_role=False,
    )
    if role_data.permission_ids:
        permissions = _get_permissions_by_ids(db, role_data.permission_ids)
        if len(permissions) != len(role_data.permission_ids):
            raise InvalidPermissionIdsError()
        _add_permissions_to_role_bulk(db, role.id, role_data.permission_ids)
    db.refresh(role)
    return role


def get_role_by_id(db: Session, role_id: UUID) -> Optional[Role]:
    """Get role by ID."""
    return _get_role_by_id(db, role_id)


def get_role_by_name(db: Session, name: str) -> Optional[Role]:
    """Get role by name."""
    return _get_role_by_name(db, name)


def get_roles_by_ids(db: Session, role_ids: List[UUID]) -> List[Role]:
    """Get multiple roles by their IDs in one query."""
    return _get_roles_by_ids(db, role_ids)


def get_all_roles(
    db: Session,
    skip: int = 0,
    limit: int = 100,
) -> List[Role]:
    """Get all roles."""
    return _get_all_roles(db, skip=skip, limit=limit)


def count_roles(db: Session) -> int:
    """Count total roles."""
    return _count_roles(db)


def update_role(
    db: Session,
    role_id: UUID,
    role_data: RoleUpdate,
) -> Role:
    """Update role with optional permission updates."""
    role = _get_role_by_id(db, role_id)
    if not role:
        raise RoleNotFoundError(str(role_id))
    if role.is_system_role and role_data.name and role_data.name != role.name:
        raise CannotChangeSystemRoleNameError()
    updated = _update_role(
        db=db,
        role_id=role_id,
        name=role_data.name,
        description=role_data.description,
    )
    if not updated:
        raise RoleUpdateFailedError()
    if role_data.permission_ids is not None:
        permissions = _get_permissions_by_ids(db, role_data.permission_ids)
        if len(permissions) != len(role_data.permission_ids):
            raise InvalidPermissionIdsError()
        _replace_role_permissions(db, role_id, role_data.permission_ids)
    db.refresh(updated)
    return updated


def delete_role(db: Session, role_id: UUID) -> bool:
    """Delete role (only if not a system role)."""
    role = _get_role_by_id(db, role_id)
    if not role:
        raise RoleNotFoundError(str(role_id))
    if role.is_system_role:
        raise CannotDeleteSystemRoleError()
    return _delete_role(db, role_id)
