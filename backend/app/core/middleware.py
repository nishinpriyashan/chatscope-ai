from collections import defaultdict, deque
import time
from typing import Deque, Dict, Tuple

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings


_RATE_LIMIT_BUCKETS: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)


def clear_rate_limit_buckets() -> None:
    """Clear in-memory sliding-window rate limit counters (useful between tests)."""
    _RATE_LIMIT_BUCKETS.clear()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach defensive HTTP security headers on every response."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Lightweight sliding-window rate limiter for auth and upload endpoints."""

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        path = request.url.path
        limit = None
        bucket_name = None

        if "/auth/" in path and request.method == "POST":
            limit = settings.AUTH_RATE_LIMIT_PER_MINUTE
            bucket_name = "auth"
        elif "/conversations/upload" in path and request.method == "POST":
            limit = settings.UPLOAD_RATE_LIMIT_PER_MINUTE
            bucket_name = "upload"

        if limit is not None and bucket_name is not None:
            client_ip = request.client.host if request.client else "unknown"
            key = (client_ip, bucket_name)
            now = time.monotonic()
            window_start = now - 60.0
            q = _RATE_LIMIT_BUCKETS[key]
            while q and q[0] < window_start:
                q.popleft()
            if len(q) >= limit:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "error": {
                            "code": "RATE_LIMIT_EXCEEDED",
                            "message": "Too many requests. Please try again in a minute.",
                            "details": {},
                        }
                    },
                )
            q.append(now)

        return await call_next(request)
