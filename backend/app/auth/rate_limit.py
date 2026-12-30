"""Minimal in-memory rate limiting for authentication endpoints.

Note: process-local only (no Redis). Suitable for single-instance demo/dev.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status


class InMemoryRateLimiter:
    def __init__(self, *, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._entries: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._entries.get(key)
            if bucket is None:
                bucket = deque()
                self._entries[key] = bucket
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many login attempts. Please try again later.",
                )
            bucket.append(now)
            # Opportunistic cleanup when bucket becomes empty-ish not needed; keep simple.


login_rate_limiter = InMemoryRateLimiter(max_attempts=10, window_seconds=60)
password_reset_rate_limiter = InMemoryRateLimiter(max_attempts=10, window_seconds=60)


def enforce_login_rate_limit(request: Request, usn: str) -> None:
    client_host = request.client.host if request.client else "unknown"
    key = f"login:{client_host}:{usn.strip().upper()}"
    login_rate_limiter.check(key)


def enforce_password_reset_rate_limit(request: Request) -> None:
    client_host = request.client.host if request.client else "unknown"
    key = f"password-reset:{client_host}"
    try:
        password_reset_rate_limiter.check(key)
    except HTTPException:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password change requests. Please try again later.",
        )
