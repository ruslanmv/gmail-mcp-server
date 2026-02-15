"""Email MIME message construction utilities."""

from __future__ import annotations

import base64
from email.message import EmailMessage
from typing import Any, Dict, Optional


def build_message(
    to: str,
    subject: str,
    body_text: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None,
    reply_to_message_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a base64url-encoded MIME message for the Gmail API.

    Args:
        to: Recipient email address (comma-separated for multiple).
        subject: Email subject line.
        body_text: Plain-text body.
        cc: CC recipients (comma-separated).
        bcc: BCC recipients (comma-separated).
        reply_to_message_id: Gmail message ID to reply to (sets In-Reply-To header).

    Returns:
        Dict with 'raw' key containing base64url-encoded message,
        and optionally 'threadId' for replies.
    """
    msg = EmailMessage()
    msg["To"] = to
    msg["Subject"] = subject
    if cc:
        msg["Cc"] = cc
    if bcc:
        msg["Bcc"] = bcc
    if reply_to_message_id:
        msg["In-Reply-To"] = reply_to_message_id
        msg["References"] = reply_to_message_id

    msg.set_content(body_text)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    result: Dict[str, Any] = {"raw": raw}

    return result
