import httpx
from typing import Optional, Dict
from app.core.config import settings


def get_microsoft_authorization_url(state: Optional[str] = None) -> str:
    """
    Generate Microsoft OAuth2 authorization URL
    
    Args:
        state: Optional state parameter for CSRF protection
    
    Returns:
        Authorization URL
    """
    params = {
        "client_id": settings.MICROSOFT_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
        "response_mode": "query",
        "scope": "openid email profile User.Read",
        "state": state or "microsoft_sso"
    }
    
    # Build URL with query parameters
    query_string = "&".join([f"{k}={v}" for k, v in params.items()])
    return f"{settings.MICROSOFT_AUTHORIZATION_URL}?{query_string}"


async def exchange_microsoft_code_for_token(code: str) -> Dict:
    """
    Exchange authorization code for access token
    
    Args:
        code: Authorization code from Microsoft callback
    
    Returns:
        Token response dictionary
    """
    data = {
        "client_id": settings.MICROSOFT_CLIENT_ID,
        "client_secret": settings.MICROSOFT_CLIENT_SECRET,
        "code": code,
        "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
        "grant_type": "authorization_code"
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.MICROSOFT_TOKEN_URL,
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        response.raise_for_status()
        return response.json()


async def get_microsoft_user_info(access_token: str) -> Dict:
    """
    Get user information from Microsoft Graph API
    
    Args:
        access_token: Microsoft access token
    
    Returns:
        User information dictionary
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            settings.MICROSOFT_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"}
        )
        response.raise_for_status()
        return response.json()