"""Gmail API service builder with automatic token refresh."""

from __future__ import annotations

import logging
from typing import Any

from googleapiclient.discovery import build

from ..auth.oauth import get_credentials

log = logging.getLogger("gmail_mcp.gmail.client")

# Module-level cache for the service (invalidated on re-auth)
_service_cache: Any = None


def get_service(force_new: bool = False) -> Any:
    """Build or return a cached Gmail API service instance.

    Args:
        force_new: Force creation of a new service instance.

    Returns:
        Gmail API service resource.

    Raises:
        RuntimeError: If not authenticated.
    """
    global _service_cache

    if _service_cache is not None and not force_new:
        return _service_cache

    creds = get_credentials()
    svc = build("gmail", "v1", credentials=creds, cache_discovery=False)
    _service_cache = svc
    log.debug("Gmail API service built")
    return svc


def invalidate_cache() -> None:
    """Clear the cached service (call after logout/re-auth)."""
    global _service_cache
    _service_cache = None
