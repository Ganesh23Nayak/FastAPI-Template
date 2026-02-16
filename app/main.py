from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError

from app.core.config import settings
from app.core.exceptions import (
    validation_exception_handler,
    generic_exception_handler,
    user_already_exists_handler,
    role_not_found_handler,
    permission_not_found_handler,
    permission_already_exists_handler,
    role_already_exists_handler,
    invalid_permission_ids_handler,
    cannot_change_system_role_name_handler,
    cannot_delete_system_role_handler,
    permission_update_failed_handler,
    role_update_failed_handler,
    UserAlreadyExistsError,
    RoleNotFoundError,
    PermissionNotFoundError,
    PermissionAlreadyExistsError,
    RoleAlreadyExistsError,
    InvalidPermissionIdsError,
    CannotChangeSystemRoleNameError,
    CannotDeleteSystemRoleError,
    PermissionUpdateFailedError,
    RoleUpdateFailedError,
)
from app.core.middleware import (
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
)
from app.db import get_cached_db_health
from app.api.v1 import api_router

# Import all models so they're registered with SQLAlchemy Base (relationship resolution at startup)
import app.models  # noqa: F401


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION
)

# Enable CORS (base origins + CORS_EXTRA_ORIGINS from env for staging etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,  # Only compress responses > 1KB
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestIDMiddleware)

app.include_router(api_router)

# Global exception handlers for consistent error responses
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(UserAlreadyExistsError, user_already_exists_handler)
app.add_exception_handler(RoleNotFoundError, role_not_found_handler)
app.add_exception_handler(PermissionNotFoundError, permission_not_found_handler)
app.add_exception_handler(PermissionAlreadyExistsError, permission_already_exists_handler)
app.add_exception_handler(RoleAlreadyExistsError, role_already_exists_handler)
app.add_exception_handler(InvalidPermissionIdsError, invalid_permission_ids_handler)
app.add_exception_handler(CannotChangeSystemRoleNameError, cannot_change_system_role_name_handler)
app.add_exception_handler(CannotDeleteSystemRoleError, cannot_delete_system_role_handler)
app.add_exception_handler(PermissionUpdateFailedError, permission_update_failed_handler)
app.add_exception_handler(RoleUpdateFailedError, role_update_failed_handler)
app.add_exception_handler(Exception, generic_exception_handler)


@app.get("/")
def read_root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME}",
        "version": f"{settings.VERSION}",
        "docs_url": "/docs",
    }


@app.get("/health")
def health_liveness():
    """Liveness: no DB check. Use /health/ready for readiness."""
    return {"status": "healthy", "version": settings.VERSION}


@app.get("/health/ready")
def health_readiness():
    """Readiness: includes DB connectivity (cached for a short period)."""
    db_ok = get_cached_db_health()
    return {
        "status": "healthy" if db_ok else "degraded",
        "version": settings.VERSION,
        "database": "connected" if db_ok else "disconnected",
    }