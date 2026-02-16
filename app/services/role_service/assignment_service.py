"""
Role-permission and user-role assignment with validation.
Permission-checking helpers (has_permission, has_role, etc.) re-exported from utils.
"""
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.core.exceptions import PermissionNotFoundError, RoleNotFoundError

from .crud import (
    assign_permission_to_role as _assign_permission_to_role,
    assign_role_to_user as _assign_role_to_user,
    get_permission_by_id as _get_permission_by_id,
    get_role_by_id as _get_role_by_id,
    get_role_permissions as _get_role_permissions,
    get_user_roles as _get_user_roles,
    get_roles_for_user_ids as _get_roles_for_user_ids,
    remove_permission_from_role as _remove_permission_from_role,
    remove_role_from_user as _remove_role_from_user,
)
from .utils import (
    get_user_permissions as _get_user_permissions,
    has_all_permissions as _has_all_permissions,
    has_any_permission as _has_any_permission,
    has_permission as _has_permission,
    has_role as _has_role,
)


def assign_permission_to_role(
    db: Session,
    role_id: UUID,
    permission_id: UUID,
) -> bool:
    """Assign a permission to a role."""
    role = _get_role_by_id(db, role_id)
    if not role:
        raise RoleNotFoundError(str(role_id))
    permission = _get_permission_by_id(db, permission_id)
    if not permission:
        raise PermissionNotFoundError(str(permission_id))
    result = _assign_permission_to_role(db, role_id, permission_id)
    return result is not None


def remove_permission_from_role(
    db: Session,
    role_id: UUID,
    permission_id: UUID,
) -> bool:
    """Remove a permission from a role."""
    role = _get_role_by_id(db, role_id)
    if not role:
        raise RoleNotFoundError(str(role_id))
    return _remove_permission_from_role(db, role_id, permission_id)


def get_role_permissions(
    db: Session,
    role_id: UUID,
    check_role_exists: bool = True,
) -> List[Permission]:
    """Get all permissions for a role. Set check_role_exists=False when the role is already loaded to skip the existence query."""
    if check_role_exists:
        role = _get_role_by_id(db, role_id)
        if not role:
            raise RoleNotFoundError(str(role_id))
    return _get_role_permissions(db, role_id)


def assign_role_to_user(
    db: Session,
    user_id: UUID,
    role_id: UUID,
    assigned_by: Optional[UUID] = None,
) -> bool:
    """Assign a role to a user."""
    role = _get_role_by_id(db, role_id)
    if not role:
        raise RoleNotFoundError(str(role_id))
    result = _assign_role_to_user(db, user_id, role_id, assigned_by)
    return result is not None


def remove_role_from_user(db: Session, user_id: UUID, role_id: UUID) -> bool:
    """Remove a role from a user."""
    return _remove_role_from_user(db, user_id, role_id)


def get_user_roles(db: Session, user_id: UUID) -> List[Role]:
    """Get all roles for a user."""
    return _get_user_roles(db, user_id)


def get_roles_for_user_ids(db: Session, user_ids: List[UUID]) -> Dict[UUID, List[Role]]:
    """Get all roles for multiple users in one query. Returns user_id -> list of Role."""
    return _get_roles_for_user_ids(db, user_ids)


def get_user_permissions(db: Session, user: User) -> List[Permission]:
    """Get all permissions for a user (aggregated from all roles)."""
    return _get_user_permissions(db, user)


def has_permission(db: Session, user: User, permission_name: str) -> bool:
    """Check if user has a specific permission."""
    return _has_permission(db, user, permission_name)


def has_any_permission(db: Session, user: User, permission_names: List[str]) -> bool:
    """Check if user has any of the specified permissions."""
    return _has_any_permission(db, user, permission_names)


def has_all_permissions(db: Session, user: User, permission_names: List[str]) -> bool:
    """Check if user has all of the specified permissions."""
    return _has_all_permissions(db, user, permission_names)


def has_role(db: Session, user: User, role_name: str) -> bool:
    """Check if user has a specific role."""
    return _has_role(db, user, role_name)
