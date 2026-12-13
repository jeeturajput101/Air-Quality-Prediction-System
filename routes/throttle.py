"""Simple in-memory per-IP rate limiting for API/expensive endpoints.

Same trade-off as the login throttle in routes/auth.py: counters live in
process memory, so they reset on restart and are per-worker. Fine for
small deployments; use a shared store (e.g. Redis) at scale.
"""

import time
from functools import wraps

from flask import jsonify, request

_hits = {}  # bucket_key -> list of epoch timestamps
_MAX_BUCKETS = 5000


def _purge_expired(now, window):
    for key in [k for k, v in _hits.items()
                if not v or now - v[-1] >= window]:
        _hits.pop(key, None)


def rate_limit(max_calls, window_seconds):
    """Allow at most `max_calls` requests per client IP per window."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            ip = request.remote_addr or "unknown"
            key = f"{view.__name__}:{ip}"
            now = time.time()
            hits = [t for t in _hits.get(key, [])
                    if now - t < window_seconds]
            if len(hits) >= max_calls:
                _hits[key] = hits
                return jsonify(
                    {"error": "Rate limit exceeded. Try again later."}), 429
            hits.append(now)
            _hits[key] = hits
            if len(_hits) > _MAX_BUCKETS:
                _purge_expired(now, window_seconds)
            return view(*args, **kwargs)
        return wrapped
    return decorator
