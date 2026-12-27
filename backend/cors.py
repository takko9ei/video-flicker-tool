"""CORS origin policy for the local-only backend.

The frontend normally reaches the API through the Vite dev proxy
(same-origin), so CORS is only needed when the frontend is served
from another local origin. Default to the Vite dev origins instead
of "*": with allow_origins=["*"] any website could call this API
from the user's browser if the backend is reachable.
Set VIDEO_FLICKER_CORS_ORIGINS to a comma-separated list to override.
"""

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")


def parse_cors_origins(raw: str | None) -> list[str]:
    if raw is None or not raw.strip():
        return list(DEFAULT_CORS_ORIGINS)
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
