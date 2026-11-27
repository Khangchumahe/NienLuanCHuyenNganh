from services.rate_limit import RateLimiter


def test_rate_limiter_evicts_least_recently_used_entry_at_capacity():
    now = [0.0]
    limiter = RateLimiter(max_entries=2, clock=lambda: now[0])
    limiter.record('chat:a', 60)
    limiter.record('chat:b', 60)
    assert limiter.check('chat:a', 20, 60) == 0  # a is now most recently used
    limiter.record('chat:c', 60)
    assert 'chat:b' not in limiter.entries
    assert set(limiter.entries) == {'chat:a', 'chat:c'}


def test_rate_limiter_expires_entries_and_supports_clear():
    now = [0.0]
    limiter = RateLimiter(clock=lambda: now[0])
    limiter.record('login:a', 10)
    now[0] = 11
    assert limiter.check('login:a', 5, 10) == 0
    limiter.record('login:a', 10)
    limiter.clear('login:a')
    assert not limiter.entries
