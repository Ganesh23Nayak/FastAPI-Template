"""
CRUD operations for Role model
"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.role import Role


def create_role(
    db: Session,
    name: str,
    description: Optional[str] = None,
    is_system_role: bool = False
) -> Role:
    """Create a new role"""
    role = Role(
        name=name,
        description=description,
        is_system_role=is_system_role
    )
    db.add(role)
    db.commit()
    db.refresh(role)
    return role


def get_role_by_id(db: Session, role_id: UUID) -> Optional[Role]:
    """Get role by ID"""
    return db.query(Role).filter(Role.id == role_id).first()


def get_role_by_name(db: Session, name: str) -> Optional[Role]:
    """Get role by name"""
    return db.query(Role).filter(Role.name == name).first()


def get_all_roles(
    db: Session,
    skip: int = 0,
    limit: int = 100
) -> List[Role]:
    """Get all roles"""
    return db.query(Role).order_by(Role.name).offset(skip).limit(limit).all()


def count_roles(db: Session) -> int:
    """Count total roles"""
    return db.query(Role).count()


def update_role(
    db: Session,
    role_id: UUID,
    name: Optional[str] = None,
    description: Optional[str] = None
) -> Optional[Role]:
    """Update role"""
    role = get_role_by_id(db, role_id)
    if not role:
        return None
    
    if name is not None:
        role.name = name
    if description is not None:
        role.description = description
    
    db.commit()
    db.refresh(role)
    return role


def delete_role(db: Session, role_id: UUID) -> bool:
    """Delete role (only if not a system role)"""
    role = get_role_by_id(db, role_id)
    if not role:
        return False
    
    # Prevent deletion of system roles
    if role.is_system_role:
        return False
    
    db.delete(role)
    db.commit()
    return True


def role_exists(db: Session, name: str) -> bool:
    """Check if role exists by name"""
    return db.query(Role).filter(Role.name == name).first() is not None


def get_roles_by_ids(db: Session, role_ids: List[UUID]) -> List[Role]:
    """Get multiple roles by their IDs"""
    return db.query(Role).filter(Role.id.in_(role_ids)).all()
