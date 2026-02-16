"""
CRUD operations for Permission model
"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.permission import Permission


def create_permission(
    db: Session,
    name: str,
    description: Optional[str] = None,
    category: Optional[str] = None
) -> Permission:
    """Create a new permission"""
    permission = Permission(
        name=name,
        description=description,
        category=category
    )
    db.add(permission)
    db.commit()
    db.refresh(permission)
    return permission


def get_permission_by_id(db: Session, permission_id: UUID) -> Optional[Permission]:
    """Get permission by ID"""
    return db.query(Permission).filter(Permission.id == permission_id).first()


def get_permission_by_name(db: Session, name: str) -> Optional[Permission]:
    """Get permission by name"""
    return db.query(Permission).filter(Permission.name == name).first()


def get_permissions_by_names(db: Session, names: List[str]) -> List[Permission]:
    """Get multiple permissions by their names in one query."""
    if not names:
        return []
    return db.query(Permission).filter(Permission.name.in_(names)).all()


def get_all_permissions(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None
) -> List[Permission]:
    """Get all permissions with optional filtering"""
    query = db.query(Permission)
    
    if category:
        query = query.filter(Permission.category == category)
    
    return query.order_by(Permission.name).offset(skip).limit(limit).all()


def count_permissions(db: Session, category: Optional[str] = None) -> int:
    """Count total permissions"""
    query = db.query(Permission)
    
    if category:
        query = query.filter(Permission.category == category)
    
    return query.count()


def update_permission(
    db: Session,
    permission_id: UUID,
    description: Optional[str] = None,
    category: Optional[str] = None
) -> Optional[Permission]:
    """Update permission"""
    permission = get_permission_by_id(db, permission_id)
    if not permission:
        return None
    
    if description is not None:
        permission.description = description
    if category is not None:
        permission.category = category
    
    db.commit()
    db.refresh(permission)
    return permission


def delete_permission(db: Session, permission_id: UUID) -> bool:
    """Delete permission"""
    permission = get_permission_by_id(db, permission_id)
    if not permission:
        return False
    
    db.delete(permission)
    db.commit()
    return True


def permission_exists(db: Session, name: str) -> bool:
    """Check if permission exists by name"""
    return db.query(Permission).filter(Permission.name == name).first() is not None


def get_permissions_by_ids(db: Session, permission_ids: List[UUID]) -> List[Permission]:
    """Get multiple permissions by their IDs"""
    return db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
