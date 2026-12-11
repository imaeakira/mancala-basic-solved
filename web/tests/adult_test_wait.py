"""Wait for expected DOM geometry, not a fixed delay or one early snapshot.

Only use with read-only assertions. Actions and animation-clock advances are
never retried by this helper. The last assertion is preserved on timeout.
"""
from functools import wraps
from time import monotonic, sleep


def retry_geometry(fn):
    @wraps(fn)
    def read(*args, **kwargs):
        deadline = monotonic() + 5
        while True:
            try:
                return fn(*args, **kwargs)
            except AssertionError:
                if monotonic() >= deadline:
                    raise
                sleep(0.05)
    return read


def wait_predicate(probe):
    @retry_geometry
    def check():
        assert probe(), 'Expected geometry did not settle'
        return True
    return check()
