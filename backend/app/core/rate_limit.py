import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import HTTPException, Request, status
from app.core.config import settings


class RateLimiter:
    """Sliding-window in-memory rate limiter (safe for single-node modular monolith)."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        now = time.time()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please wait a moment before trying again.",
                )
            bucket.append(now)


rate_limiter = RateLimiter()


def enforce_chat_rate_limit(request: Request, user_id: str) -> None:
    if settings.APP_ENV == "testing":
        return
    ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"chat:{user_id}:{ip}", settings.CHAT_RATE_LIMIT_PER_MINUTE, 60)
