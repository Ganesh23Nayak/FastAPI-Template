"""
Shared user lookup queries. No service dependencies to avoid circular imports.
Used by auth_service, admin_service, and scripts.
"""
from typing import Optional
from sqlalchemy.orm import Session

from app.models.user import User


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get a user by email. Shared by auth, admin, and scripts."""
    return db.query(User).filter(User.email == email).first()
