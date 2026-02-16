import logging
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID
import bcrypt

from app.core.config import settings
from app.core.exceptions import DefaultRoleNotFoundError
from app.models.user import User
from app.schemas.auth import SignupRequest
from app.db.user_queries import get_user_by_email
from app.services.role_service import get_role_by_name, assign_role_to_user

logger = logging.getLogger(__name__)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt"""
    # Encode password to bytes
    password_bytes = password.encode('utf-8')
    # Generate salt and hash password
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    # Return as string
    return hashed.decode('utf-8')


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Authenticate user with email and password (only for local users)"""
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not user.is_active:
        return None  # Blocked users cannot log in

    # SSO users don't have passwords
    if user.provider and user.provider != "local":
        return None  # SSO users can't login with password
    
    if not user.password:
        return None  # User has no password set
    
    if not verify_password(password, user.password):
        return None
    return user
    

def _assign_default_member_role(db: Session, user_id: UUID) -> None:
    """Assign the default Member role to a user. Raises DefaultRoleNotFoundError if Member role does not exist."""
    member_role = get_role_by_name(db, "Member")
    if not member_role:
        raise DefaultRoleNotFoundError()
    assign_role_to_user(db, user_id, member_role.id, assigned_by=None)


def create_user(db: Session, user: SignupRequest) -> User:
    """Create a new local user with email and password and assign default Member role."""
    hashed_password = get_password_hash(user.password)
    db_user = User(
        email=user.email,
        password=hashed_password,
        provider="local",
        name=user.name,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    _assign_default_member_role(db, db_user.id)
    return db_user


def decode_token(token: str) -> Optional[str]:
    """Decode JWT token and return email (subject)"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if not email:
            return None
        return email
    except JWTError as e:
        # Token is invalid, expired, or malformed
        return None
    except Exception as e:
        # Catch any other unexpected errors
        return None


def get_user_from_token(db: Session, token: str) -> Optional[User]:
    """Get user from JWT token - service layer logic. Returns None if user is blocked."""
    email = decode_token(token)
    if email is None:
        return None
    user = get_user_by_email(db, email=email)
    if user and not user.is_active:
        return None  # Blocked users cannot access protected endpoints
    return user


def get_user_from_token_or_raise(
    db: Session,
    token: str,
    logger_msg: str = "Could not validate credentials",
) -> User:
    """
    Resolve user from JWT token or raise 401. Shared by auth endpoints and dependencies.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials. Please check your token.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token or not token.strip():
        raise credentials_exception
    try:
        user = get_user_from_token(db, token)
        if user is None:
            raise credentials_exception
        return user
    except HTTPException:
        raise
    except Exception:
        logger.exception(logger_msg)
        raise credentials_exception



def create_user_from_sso(
    db: Session,
    email: str,
    provider: str,
    provider_id: str,
    name: Optional[str] = None,
) -> User:
    """Create or get user from SSO provider. Optionally set/update full name (e.g. from Microsoft displayName)."""
    user = get_user_by_email(db, email=email)

    if user:
        if not user.provider:
            user.provider = provider
            user.provider_id = provider_id
        if name and not user.name:
            user.name = name
        db.commit()
        db.refresh(user)
        return user

    new_user = User(
        email=email,
        password=None,
        provider=provider,
        provider_id=provider_id,
        name=name,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    _assign_default_member_role(db, new_user.id)
    return new_user