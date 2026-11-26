"""A small login rate limiter (v2).

After too many wrong passwords in a short time, further attempts are refused for a while.
This slows down someone who is guessing passwords.

It keeps its counts in memory, so:
  * counts reset when the server restarts, and
  * if you run several server processes, each has its own counts.
For a real deployment, use a shared store (Redis) or a library like Flask-Limiter.
"""
import threading
import time


class LoginLimiter:
    def __init__(self, max_failures=5, window_seconds=900, clock=time.monotonic):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.clock = clock  # replaceable, so tests can fake the passing of time
        self._failures = {}  # key -> list of times a login failed
        self._lock = threading.Lock()

    def _recent(self, key):
        """The failures that are still inside the time window."""
        cutoff = self.clock() - self.window_seconds
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def retry_after(self, key):
        """0 if this key may try now, otherwise the seconds left to wait."""
        with self._lock:
            recent = self._recent(key)
            if len(recent) < self.max_failures:
                return 0
            return max(1, int(recent[0] + self.window_seconds - self.clock()) + 1)

    def record_failure(self, key):
        with self._lock:
            self._recent(key)
            self._failures.setdefault(key, []).append(self.clock())

    def reset(self, key):
        with self._lock:
            self._failures.pop(key, None)
