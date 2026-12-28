"""Gunicorn settings — read automatically when gunicorn starts in this folder
(Render's start command), so no flags are needed. Flags in the start command
still win over these.
"""

# Requests may take up to 2 minutes before gunicorn gives up (it was 30 s, which
# turned slow uploads — e.g. creating a story with a cover on a busy server —
# into "502 Bad Gateway").
timeout = 120
graceful_timeout = 30
keepalive = 5

# Restart each worker after ~1,000 requests so memory can't creep up over time
# (the free plan only has 512 MB).
max_requests = 1000
max_requests_jitter = 100
