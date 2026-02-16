"""
Global exception handling and error response format.
Domain exceptions (e.g. UserAlreadyExistsError) are raised by services and mapped to HTTP in endpoints.
"""
import logging
from typing import Any, Dict

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

# ==================== Domain Exceptions ====================


class UserAlreadyExistsError(ValueError):
    """Raised when creating a user with an email that is already registered."""

    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"User with email '{email}' already exists")


class DefaultRoleNotFoundError(ValueError):
    """Raised when the default Member role does not exist (e.g. before running create_admin_user)."""

    def __init__(self) -> None:
        super().__init__(
            "Member role not found. Run the create_admin_user script once: python -m app.scripts.create_admin_user"
        )


class RoleNotFoundError(ValueError):
    """Raised when a role is not found by ID or name."""

    def __init__(self, role_id_or_name: str) -> None:
        self.role_id_or_name = role_id_or_name
        super().__init__(f"Role not found: {role_id_or_name}")


class PermissionNotFoundError(ValueError):
    """Raised when a permission is not found by ID or name."""

    def __init__(self, permission_id_or_name: str) -> None:
        self.permission_id_or_name = permission_id_or_name
        super().__init__(f"Permission not found: {permission_id_or_name}")


class PermissionAlreadyExistsError(ValueError):
    """Raised when creating a permission with a name that already exists."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Permission with name '{name}' already exists")


class RoleAlreadyExistsError(ValueError):
    """Raised when creating a role with a name that already exists."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"Role with name '{name}' already exists")


class InvalidPermissionIdsError(ValueError):
    """Raised when one or more permission IDs are invalid (e.g. when assigning to a role)."""

    def __init__(self) -> None:
        super().__init__("One or more permission IDs are invalid")


class CannotChangeSystemRoleNameError(ValueError):
    """Raised when attempting to change the name of a system role."""

    def __init__(self) -> None:
        super().__init__("Cannot change name of system role")


class CannotDeleteSystemRoleError(ValueError):
    """Raised when attempting to delete a system role."""

    def __init__(self) -> None:
        super().__init__("Cannot delete system role")


class PermissionUpdateFailedError(ValueError):
    """Raised when permission update fails unexpectedly."""

    def __init__(self) -> None:
        super().__init__("Failed to update permission")


class RoleUpdateFailedError(ValueError):
    """Raised when role update fails unexpectedly."""

    def __init__(self) -> None:
        super().__init__("Failed to update role")


logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    detail: str,
    detail_key: str = "detail",
) -> Dict[str, Any]:
    """Standard error body for API responses."""
    return {detail_key: detail}


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return 422 with a consistent body for request validation errors."""
    errors = exc.errors()
    detail = "Validation error"
    if errors:
        first = errors[0]
        loc = first.get("loc", ())
        msg = first.get("msg", "")
        if loc and msg:
            detail = f"{'.'.join(str(x) for x in loc if x != 'body')}: {msg}"
    logger.warning("Validation error on %s: %s", request.url.path, detail)
    # 422 Unprocessable Content (validation error)
    return JSONResponse(
        status_code=422,
        content=error_response(422, detail),
    )


async def user_already_exists_handler(request: Request, exc: UserAlreadyExistsError) -> JSONResponse:
    """Map UserAlreadyExistsError to 400."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response(status.HTTP_400_BAD_REQUEST, str(exc)),
    )


async def role_not_found_handler(request: Request, exc: RoleNotFoundError) -> JSONResponse:
    """Map RoleNotFoundError to 404."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=error_response(status.HTTP_404_NOT_FOUND, str(exc)),
    )


async def permission_not_found_handler(request: Request, exc: PermissionNotFoundError) -> JSONResponse:
    """Map PermissionNotFoundError to 404."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=error_response(status.HTTP_404_NOT_FOUND, str(exc)),
    )


def _bad_request_handler(exc: ValueError) -> JSONResponse:
    """Map domain validation/business-rule errors to 400."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response(status.HTTP_400_BAD_REQUEST, str(exc)),
    )


async def permission_already_exists_handler(request: Request, exc: PermissionAlreadyExistsError) -> JSONResponse:
    return _bad_request_handler(exc)


async def role_already_exists_handler(request: Request, exc: RoleAlreadyExistsError) -> JSONResponse:
    return _bad_request_handler(exc)


async def invalid_permission_ids_handler(request: Request, exc: InvalidPermissionIdsError) -> JSONResponse:
    return _bad_request_handler(exc)


async def cannot_change_system_role_name_handler(request: Request, exc: CannotChangeSystemRoleNameError) -> JSONResponse:
    return _bad_request_handler(exc)


async def cannot_delete_system_role_handler(request: Request, exc: CannotDeleteSystemRoleError) -> JSONResponse:
    return _bad_request_handler(exc)


async def permission_update_failed_handler(request: Request, exc: PermissionUpdateFailedError) -> JSONResponse:
    """Map PermissionUpdateFailedError to 500."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, str(exc)),
    )


async def role_update_failed_handler(request: Request, exc: RoleUpdateFailedError) -> JSONResponse:
    """Map RoleUpdateFailedError to 500."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, str(exc)),
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Return 5xx with a safe message for unknown errors; preserve HTTPException (4xx)."""
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )
    logger.exception("Unhandled exception on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "An internal error occurred. Please try again later.",
        ),
    )
