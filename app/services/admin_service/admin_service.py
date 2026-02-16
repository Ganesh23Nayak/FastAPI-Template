"""
Admin service: orchestration for adding users (create user + assign roles).
List/get/delete/block/unblock are in crud/.
Helper to build admin user DTO (user + roles) for API responses.
"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session

from app.core.exceptions import UserAlreadyExistsError
from app.models.user import User
from app.schemas.admin import AdminUserResponse
from app.schemas.role import RoleResponse
from app.services.admin_service.crud.user_crud import get_user_by_email
from app.services.auth_service import get_password_hash
from app.services.role_service import get_role_by_name, get_roles_by_ids
from app.services.role_service.crud.user_role_crud import assign_roles_to_user_bulk


def user_to_admin_response(user: User, roles: list[RoleResponse]) -> AdminUserResponse:
    """Build AdminUserResponse DTO from User and list of RoleResponse (for admin API)."""
    return AdminUserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        is_active=user.is_active,
        provider=user.provider,
        created_at=user.created_at,
        updated_at=user.updated_at,
        roles=roles,
    )


def add_user(
    db: Session,
    email: str,
    password: str,
    name: Optional[str] = None,
    role_ids: Optional[List[UUID]] = None,
) -> User:
    """
    Create a new user (admin-only). If role_ids is None or empty, assigns default Member role.
    Otherwise assigns the given roles.
    Raises UserAlreadyExistsError if email is already registered.
    """
    if get_user_by_email(db, email):
        raise UserAlreadyExistsError(email)
    hashed = get_password_hash(password)
    user = User(
        email=email,
        password=hashed,
        provider="local",
        is_active=True,
        name=name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    # Assign roles in one transaction (batch insert, single commit)
    if role_ids:
        roles = get_roles_by_ids(db, role_ids)
        role_id_list = [r.id for r in roles]
        assign_roles_to_user_bulk(db, user.id, role_id_list, assigned_by=None)
    else:
        member_role = get_role_by_name(db, "Member")
        if member_role:
            assign_roles_to_user_bulk(db, user.id, [member_role.id], assigned_by=None)
    return user
