"""
CRUD operations for User (admin context: list, get, delete, block, unblock).
get_user_by_email is provided by app.db.user_queries and re-exported here.
"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.user_queries import get_user_by_email
from app.models.user import User


def get_user_by_id(db: Session, user_id: UUID) -> Optional[User]:
    """Get a user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def list_users(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    count_total: bool = True,
) -> tuple[List[User], int, Optional[bool]]:
    """
    List users with optional search (email) and is_active filter.
    Returns (list of users, total, has_more).
    - When count_total=True: one query (page + COUNT(*) OVER()). total is exact; has_more is None.
    - When count_total=False: one query (limit+1 rows). total is exact on last page, else a lower
      bound (skip + limit + 1); has_more is True iff more rows exist after this page.
    """
    base = db.query(User)
    if search:
        base = base.filter(User.email.ilike(f"%{search}%"))
    if is_active is not None:
        base = base.filter(User.is_active == is_active)
    base = base.order_by(User.created_at.desc())

    if count_total:
        count_over = func.count(User.id).over()
        rows = base.add_columns(count_over).offset(skip).limit(limit).all()
        users = [row[0] for row in rows]
        total = int(rows[0][1]) if rows else 0
        return users, total, None
    users = base.offset(skip).limit(limit + 1).all()
    has_more = len(users) > limit
    if has_more:
        users = users[:limit]
        total = skip + limit + 1  # lower bound
    else:
        total = skip + len(users)
    return users, total, has_more


def delete_user(db: Session, user_id: UUID) -> bool:
    """
    Permanently delete a user. Returns True if deleted, False if user not found.
    """
    user = get_user_by_id(db, user_id)
    if not user:
        return False
    db.delete(user)
    db.commit()
    return True


def set_user_active(db: Session, user_id: UUID, active: bool) -> Optional[User]:
    """Set user.is_active. Returns updated user or None if not found."""
    user = get_user_by_id(db, user_id)
    if not user:
        return None
    user.is_active = active
    db.commit()
    db.refresh(user)
    return user


def block_user(db: Session, user_id: UUID) -> Optional[User]:
    """Set user.is_active = False. Returns updated user or None if not found."""
    return set_user_active(db, user_id, False)


def unblock_user(db: Session, user_id: UUID) -> Optional[User]:
    """Set user.is_active = True. Returns updated user or None if not found."""
    return set_user_active(db, user_id, True)
