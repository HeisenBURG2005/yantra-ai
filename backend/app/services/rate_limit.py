import time


class FailureLimiter:
    def __init__(self, max_failures, window_seconds, clock=time.monotonic):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.clock = clock
        self.failures = {}

    def _recent(self, key):
        now = self.clock()
        recent = [
            moment
            for moment in self.failures.get(key, [])
            if now - moment <= self.window_seconds
        ]
        if recent:
            self.failures[key] = recent
        else:
            self.failures.pop(key, None)
        return recent

    def is_blocked(self, key):
        return len(self._recent(key)) >= self.max_failures

    def record_failure(self, key):
        recent = self._recent(key)
        recent.append(self.clock())
        self.failures[key] = recent

    def reset(self, key):
        self.failures.pop(key, None)

    def clear(self):
        self.failures.clear()
