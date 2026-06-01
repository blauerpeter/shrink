"""A small in-memory token-bucket rate limiter.

Per-client (keyed by IP) buckets refill continuously at ``rate`` tokens per
second up to ``capacity``. This is process-local — fine for a single instance
or a demo; a multi-instance deployment would back this with Redis.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass
class _Bucket:
    tokens: float
    last_refill: float


class RateLimiter:
    def __init__(self, capacity: int = 20, rate: float = 5.0) -> None:
        self.capacity = capacity
        self.rate = rate
        self._buckets: dict[str, _Bucket] = {}
        self._lock = threading.Lock()
        # Injected so tests can advance time deterministically.
        self._clock = time.monotonic

    def allow(self, key: str) -> bool:
        now = self._clock()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                self._buckets[key] = _Bucket(tokens=self.capacity - 1, last_refill=now)
                return True
            elapsed = now - bucket.last_refill
            bucket.tokens = min(self.capacity, bucket.tokens + elapsed * self.rate)
            bucket.last_refill = now
            if bucket.tokens >= 1:
                bucket.tokens -= 1
                return True
            return False
