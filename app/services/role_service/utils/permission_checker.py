"""
Permission checking utilities
"""
from typing import List, Set, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.permission import Permission
from app.services.role_service.crud.user_role_crud import user_has_role_by_name, user_has_any_role_by_names
from app.services.role_service.crud.role_permission_crud import get_permissions_for_user


def get_user_permissions(db: Session, user: User) -> List[Permission]:
    """Get all permissions for a user (aggregated from all their roles) in a single query."""
    return get_permissions_for_user(db, user.id)


def get_user_permission_names(db: Session, user: User) -> Set[str]:
    """Get all permission names for a user as a set"""
    permissions = get_user_permissions(db, user)
    return {perm.name for perm in permissions}


def has_permission(db: Session, user: User, permission_name: str) -> bool:
    """Check if user has a specific permission"""
    user_permissions = get_user_permission_names(db, user)
    return permission_name in user_permissions


def has_any_permission(db: Session, user: User, permission_names: List[str]) -> bool:
    """Check if user has any of the specified permissions"""
    user_permissions = get_user_permission_names(db, user)
    return any(perm in user_permissions for perm in permission_names)


def has_all_permissions(db: Session, user: User, permission_names: List[str]) -> bool:
    """Check if user has all of the specified permissions"""
    user_permissions = get_user_permission_names(db, user)
    return all(perm in user_permissions for perm in permission_names)


def has_role(db: Session, user: User, role_name: str) -> bool:
    """Check if user has a specific role by name"""
    return user_has_role_by_name(db, user.id, role_name)


def has_any_role(db: Session, user: User, role_names: List[str]) -> bool:
    """Check if user has any of the specified roles. Single query."""
    return user_has_any_role_by_names(db, user.id, role_names)


def validate_permission_string(permission_name: str) -> bool:
    """Validate that a permission string follows the naming convention"""
    # Basic validation: lowercase, alphanumeric and underscores only
    if not permission_name:
        return False
    return permission_name.replace('_', '').replace('-', '').isalnum() and permission_name.islower()
