import logging
import secrets
from datetime import timedelta
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm, HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.auth import LoginRequest, LoginResponse, SignupRequest, SignupResponse
from app.models.user import User
from app.services.auth_service import (
    authenticate_user,
    create_user,
    create_access_token,
    get_user_from_token_or_raise,
    get_user_by_email,
    create_user_from_sso,
    get_microsoft_authorization_url,
    exchange_microsoft_code_for_token,
    get_microsoft_user_info,
)
from app.services.audit_service import log_create, log_execute
from app.core.config import settings
from app.core.exceptions import DefaultRoleNotFoundError

router = APIRouter(prefix="/auth", tags=["authentication"])
logger = logging.getLogger(__name__)

# OAuth2 scheme for token validation (used by Swagger UI "Authorize" button for email/password)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

# HTTPBearer for manual token entry (for SSO tokens in Swagger UI)
bearer_scheme = HTTPBearer()


def get_current_user_oauth2(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Get current user from OAuth2 password bearer (Swagger 'Authorize' / tokenUrl).
    For API endpoints, use dependencies.get_current_user (HTTP Bearer) instead.
    """
    return get_user_from_token_or_raise(
        db, token, logger_msg="Could not validate credentials (OAuth2 scheme)"
    )


def get_current_user_from_bearer(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """
    Get current user from Bearer token (for SSO tokens and manual token entry).

    Use this for endpoints that need to accept tokens from SSO login.
    In Swagger UI, you'll see "HTTPBearer" option with a "Value" field where you can paste your token.
    """
    return get_user_from_token_or_raise(
        db, credentials.credentials, logger_msg="Could not validate credentials (Bearer)"
    )


def _generate_token_response(user: User) -> LoginResponse:
    """Helper function to generate token response (reusable for different auth methods)"""
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=access_token_expires
    )
    return LoginResponse(access_token=access_token, token_type="bearer")


# ==================== Registration ====================
@router.post("/register", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def register(
    user_data: SignupRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> SignupResponse:
    """Register a new user with email and password"""
    # Check if user already exists
    existing_user = get_user_by_email(db, email=user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user (assigns default Member role)
    try:
        new_user = create_user(db, user_data)
    except DefaultRoleNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server setup incomplete: default roles missing. Contact administrator.",
        )

    log_create(
        db, None, "User", new_user.id, new_user,
        description="User self-registered",
        request=request,
        exclude_fields=["password"],
    )

    return SignupResponse(
        id=new_user.id,
        name=new_user.name,
        email=new_user.email,
        created_at=new_user.created_at,
        updated_at=new_user.updated_at
    )


# ==================== Authentication Endpoints ====================
@router.post("/login", response_model=LoginResponse)
def login(
    login_data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Login with email and password
    
    Send JSON: {"email": "user@example.com", "password": "password123"}
    Returns: {"access_token": "...", "token_type": "bearer"}
    """
    user = authenticate_user(db, login_data.email, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    log_execute(
        db, user.id, "User", user.id,
        description="User login (email/password)",
        request=request,
    )
    return _generate_token_response(user)


@router.post("/token", response_model=LoginResponse)
def token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> LoginResponse:
    """
    OAuth2 token endpoint (for Swagger UI "Authorize" button)
    
    This accepts form data format required by OAuth2 standard.
    In Swagger UI "Authorize" button:
    - username: your email address
    - password: your password
    - client_id: leave empty (optional)
    - client_secret: leave empty (optional)
    """
    # form_data.username is actually the email in our case
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    log_execute(
        db, user.id, "User", user.id,
        description="User login (OAuth2 token)",
        request=request,
    )
    return _generate_token_response(user)


# ==================== User Management ====================
@router.post("/logout")
def logout(current_user: User = Depends(get_current_user_from_bearer)):
    """Logout endpoint (client should discard token)"""
    return {"message": "Successfully logged out"}


@router.get("/me", response_model=dict)
def get_current_user_info(current_user: User = Depends(get_current_user_from_bearer)) -> dict:
    """
    Get current authenticated user information
    
    Requires: Bearer token in Authorization header
    Example: Authorization: Bearer <your_token_here>
    
    In Swagger UI:
    1. Click "Authorize" button
    2. You'll see "HTTPBearer" option with a "Value" field
    3. Paste your token (from /login, /token, or /microsoft/callback response)
    4. Click "Authorize"
    5. Now try this endpoint!
    """
    return {
        "id": str(current_user.id),
        "name": current_user.name,
        "email": current_user.email,
        "provider": current_user.provider,
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "updated_at": current_user.updated_at.isoformat() if current_user.updated_at else None
    }


# ==================== SSO Endpoints ====================
@router.get("/microsoft/login")
def microsoft_login():
    """
    Initiate Microsoft SSO login.
    Sets a signed state cookie for CSRF protection; state is verified in callback.
    """
    state = secrets.token_urlsafe(32)
    auth_url = get_microsoft_authorization_url(state=state)
    response = RedirectResponse(url=auth_url)
    response.set_cookie(
        key="sso_state",
        value=state,
        httponly=True,
        max_age=600,
        samesite="lax",
    )
    return response


@router.get("/microsoft/callback")
async def microsoft_callback(
    request: Request,
    code: str,
    state: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Microsoft OAuth2 callback. Validates code and state (CSRF), then redirects
    to frontend with token in URL fragment (not query) so it is not sent to the server.
    """
    if not code or not code.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing or invalid authorization code",
        )
    state_from_cookie = request.cookies.get("sso_state")
    if not state or not state_from_cookie or state != state_from_cookie:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing state (CSRF check failed)",
        )
    try:
        token_response = await exchange_microsoft_code_for_token(code)
        access_token = token_response.get("access_token")

        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to get access token from Microsoft",
            )

        user_info = await get_microsoft_user_info(access_token)
        email = user_info.get("mail") or user_info.get("userPrincipalName")
        provider_id = user_info.get("id")
        # Full name: displayName, or givenName + surname
        name = user_info.get("displayName")
        if not name and (user_info.get("givenName") or user_info.get("surname")):
            name = f"{user_info.get('givenName') or ''} {user_info.get('surname') or ''}".strip() or None

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not get email from Microsoft",
            )

        try:
            user = create_user_from_sso(
                db=db,
                email=email,
                provider="microsoft",
                provider_id=provider_id,
                name=name,
            )
        except DefaultRoleNotFoundError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Server setup incomplete: default roles missing. Contact administrator.",
            )
        log_execute(
            db, user.id, "User", user.id,
            description="Microsoft SSO login",
            metadata={"provider": "microsoft"},
            request=request,
        )
        token_response = _generate_token_response(user)
        frontend_url = settings.FRONTEND_URL.rstrip("/")
        redirect_url = f"{frontend_url}/dashboard#token={token_response.access_token}"
        response = RedirectResponse(url=redirect_url)
        response.delete_cookie("sso_state")
        return response

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Microsoft OAuth error: {str(e)}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("SSO callback failed", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SSO authentication failed. Please try again.",
        ) from e