import time
from collections import deque
from typing import Deque, Dict


class RateLimiter:
    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._events: Dict[int, Deque[float]] = {}

    def allow(self, user_id: int) -> bool:
        now = time.time()
        queue = self._events.setdefault(user_id, deque())

        while queue and now - queue[0] > self.window_seconds:
            queue.popleft()

        if len(queue) >= self.max_requests:
            return False

        queue.append(now)
        return True
