"""
Admin service: user management for administrators.

Structure (follows project folder structure):
- crud/          — DB operations: get_user_by_id, list_users, delete_user, block_user, unblock_user
- admin_service  — Orchestration: add_user (create user + assign roles); user_to_admin_response (build DTO)
"""
from .admin_service import add_user, user_to_admin_response
from .crud import (
    get_user_by_email,
    get_user_by_id,
    list_users,
    delete_user,
    block_user,
    unblock_user,
)

__all__ = [
    "add_user",
    "user_to_admin_response",
    "get_user_by_email",
    "get_user_by_id",
    "list_users",
    "delete_user",
    "block_user",
    "unblock_user",
]
