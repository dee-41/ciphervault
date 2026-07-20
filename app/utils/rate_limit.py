"""
rate_limit.py

Lightweight, dependency-free rate limiting for CipherVault.

This module implements a simple in-memory, sliding-window rate limiter
intended for a single-process, single-instance deployment (which matches
CipherVault's Docker Compose setup). It intentionally avoids Redis or any
external service to keep the challenge easy to deploy.

Usage:
    from app.utils.rate_limit import rate_limit

    @app.route("/audit/compare", methods=["POST"])
    @rate_limit(max_requests=20, window_seconds=60)
    def audit_compare():
        ...

Design notes:
- Rate limiting is keyed by client IP address (request.remote_addr).
- A sliding window (not a fixed bucket) is used so that legitimate solver
  scripts, which send a modest, steady stream of requests, are not
  penalized by hitting a hard reset boundary.
- State is stored in a plain Python dict in memory. This is intentionally
  simple: it resets when the app restarts, and is sufficient for a
  single-container event deployment. It is NOT intended for multi-worker
  or multi-instance production use.
- Thresholds are tuned generously so the official solver
  (solver/solve.py) always completes well within the limit during normal
  operation. See deploy/monitor_abuse.md for expected request volumes.
"""

import time
from collections import defaultdict, deque
from functools import wraps
from threading import Lock

from flask import request, jsonify

# ---------------------------------------------------------------------------
# In-memory storage of request timestamps, keyed by client IP.
#
# Structure: { "1.2.3.4": deque([timestamp1, timestamp2, ...]), ... }
#
# A deque is used so we can efficiently drop old timestamps from the left
# as they fall outside the sliding window.
# ---------------------------------------------------------------------------
_request_log = defaultdict(deque)

# A lock to keep this thread-safe if the Flask dev/prod server uses
# multiple threads within the same process.
_lock = Lock()


def _get_client_key():
    """
    Determine the key used to track a client's request history.

    Uses the client's remote address. If the app is deployed behind a
    reverse proxy, ensure X-Forwarded-For is trusted/handled appropriately
    upstream (e.g., via werkzeug's ProxyFix) so this reflects the real
    client IP rather than the proxy's IP.
    """
    return request.remote_addr or "unknown"


def is_rate_limited(max_requests: int, window_seconds: int) -> bool:
    """
    Check whether the current client has exceeded the allowed number of
    requests within the given sliding time window.

    Args:
        max_requests: Maximum number of requests allowed within the window.
        window_seconds: Length of the sliding window, in seconds.

    Returns:
        True if the client should be blocked (rate limited), False if the
        request is allowed to proceed.
    """
    key = _get_client_key()
    now = time.time()
    window_start = now - window_seconds

    with _lock:
        timestamps = _request_log[key]

        # Drop timestamps that have fallen outside the current window.
        while timestamps and timestamps[0] < window_start:
            timestamps.popleft()

        if len(timestamps) >= max_requests:
            # Client has hit the limit; do not record this attempt again,
            # it's already blocked.
            return True

        # Record this request and allow it through.
        timestamps.append(now)
        return False


def rate_limit(max_requests: int = 20, window_seconds: int = 60):
    """
    Flask route decorator that applies simple sliding-window rate limiting.

    Example:
        @app.route("/audit/compare", methods=["POST"])
        @rate_limit(max_requests=20, window_seconds=60)
        def audit_compare():
            ...

    On exceeding the limit, responds with HTTP 429 and a friendly JSON
    error message rather than a generic server error.

    Args:
        max_requests: Maximum requests allowed per window (default: 20).
        window_seconds: Sliding window length in seconds (default: 60).
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if is_rate_limited(max_requests, window_seconds):
                response = jsonify({
                    "error": "rate_limited",
                    "message": (
                        "You're sending requests a bit too quickly. "
                        "Please slow down and try again in a moment."
                    )
                })
                response.status_code = 429
                # Helpful for well-behaved clients/scripts to back off.
                response.headers["Retry-After"] = str(window_seconds)
                return response

            return view_func(*args, **kwargs)
        return wrapped
    return decorator