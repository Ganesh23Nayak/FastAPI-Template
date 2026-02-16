"""
Admin API: user CRUD, block/unblock, assign/remove roles.
All endpoints require Admin role. Split into admin_users and admin_roles.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import admin_users, admin_roles

router = APIRouter(prefix="/admin", tags=["admin"])
router.include_router(admin_users.router)
router.include_router(admin_roles.router)
