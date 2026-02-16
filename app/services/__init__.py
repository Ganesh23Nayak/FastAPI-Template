"""
Business logic and integrations.

Re-exports common entry points for convenience. Prefer explicit imports from
subpackages (e.g. app.services.role_service, app.services.auth_service) when
you need many symbols.
"""
from app.services.role_service import (
    has_permission,
    has_any_permission,
    has_all_permissions,
    has_role,
)
from app.services.auth_service import get_user_from_token_or_raise

__all__ = [
    "has_permission",
    "has_any_permission",
    "has_all_permissions",
    "has_role",
    "get_user_from_token_or_raise",
]
