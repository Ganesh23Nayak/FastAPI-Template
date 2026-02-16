from pydantic_settings import BaseSettings
from pydantic import ConfigDict, model_validator
from typing import Any, Dict, List, Optional
from urllib.parse import quote_plus

# Default CORS origins when BACKEND_CORS_ORIGINS is not set in .env
DEFAULT_CORS_ORIGINS: List[str] = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


class Settings(BaseSettings):
    PROJECT_NAME: str
    VERSION: str

    DB_NAME: str
    DB_PORT: int
    DB_USER: str
    DB_HOST: str
    DB_PASSWORD: str

    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # Microsoft OAuth Settings
    MICROSOFT_CLIENT_ID: str
    MICROSOFT_CLIENT_SECRET: str
    MICROSOFT_TENANT_ID: str
    MICROSOFT_REDIRECT_URI: str

    # Frontend URL for redirects
    FRONTEND_URL: str = "http://localhost:5173"
    # CORS allowed origins (comma-separated). If empty, uses DEFAULT_CORS_ORIGINS (localhost:5173 + 127.0.0.1:5173).
    BACKEND_CORS_ORIGINS: str = ""


    @property
    def MICROSOFT_AUTHORIZATION_URL(self) -> str:
        """Microsoft OAuth2 authorization URL"""
        return f"https://login.microsoftonline.com/{self.MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize"

    @property
    def MICROSOFT_TOKEN_URL(self) -> str:
        """Microsoft OAuth2 token URL"""
        return f"https://login.microsoftonline.com/{self.MICROSOFT_TENANT_ID}/oauth2/v2.0/token"

    @property
    def MICROSOFT_USERINFO_URL(self) -> str:
        """Microsoft Graph API user info URL"""
        return "https://graph.microsoft.com/v1.0/me"

    @property
    def DATABASE_URL(self) -> str:
        password = quote_plus(self.DB_PASSWORD)
        return f"postgresql+psycopg2://{self.DB_USER}:{password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @model_validator(mode="after")
    def validate_critical_settings(self) -> "Settings":
        """Validate critical settings at load time."""
        if self.ACCESS_TOKEN_EXPIRE_MINUTES < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be at least 1")
        if not (self.SECRET_KEY or "").strip():
            raise ValueError("SECRET_KEY must be non-empty")
        return self

    def get_cors_origins_list(self) -> List[str]:
        """CORS origins from BACKEND_CORS_ORIGINS (.env), or DEFAULT_CORS_ORIGINS if not set."""
        raw = (self.BACKEND_CORS_ORIGINS or "").strip()
        if raw:
            origins = [x.strip() for x in raw.split(",") if x.strip()]
        else:
            origins = list(DEFAULT_CORS_ORIGINS)
        seen: set[str] = set()
        out: List[str] = []
        for o in origins:
            if o not in seen:
                seen.add(o)
                out.append(o)
        return out




    model_config = ConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # Ignore extra env vars (e.g. STORAGE_*) so .env does not break startup
    )


settings = Settings()