"""Poll expected visual predicates, not a fixed delay or a single sample."""
import time
from functools import wraps


def visual_check(page, check, timeout=5000):
    """Retry only assertion failures; retain the final diagnostic and return value.

    The check must be read-only. Two successful samples avoid accepting a
    transient state; failed expectations reset the streak.
    """
    until = time.monotonic() + timeout / 1000
    passed = False
    while True:
        try:
            result = check()
            if passed:
                return result
            passed = True
        except AssertionError:
            passed = False
            if time.monotonic() >= until:
                raise
        page.wait_for_timeout(50)


def eventually_visual(fn):
    """Decorator for read-only assertion helpers whose first argument is page."""
    @wraps(fn)
    def wrapped(page, *args, **kwargs):
        return visual_check(page if hasattr(page, "wait_for_timeout") else page.page,
                            lambda: fn(page, *args, **kwargs))
    return wrapped


def visual_expect(page, predicate, diagnostic=None):
    """Wait for a boolean visual expectation without repeating the UI action."""
    def check():
        assert predicate(), diagnostic() if diagnostic else 'visual expectation did not settle'
    return visual_check(page, check)
