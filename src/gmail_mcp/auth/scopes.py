"""Gmail API OAuth 2.0 scope definitions."""

from __future__ import annotations

# Read-only access + send capability
DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

# Extended scopes (for future features like label management)
EXTENDED_SCOPES = [
    *DEFAULT_SCOPES,
    "https://www.googleapis.com/auth/gmail.labels",
    "https://www.googleapis.com/auth/gmail.modify",
]
