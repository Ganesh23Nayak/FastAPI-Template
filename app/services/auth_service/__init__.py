from .auth_service import (
    verify_password,
    get_password_hash,
    create_access_token,
    authenticate_user,
    create_user,
    decode_token,
    get_user_from_token,
    get_user_from_token_or_raise,
    create_user_from_sso,
)
from app.db.user_queries import get_user_by_email
from .microsoft_sso import (
    get_microsoft_authorization_url,
    exchange_microsoft_code_for_token,
    get_microsoft_user_info
)

__all__ = [
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "authenticate_user",
    "create_user",
    "get_user_by_email",
    "decode_token",
    "get_user_from_token",
    "get_user_from_token_or_raise",
    "create_user_from_sso",
    "get_microsoft_authorization_url",
    "exchange_microsoft_code_for_token",
    "get_microsoft_user_info"
]