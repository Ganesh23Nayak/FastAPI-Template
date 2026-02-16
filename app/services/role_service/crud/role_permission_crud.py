"""
CRUD operations for Role-Permission junction table
"""
from typing import Dict, List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.role_permission import RolePermission
from app.models.role import Role
from app.models.permission import Permission
from app.models.user_role import UserRole

from .permission_crud import get_permissions_by_ids


def assign_permission_to_role(
    db: Session,
    role_id: UUID,
    permission_id: UUID
) -> Optional[RolePermission]:
    """Assign a permission to a role"""
    # Check if assignment already exists
    existing = db.query(RolePermission).filter(
        and_(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id
        )
    ).first()
    
    if existing:
        return existing  # Already assigned
    
    role_permission = RolePermission(
        role_id=role_id,
        permission_id=permission_id
    )
    db.add(role_permission)
    db.commit()
    db.refresh(role_permission)
    return role_permission


def remove_permission_from_role(
    db: Session,
    role_id: UUID,
    permission_id: UUID
) -> bool:
    """Remove a permission from a role"""
    role_permission = db.query(RolePermission).filter(
        and_(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id
        )
    ).first()
    
    if not role_permission:
        return False
    
    db.delete(role_permission)
    db.commit()
    return True


def get_role_permissions(
    db: Session,
    role_id: UUID
) -> List[Permission]:
    """Get all permissions for a role"""
    return db.query(Permission).join(RolePermission).filter(
        RolePermission.role_id == role_id
    ).all()


def get_permissions_for_user(
    db: Session,
    user_id: UUID,
) -> List[Permission]:
    """
    Get all permissions for a user (from all their roles) in a single query.
    """
    return (
        db.query(Permission)
        .join(RolePermission, RolePermission.permission_id == Permission.id)
        .join(Role, Role.id == RolePermission.role_id)
        .join(UserRole, UserRole.role_id == Role.id)
        .filter(UserRole.user_id == user_id)
        .distinct()
        .all()
    )


def get_permissions_for_role_ids(
    db: Session,
    role_ids: List[UUID],
) -> Dict[UUID, List[Permission]]:
    """
    Get all permissions for multiple roles in one query.
    Returns role_id -> list of Permission (deduplicated per role).
    """
    if not role_ids:
        return {}
    rows = (
        db.query(RolePermission.role_id, Permission)
        .join(Permission, RolePermission.permission_id == Permission.id)
        .filter(RolePermission.role_id.in_(role_ids))
        .all()
    )
    result: Dict[UUID, List[Permission]] = {rid: [] for rid in role_ids}
    seen: Dict[UUID, set] = {rid: set() for rid in role_ids}
    for role_id, perm in rows:
        if perm.id not in seen[role_id]:
            seen[role_id].add(perm.id)
            result[role_id].append(perm)
    return result


def get_permission_roles(
    db: Session,
    permission_id: UUID
) -> List[Role]:
    """Get all roles that have a specific permission"""
    return db.query(Role).join(RolePermission).filter(
        RolePermission.permission_id == permission_id
    ).all()


def role_has_permission(
    db: Session,
    role_id: UUID,
    permission_id: UUID
) -> bool:
    """Check if a role has a specific permission."""
    role_permission = db.query(RolePermission).filter(
        and_(
            RolePermission.role_id == role_id,
            RolePermission.permission_id == permission_id
        )
    ).first()
    return role_permission is not None


def add_permissions_to_role_bulk(
    db: Session,
    role_id: UUID,
    permission_ids: List[UUID],
) -> List[RolePermission]:
    """
    Assign multiple permissions to a role in one transaction.
    Skips permissions already assigned. Single query to check existing, then batch insert, one commit.
    """
    if not permission_ids:
        return []
    existing_rows = (
        db.query(RolePermission.permission_id)
        .filter(
            RolePermission.role_id == role_id,
            RolePermission.permission_id.in_(permission_ids),
        )
        .all()
    )
    existing_ids = {row[0] for row in existing_rows}
    to_add = [pid for pid in permission_ids if pid not in existing_ids]
    added = []
    for permission_id in to_add:
        rp = RolePermission(role_id=role_id, permission_id=permission_id)
        db.add(rp)
        added.append(rp)
    if added:
        db.commit()
        for rp in added:
            db.refresh(rp)
    return added


def assign_multiple_permissions_to_role(
    db: Session,
    role_id: UUID,
    permission_ids: List[UUID]
) -> List[RolePermission]:
    """Assign multiple permissions to a role in one transaction (batch insert, single commit)."""
    return add_permissions_to_role_bulk(db, role_id, permission_ids)


def replace_role_permissions(
    db: Session,
    role_id: UUID,
    permission_ids: List[UUID]
) -> List[Permission]:
    """
    Replace all permissions for a role with new ones in a single transaction.
    One query for current permissions, bulk delete to_remove, bulk add to_add, one commit.
    Returns the new permission list without an extra read query.
    """
    current_permissions = get_role_permissions(db, role_id)
    current_permission_ids = {perm.id for perm in current_permissions}
    new_permission_ids = set(permission_ids)

    to_remove = current_permission_ids - new_permission_ids
    to_add = new_permission_ids - current_permission_ids

    if to_remove:
        db.query(RolePermission).filter(
            RolePermission.role_id == role_id,
            RolePermission.permission_id.in_(to_remove),
        ).delete(synchronize_session=False)
    for permission_id in to_add:
        db.add(RolePermission(role_id=role_id, permission_id=permission_id))

    if to_remove or to_add:
        db.commit()

    # Build result from kept permissions + newly added (avoids extra get_role_permissions query)
    stay = [p for p in current_permissions if p.id in new_permission_ids]
    add_perms = get_permissions_by_ids(db, list(to_add)) if to_add else []
    return stay + add_perms
