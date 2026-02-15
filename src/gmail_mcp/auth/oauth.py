"""Google OAuth 2.0 installed-app flow for Gmail API."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from ..config import settings
from .scopes import DEFAULT_SCOPES
from .token_store import TokenBundle, TokenStore

log = logging.getLogger("gmail_mcp.auth.oauth")

_store = TokenStore()


def _client_secrets_path() -> str:
    """Resolve and validate the Google client secrets file path."""
    path = settings.google_client_json
    if not path or not os.path.exists(path):
        raise RuntimeError(
            f"GMAIL_MCP_GOOGLE_CLIENT_JSON must point to a valid client_secret.json "
            f"(current value: {path!r}). Download from Google Cloud Console."
        )
    return path


def begin_auth(scopes: Optional[list[str]] = None) -> Dict[str, Any]:
    """Start the OAuth authorization flow.

    Returns a dict with the authorization URL and user instructions.
    """
    scopes = scopes or DEFAULT_SCOPES
    flow = InstalledAppFlow.from_client_secrets_file(_client_secrets_path(), scopes=scopes)
    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"

    auth_url, _state = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        include_granted_scopes="true",
    )

    log.info("OAuth flow started — auth URL generated")
    return {
        "auth_url": auth_url,
        "note": "Open the URL in a browser, approve access, then call gmail.auth.finish_oauth with the returned code.",
    }


def finish_auth(code: str, scopes: Optional[list[str]] = None) -> None:
    """Complete the OAuth flow by exchanging the authorization code for tokens.

    The resulting credentials are encrypted and stored.
    """
    scopes = scopes or DEFAULT_SCOPES
    flow = InstalledAppFlow.from_client_secrets_file(_client_secrets_path(), scopes=scopes)
    flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
    flow.fetch_token(code=code)

    creds: Credentials = flow.credentials
    token_data = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes) if creds.scopes else scopes,
    }
    _store.save(TokenBundle(token_json=token_data))
    log.info("OAuth flow completed — tokens saved")


def get_credentials() -> Credentials:
    """Load stored credentials, refreshing if needed.

    Raises RuntimeError if not authenticated.
    """
    bundle = _store.load()
    if not bundle:
        raise RuntimeError("Not authenticated. Run gmail.auth.begin_oauth first.")

    creds = Credentials(**bundle.token_json)

    # Refresh if expired
    if creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request

        log.info("Refreshing expired token")
        creds.refresh(Request())
        _store.save(
            TokenBundle(
                token_json={
                    "token": creds.token,
                    "refresh_token": creds.refresh_token,
                    "token_uri": creds.token_uri,
                    "client_id": creds.client_id,
                    "client_secret": creds.client_secret,
                    "scopes": list(creds.scopes) if creds.scopes else [],
                }
            )
        )

    return creds
