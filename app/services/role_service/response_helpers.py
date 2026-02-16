"""
Build RoleResponse (role + permissions) for API responses.
Used by admin and roles endpoints via role_service.
"""
from typing import Dict, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role
from app.schemas.permission import PermissionResponse
from app.schemas.role import RoleResponse
from app.services.role_service.crud import get_role_permissions, get_permissions_for_role_ids


def role_to_response(db: Session, role: Role) -> RoleResponse:
    """Build a RoleResponse with permissions for a single role."""
    perms = get_role_permissions(db, role.id)
    role_dict = RoleResponse.model_validate(role).model_dump()
    role_dict["permissions"] = [PermissionResponse.model_validate(p) for p in perms]
    return RoleResponse(**role_dict)


def roles_to_response(db: Session, roles: list[Role]) -> list[RoleResponse]:
    """Build RoleResponse list with permissions for multiple roles (N queries). Use roles_to_response_bulk for many roles."""
    return [role_to_response(db, r) for r in roles]


def roles_to_response_bulk(
    db: Session,
    roles: list[Role],
    permissions_by_role_id: Dict[UUID, List[Permission]] | None = None,
) -> list[RoleResponse]:
    """
    Build RoleResponse list with permissions in one or two queries.
    If permissions_by_role_id is None, fetches permissions for all role ids in one query.
    """
    if not roles:
        return []
    if permissions_by_role_id is None:
        role_ids = [r.id for r in roles]
        permissions_by_role_id = get_permissions_for_role_ids(db, role_ids)
    result: list[RoleResponse] = []
    for role in roles:
        perms = permissions_by_role_id.get(role.id, [])
        role_dict = RoleResponse.model_validate(role).model_dump()
        role_dict["permissions"] = [PermissionResponse.model_validate(p) for p in perms]
        result.append(RoleResponse(**role_dict))
    return result
