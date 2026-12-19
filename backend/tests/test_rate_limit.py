from app.services.rate_limit import FailureLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_blocks_after_max_failures():
    limiter = FailureLimiter(3, 60, clock=FakeClock())
    limiter.record_failure("a")
    limiter.record_failure("a")
    assert not limiter.is_blocked("a")
    limiter.record_failure("a")
    assert limiter.is_blocked("a")


def test_failures_expire_after_the_window():
    clock = FakeClock()
    limiter = FailureLimiter(3, 60, clock=clock)
    for _ in range(3):
        limiter.record_failure("a")
    assert limiter.is_blocked("a")
    clock.now += 61
    assert not limiter.is_blocked("a")


def test_reset_clears_failures():
    limiter = FailureLimiter(2, 60, clock=FakeClock())
    limiter.record_failure("a")
    limiter.record_failure("a")
    limiter.reset("a")
    assert not limiter.is_blocked("a")


def test_keys_are_independent():
    limiter = FailureLimiter(1, 60, clock=FakeClock())
    limiter.record_failure("a")
    assert limiter.is_blocked("a")
    assert not limiter.is_blocked("b")
