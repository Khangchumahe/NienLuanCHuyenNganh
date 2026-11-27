"""Small in-process rate limiter; replaceable by a shared Redis adapter."""
from collections import OrderedDict
from threading import RLock
import math
import time


class RateLimiter:
    def __init__(self, max_entries=8192, clock=None):
        self.max_entries = max_entries
        self.clock = clock or time.monotonic
        self.entries = OrderedDict()
        self.lock = RLock()

    def check(self, key, limit, window_seconds):
        now = self.clock()
        with self.lock:
            self._prune(now)
            entry = self.entries.get(key)
            if entry and entry[1] >= limit:
                self.entries.move_to_end(key)
                return max(1, math.ceil(entry[0] - now))
            if entry:
                self.entries.move_to_end(key)
            return 0

    def record(self, key, window_seconds):
        now = self.clock()
        with self.lock:
            self._prune(now)
            expires, count = self.entries.get(key, (now + window_seconds, 0))
            if key not in self.entries:
                while len(self.entries) >= self.max_entries:
                    self.entries.popitem(last=False)
            self.entries[key] = (expires, count + 1)
            self.entries.move_to_end(key)

    def clear(self, key):
        with self.lock:
            self.entries.pop(key, None)

    def _prune(self, now):
        for key in [key for key, (expires, _) in self.entries.items() if expires <= now]:
            self.entries.pop(key, None)


rate_limiter = RateLimiter()
