from typing import List, Optional, TypeVar

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User
from app.services.auth_service import get_user_from_token_or_raise
from app.services.role_service import has_permission, has_any_permission, has_all_permissions, has_role

_bearer_scheme = HTTPBearer()
T = TypeVar("T")


def require_found(entity: Optional[T], resource_name: str = "Resource") -> T:
    """
    Return the entity or raise 404. Use after a get_*_by_id (or similar) call.

    Example:
        user = require_found(get_user_by_id(db, user_id), "User")
    """
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{resource_name} not found",
        )
    return entity


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency to get current authenticated user (HTTP Bearer token).
    Use this for protected API endpoints. Resolves token via auth service to avoid
    circular imports (dependencies does not depend on auth router).
    """
    return get_user_from_token_or_raise(
        db,
        credentials.credentials,
        logger_msg="Could not validate credentials (dependencies)",
    )


# ==================== Permission Dependencies ====================

def require_permission(permission_name: str):
    """
    Dependency factory to require a specific permission.

    Usage:
        @router.get("/endpoint")
        def my_endpoint(
            user: User = Depends(require_permission("read")),
            db: Session = Depends(get_db)
        ):
            ...
    """
    def permission_check(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not has_permission(db, current_user, permission_name):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission_name}' required"
            )
        return current_user
    return permission_check


def require_any_permission(permission_names: List[str]):
    """
    Dependency factory to require any of the specified permissions.

    Usage:
        @router.get("/endpoint")
        def my_endpoint(
            user: User = Depends(require_any_permission(["read", "write"])),
            db: Session = Depends(get_db)
        ):
            ...
    """
    def permission_check(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not has_any_permission(db, current_user, permission_names):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"One of the following permissions required: {', '.join(permission_names)}"
            )
        return current_user
    return permission_check


def require_all_permissions(permission_names: List[str]):
    """
    Dependency factory to require all of the specified permissions.

    Usage:
        @router.get("/endpoint")
        def my_endpoint(
            user: User = Depends(require_all_permissions(["read", "write"])),
            db: Session = Depends(get_db)
        ):
            ...
    """
    def permission_check(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not has_all_permissions(db, current_user, permission_names):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"All of the following permissions required: {', '.join(permission_names)}"
            )
        return current_user
    return permission_check


def require_role(role_name: str):
    """
    Dependency factory to require a specific role
    
    Usage:
        @router.get("/endpoint")
        def my_endpoint(
            user: User = Depends(require_role("Admin")),
            db: Session = Depends(get_db)
        ):
            ...
    """
    def role_check(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if not has_role(db, current_user, role_name):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' required"
            )
        return current_user
    return role_check
