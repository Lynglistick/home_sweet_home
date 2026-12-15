"""Thread-safe, process-local sliding-window request limiter."""

from __future__ import annotations

import os
from collections import defaultdict, deque
from math import ceil
from threading import Lock
from time import monotonic
from typing import Callable

from fastapi import HTTPException


class MemoryRateLimiter:
    """Limit accepted requests per client over a rolling time window.

    State is held in memory and protected between threads in one process.
    It is intentionally not a distributed limiter.
    """

    def __init__(
        self,
        limit: int = 60,
        window_seconds: float = 60.0,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if limit < 1 or window_seconds <= 0:
            raise ValueError("Лимит должен быть положительным, окно — больше нуля")
        self.limit = limit
        self.window_seconds = float(window_seconds)
        self.clock = clock
        self._history: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    @classmethod
    def from_environment(cls) -> "MemoryRateLimiter":
        limit = int(os.getenv("RATE_LIMIT_REQUESTS", "60"))
        window = float(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
        return cls(limit=limit, window_seconds=window)

    def check(self, client_id: str) -> None:
        """Record an accepted request or raise HTTP 429 with Retry-After."""

        with self._lock:
            now = self.clock()
            history = self._history[client_id]
            cutoff = now - self.window_seconds
            while history and history[0] <= cutoff:
                history.popleft()

            if len(history) >= self.limit:
                retry_after = max(1, ceil(history[0] + self.window_seconds - now))
                raise HTTPException(
                    status_code=429,
                    detail="Лимит запросов исчерпан. Повторите обращение позже.",
                    headers={"Retry-After": str(retry_after)},
                )

            history.append(now)
