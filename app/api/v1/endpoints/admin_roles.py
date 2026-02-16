"""
Admin API: assign/remove user roles and get user roles.
All endpoints require Admin role.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User
from app.api.v1.dependencies import require_role, require_found
from app.schemas.role import UserRolesResponse
from app.services.role_service import (
    assign_role_to_user,
    remove_role_from_user,
    get_user_roles,
    roles_to_response_bulk,
)
from app.services.admin_service import get_user_by_id
from app.services.audit_service import log_execute

RequireAdmin = require_role("Admin")
router = APIRouter()


@router.post("/users/{user_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_assign_role(
    user_id: UUID,
    role_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
):
    """Assign a role to a user."""
    require_found(get_user_by_id(db, user_id), "User")
    try:
        success = assign_role_to_user(db, user_id, role_id, assigned_by=current_user.id)
    except HTTPException:
        raise
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to assign role (e.g. role not found or already assigned)",
        )
    log_execute(
        db, current_user.id, "User", user_id,
        description="Admin assigned role to user",
        metadata={"role_id": str(role_id)},
        request=request,
    )


@router.delete("/users/{user_id}/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_remove_role(
    user_id: UUID,
    role_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
) -> None:
    """Remove a role from a user."""
    require_found(get_user_by_id(db, user_id), "User")
    if not remove_role_from_user(db, user_id, role_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User or role assignment not found",
        )
    log_execute(
        db, current_user.id, "User", user_id,
        description="Admin removed role from user",
        metadata={"role_id": str(role_id)},
        request=request,
    )


@router.get("/users/{user_id}/roles", response_model=UserRolesResponse)
def admin_get_user_roles(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(RequireAdmin),
) -> UserRolesResponse:
    """Get all roles for a user."""
    require_found(get_user_by_id(db, user_id), "User")
    roles = get_user_roles(db, user_id)
    role_responses = roles_to_response_bulk(db, roles)
    return UserRolesResponse(user_id=user_id, roles=role_responses, total=len(role_responses))
