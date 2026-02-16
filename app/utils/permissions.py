"""
Generic Permission constants for role-based access control

This is a simple, generic permission system that can be extended
for specific project needs. Start with basic CRUD permissions.
"""
from enum import Enum
from typing import List, Dict


class Permission(str, Enum):
    """Generic permissions - can be extended for specific projects"""
    
    # Basic CRUD permissions (generic, can be applied to any resource)
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    
    # Role and user management (for admin tasks)
    MANAGE_ROLES = "manage_roles"
    ASSIGN_ROLES = "assign_roles"
    MANAGE_USERS = "manage_users"


# Permission groups for easy role assignment
PERMISSION_GROUPS: Dict[str, List[Permission]] = {
    "admin": [
        Permission.READ,
        Permission.WRITE,
        Permission.DELETE,
        Permission.MANAGE_ROLES,
        Permission.ASSIGN_ROLES,
        Permission.MANAGE_USERS,
    ],
    "member": [
        Permission.READ,
        Permission.WRITE,
    ],
}


def get_all_permissions() -> List[str]:
    """Get list of all permission values"""
    return [permission.value for permission in Permission]


def get_permissions_by_group(group_name: str) -> List[str]:
    """Get permissions for a specific group"""
    if group_name not in PERMISSION_GROUPS:
        return []
    return [perm.value for perm in PERMISSION_GROUPS[group_name]]


def get_permission_categories() -> Dict[str, List[str]]:
    """Get permissions grouped by category"""
    categories = {
        "Basic Operations": [
            Permission.READ.value,
            Permission.WRITE.value,
            Permission.DELETE.value,
        ],
        "Administration": [
            Permission.MANAGE_ROLES.value,
            Permission.ASSIGN_ROLES.value,
            Permission.MANAGE_USERS.value,
        ],
    }
    return categories
