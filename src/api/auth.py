"""API authentication — simple API-key check."""

from __future__ import annotations

import hmac

from fastapi import Header, HTTPException

from config.settings import get_settings


async def require_api_key(
    x_api_key: str = Header(..., alias="X-API-Key"),
) -> str:
    """Validate the API key from the X-API-Key header.

    Uses constant-time comparison to avoid timing attacks.
    """
    settings = get_settings()
    if not hmac.compare_digest(x_api_key, settings.housinglens_api_key):
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key
