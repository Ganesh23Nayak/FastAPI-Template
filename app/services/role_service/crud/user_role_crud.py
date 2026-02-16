"""
CRUD operations for User-Role junction table
"""
from typing import Dict, List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.user_role import UserRole
from app.models.user import User
from app.models.role import Role


def assign_role_to_user(
    db: Session,
    user_id: UUID,
    role_id: UUID,
    assigned_by: Optional[UUID] = None
) -> Optional[UserRole]:
    """Assign a role to a user (single assignment, one commit)."""
    existing = db.query(UserRole).filter(
        and_(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id
        )
    ).first()

    if existing:
        return existing  # Already assigned

    user_role = UserRole(
        user_id=user_id,
        role_id=role_id,
        assigned_by=assigned_by
    )
    db.add(user_role)
    db.commit()
    db.refresh(user_role)
    return user_role


def assign_roles_to_user_bulk(
    db: Session,
    user_id: UUID,
    role_ids: List[UUID],
    assigned_by: Optional[UUID] = None,
) -> List[UserRole]:
    """
    Assign multiple roles to a user in one transaction.
    Skips roles already assigned. Single query to check existing, then batch insert, one commit.
    """
    if not role_ids:
        return []
    existing_rows = (
        db.query(UserRole.role_id)
        .filter(UserRole.user_id == user_id, UserRole.role_id.in_(role_ids))
        .all()
    )
    existing_ids = {row[0] for row in existing_rows}
    to_add = [rid for rid in role_ids if rid not in existing_ids]
    added = []
    for role_id in to_add:
        user_role = UserRole(
            user_id=user_id,
            role_id=role_id,
            assigned_by=assigned_by,
        )
        db.add(user_role)
        added.append(user_role)
    if added:
        db.commit()
        for ur in added:
            db.refresh(ur)
    return added


def remove_role_from_user(
    db: Session,
    user_id: UUID,
    role_id: UUID
) -> bool:
    """Remove a role from a user"""
    user_role = db.query(UserRole).filter(
        and_(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id
        )
    ).first()
    
    if not user_role:
        return False
    
    db.delete(user_role)
    db.commit()
    return True


def get_user_roles(
    db: Session,
    user_id: UUID
) -> List[Role]:
    """Get all roles for a user"""
    return db.query(Role).join(UserRole).filter(
        UserRole.user_id == user_id
    ).all()


def get_roles_for_user_ids(
    db: Session,
    user_ids: List[UUID],
) -> Dict[UUID, List[Role]]:
    """
    Get all roles for multiple users in one query.
    Returns a dict mapping user_id -> list of Role (deduplicated per user).
    """
    if not user_ids:
        return {}
    rows = (
        db.query(UserRole.user_id, Role)
        .join(Role, UserRole.role_id == Role.id)
        .filter(UserRole.user_id.in_(user_ids))
        .all()
    )
    result: Dict[UUID, List[Role]] = {uid: [] for uid in user_ids}
    seen: Dict[UUID, set] = {uid: set() for uid in user_ids}
    for user_id, role in rows:
        if role.id not in seen[user_id]:
            seen[user_id].add(role.id)
            result[user_id].append(role)
    return result


def get_role_users(
    db: Session,
    role_id: UUID
) -> List[User]:
    """Get all users that have a specific role"""
    return db.query(User).join(UserRole).filter(
        UserRole.role_id == role_id
    ).all()


def user_has_role(
    db: Session,
    user_id: UUID,
    role_id: UUID
) -> bool:
    """Check if a user has a specific role"""
    user_role = db.query(UserRole).filter(
        and_(
            UserRole.user_id == user_id,
            UserRole.role_id == role_id
        )
    ).first()
    return user_role is not None


def user_has_role_by_name(
    db: Session,
    user_id: UUID,
    role_name: str
) -> bool:
    """Check if a user has a role by role name"""
    user_role = db.query(UserRole).join(Role).filter(
        and_(
            UserRole.user_id == user_id,
            Role.name == role_name
        )
    ).first()
    return user_role is not None


def user_has_any_role_by_names(
    db: Session,
    user_id: UUID,
    role_names: List[str],
) -> bool:
    """Check if a user has any of the given roles by name. Single query."""
    if not role_names:
        return False
    return (
        db.query(UserRole)
        .join(Role)
        .filter(UserRole.user_id == user_id, Role.name.in_(role_names))
        .first()
        is not None
    )


def get_user_role_assignments(
    db: Session,
    user_id: UUID
) -> List[UserRole]:
    """Get all user-role assignments for a user (with metadata)"""
    return db.query(UserRole).filter(
        UserRole.user_id == user_id
    ).all()


def assign_multiple_roles_to_user(
    db: Session,
    user_id: UUID,
    role_ids: List[UUID],
    assigned_by: Optional[UUID] = None
) -> List[UserRole]:
    """Assign multiple roles to a user in one transaction (batch insert, single commit)."""
    return assign_roles_to_user_bulk(db, user_id, role_ids, assigned_by)
