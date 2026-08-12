from __future__ import annotations

from dataclasses import dataclass
import random


RETRYABLE_STATUSES = frozenset({408, 425, 429, 500, 502, 503, 504})


def parse_retry_after(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        return None
    return max(0.0, seconds)


@dataclass(frozen=True, slots=True)
class BackoffPolicy:
    max_attempts: int = 3
    base_delay: float = 0.5
    max_delay: float = 10.0
    jitter: float = 0.1

    def delay(self, retry_number: int, retry_after: str | None = None) -> float:
        server_delay = parse_retry_after(retry_after)
        if server_delay is not None:
            return server_delay

        exponential = min(self.max_delay, self.base_delay * (2**retry_number))
        return exponential + random.uniform(0.0, self.jitter)
