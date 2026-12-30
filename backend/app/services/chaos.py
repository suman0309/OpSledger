
from threading import Lock

_lock = Lock()
_chaos_enabled = False

# Tracks one-time simulated failures during the current process.
_failure_counts = {}


def set_chaos_mode(enabled: bool):
    global _chaos_enabled

    with _lock:
        _chaos_enabled = enabled

        if not enabled:
            _failure_counts.clear()

        return {"chaos_mode": _chaos_enabled}


def is_chaos_enabled() -> bool:
    with _lock:
        return _chaos_enabled


def should_fail_once(scenario: str) -> bool:
    with _lock:
        if not _chaos_enabled:
            return False

        count = _failure_counts.get(scenario, 0)

        if count == 0:
            _failure_counts[scenario] = 1
            return True

        return False
