"""
Role Service Module

Provides role and permission management.
- permission_service: Permission CRUD with validation
- role_service: Role CRUD with validation
- assignment_service: Role-permission and user-role assignment; permission-checking helpers
- response_helpers: role_to_response, roles_to_response for API DTOs
"""
from .permission_service import (
    create_permission,
    get_permission_by_id,
    get_permission_by_name,
    get_all_permissions,
    count_permissions,
    update_permission,
    delete_permission,
)
from .crud import get_permissions_by_names, get_permissions_for_role_ids
from .role_service import (
    create_role,
    get_role_by_id,
    get_role_by_name,
    get_roles_by_ids,
    get_all_roles,
    count_roles,
    update_role,
    delete_role,
)
from .assignment_service import (
    assign_permission_to_role,
    remove_permission_from_role,
    get_role_permissions,
    assign_role_to_user,
    remove_role_from_user,
    get_user_roles,
    get_roles_for_user_ids,
    get_user_permissions,
    has_permission,
    has_any_permission,
    has_all_permissions,
    has_role,
)
from .response_helpers import role_to_response, roles_to_response, roles_to_response_bulk

__all__ = [
    "create_permission",
    "get_permission_by_id",
    "get_permission_by_name",
    "get_permissions_by_names",
    "get_permissions_for_role_ids",
    "get_all_permissions",
    "count_permissions",
    "update_permission",
    "delete_permission",
    "create_role",
    "get_role_by_id",
    "get_role_by_name",
    "get_roles_by_ids",
    "get_all_roles",
    "count_roles",
    "update_role",
    "delete_role",
    "assign_permission_to_role",
    "remove_permission_from_role",
    "get_role_permissions",
    "assign_role_to_user",
    "remove_role_from_user",
    "get_user_roles",
    "get_roles_for_user_ids",
    "get_user_permissions",
    "has_permission",
    "has_any_permission",
    "has_all_permissions",
    "has_role",
    "role_to_response",
    "roles_to_response",
    "roles_to_response_bulk",
]
