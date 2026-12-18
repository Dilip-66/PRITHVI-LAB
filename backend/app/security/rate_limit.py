"""A tiny in-memory sliding-window rate limiter.

Used to slow down brute-force attempts against join codes and group
PINs. This is per-process best effort; it is not a substitute for
network-level controls and is deliberately conservative.
"""

import threading
import time
from collections import deque


class SlidingWindowRateLimiter:
    def __init__(self, max_attempts: int, window_seconds: float) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive.")
        self._max_attempts = max_attempts
        self._window = float(window_seconds)
        self._attempts: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str) -> bool:
        """Record an attempt; True when it is within the limit."""
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            bucket = self._attempts.setdefault(key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self._max_attempts:
                return False
            bucket.append(now)
            return True

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
