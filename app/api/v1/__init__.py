from fastapi import APIRouter

from app.api.v1.endpoints import auth, admin, roles

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/api/v1")
api_router.include_router(admin.router, prefix="/api/v1")
api_router.include_router(roles.router, prefix="/api/v1")