"""
Admin API: user CRUD and block/unblock.
All endpoints require Admin role.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User
from app.api.v1.dependencies import require_role, require_found
from app.schemas.admin import AdminCreateUserRequest, AdminUserResponse, AdminUserListResponse
from app.services.role_service import (
    get_permissions_for_role_ids,
    roles_to_response_bulk,
)
from app.services.admin_service import (
    add_user,
    list_users,
    get_user_by_id,
    delete_user,
    block_user,
    unblock_user,
    user_to_admin_response,
)
from app.services.role_service import (
    get_user_roles,
    get_roles_for_user_ids,
)
from app.services.audit_service import log_create, log_update, log_delete

RequireAdmin = require_role("Admin")
router = APIRouter()


@router.post("/users", response_model=AdminUserResponse, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    body: AdminCreateUserRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
):
    """Create a new user. If role_ids is empty, assigns default Member role."""
    user = add_user(db, email=body.email, password=body.password, name=body.name, role_ids=body.role_ids)
    log_create(
        db, current_user.id, "User", user.id, user,
        description="Admin created user",
        request=request,
        exclude_fields=["password"],
    )
    roles = get_user_roles(db, user.id)
    role_responses = roles_to_response_bulk(db, roles)
    return user_to_admin_response(user, role_responses)


@router.get("/users", response_model=AdminUserListResponse)
def admin_list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: str | None = Query(None, description="Search by email"),
    is_active: bool | None = Query(None, description="Filter by active status"),
    count_total: bool = Query(True, description="If False, skip COUNT query; use has_more for pagination"),
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
) -> AdminUserListResponse:
    """List users with optional search and is_active filter."""
    users, total, has_more = list_users(
        db, skip=skip, limit=limit, search=search, is_active=is_active, count_total=count_total
    )
    user_ids = [u.id for u in users]
    roles_by_user = get_roles_for_user_ids(db, user_ids)
    all_role_ids = [r.id for roles in roles_by_user.values() for r in roles]
    permissions_by_role_id = get_permissions_for_role_ids(db, all_role_ids)
    items = [
        user_to_admin_response(
            u,
            roles_to_response_bulk(db, roles_by_user.get(u.id, []), permissions_by_role_id),
        )
        for u in users
    ]
    return AdminUserListResponse(users=items, total=total, skip=skip, limit=limit, has_more=has_more)


@router.get("/users/{user_id}", response_model=AdminUserResponse)
def admin_get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
):
    """Get a user by ID."""
    user = require_found(get_user_by_id(db, user_id), "User")
    roles = get_user_roles(db, user.id)
    role_responses = roles_to_response_bulk(db, roles)
    return user_to_admin_response(user, role_responses)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_user(
    user_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
) -> None:
    """Permanently delete a user."""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account",
        )
    user = require_found(get_user_by_id(db, user_id), "User")
    log_delete(
        db, current_user.id, "User", user_id, user,
        description="Admin deleted user",
        request=request,
        exclude_fields=["password"],
    )
    delete_user(db, user_id)


@router.post("/users/{user_id}/block", response_model=AdminUserResponse)
def admin_block_user(
    user_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
):
    """Block a user (is_active=False). Blocked users cannot log in or use the API."""
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot block your own account",
        )
    user_before = require_found(get_user_by_id(db, user_id), "User")
    user = require_found(block_user(db, user_id), "User")
    log_update(
        db, current_user.id, "User", user_id, user_before, user,
        description="Admin blocked user",
        request=request,
        exclude_fields=["password"],
    )
    roles = get_user_roles(db, user.id)
    role_responses = roles_to_response_bulk(db, roles)
    return user_to_admin_response(user, role_responses)


@router.post("/users/{user_id}/unblock", response_model=AdminUserResponse)
def admin_unblock_user(
    user_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
) -> AdminUserResponse:
    """Unblock a user (is_active=True)."""
    user_before = require_found(get_user_by_id(db, user_id), "User")
    user = require_found(unblock_user(db, user_id), "User")
    log_update(
        db, current_user.id, "User", user_id, user_before, user,
        description="Admin unblocked user",
        request=request,
        exclude_fields=["password"],
    )
    roles = get_user_roles(db, user.id)
    role_responses = roles_to_response_bulk(db, roles)
    return user_to_admin_response(user, role_responses)
