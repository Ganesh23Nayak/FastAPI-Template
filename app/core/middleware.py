"""
Request ID, security headers, and rate-limiting middleware.
"""
import logging
import time
import uuid
from collections import defaultdict
from typing import Callable, Set

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger(__name__)

# Rate limit: limit_type ("auth" | "default") -> (ip -> list of timestamps)
_rate_store: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
# Paths that get stricter rate limiting (auth)
RATE_LIMIT_AUTH_PREFIXES: Set[str] = {"/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/token"}
RATE_LIMIT_AUTH_MAX_REQUESTS = 10
RATE_LIMIT_AUTH_WINDOW_SEC = 60

# Global default (other paths)
RATE_LIMIT_DEFAULT_MAX_REQUESTS = 200
RATE_LIMIT_DEFAULT_WINDOW_SEC = 60


def clear_rate_limit_store() -> None:
    """Clear in-memory rate limit store (for testing)."""
    _rate_store.clear()


def _client_ip(request: Request) -> str:
    """Prefer X-Forwarded-For when behind a proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host or "unknown"
    return "unknown"


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Add X-Request-ID to request state and response headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security-related response headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limit by client IP.
    Stricter limits for auth paths (login, register, token).
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        ip = _client_ip(request)
        now = time.monotonic()

        # Determine limit bucket: "auth" for auth paths, "default" for all others
        is_auth = any(path.startswith(p) for p in RATE_LIMIT_AUTH_PREFIXES)
        if is_auth:
            max_requests = RATE_LIMIT_AUTH_MAX_REQUESTS
            window = RATE_LIMIT_AUTH_WINDOW_SEC
            limit_bucket = "auth"
        else:
            max_requests = RATE_LIMIT_DEFAULT_MAX_REQUESTS
            window = RATE_LIMIT_DEFAULT_WINDOW_SEC
            limit_bucket = "default"

        store = _rate_store[limit_bucket]
        timestamps = store[ip]
        # Prune old
        timestamps[:] = [t for t in timestamps if now - t < window]
        if len(timestamps) >= max_requests:
            logger.warning("Rate limit exceeded for ip=%s path=%s", ip, path)
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
            )
        timestamps.append(now)

        return await call_next(request)
