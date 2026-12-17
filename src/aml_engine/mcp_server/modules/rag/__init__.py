from __future__ import annotations

try:
    from .server import *  # noqa: F401,F403
except Exception:  # optional standalone module deps may be unavailable
    pass
