"""Encrypted token storage for Gmail OAuth credentials."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from ..config import settings

log = logging.getLogger("gmail_mcp.auth.token_store")


@dataclass
class TokenBundle:
    """Container for serialized OAuth token data."""

    token_json: dict


class TokenStore:
    """Fernet-encrypted file-based token storage.

    Tokens are encrypted at rest using the key from GMAIL_MCP_TOKEN_KEY.
    The encrypted file is stored at GMAIL_MCP_TOKEN_PATH.
    """

    def __init__(self, path: Optional[str] = None) -> None:
        if not settings.token_key:
            raise RuntimeError(
                "GMAIL_MCP_TOKEN_KEY is required. Generate one with: "
                'python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"'
            )
        self._fernet = Fernet(settings.token_key.encode("utf-8"))
        self._path = path or settings.token_path
        os.makedirs(os.path.dirname(self._path) or ".", exist_ok=True)

    def load(self) -> Optional[TokenBundle]:
        """Load and decrypt stored token, or return None if absent/corrupted."""
        if not os.path.exists(self._path):
            log.debug("No token file at %s", self._path)
            return None
        try:
            raw = open(self._path, "rb").read()
            dec = self._fernet.decrypt(raw)
            data = json.loads(dec.decode("utf-8"))
            log.debug("Token loaded successfully from %s", self._path)
            return TokenBundle(token_json=data)
        except InvalidToken:
            log.warning("Token decryption failed (wrong key?) — file: %s", self._path)
            return None
        except (json.JSONDecodeError, OSError) as exc:
            log.warning("Token load failed: %s", exc)
            return None

    def save(self, bundle: TokenBundle) -> None:
        """Encrypt and persist token data."""
        enc = self._fernet.encrypt(json.dumps(bundle.token_json).encode("utf-8"))
        with open(self._path, "wb") as f:
            f.write(enc)
        log.info("Token saved to %s", self._path)

    def clear(self) -> None:
        """Remove stored token file."""
        if os.path.exists(self._path):
            os.remove(self._path)
            log.info("Token cleared from %s", self._path)

    @property
    def is_authenticated(self) -> bool:
        """Check if a valid token exists."""
        return self.load() is not None
