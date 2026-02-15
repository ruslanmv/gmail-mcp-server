"""MCP tools for Gmail message operations (list, search, get, send)."""

from __future__ import annotations

import logging
from typing import Any, Dict, List

from ..gmail.client import get_service
from ..gmail.mime import build_message
from ..rpc.types import Json, ToolDef, error_content, json_content, text_content

log = logging.getLogger("gmail_mcp.tools.gmail")


def _format_headers(headers: List[Dict[str, str]]) -> Dict[str, str]:
    """Extract headers into a clean dict."""
    return {h["name"]: h["value"] for h in headers}


async def tool_list_inbox(args: Json) -> Json:
    """List message IDs from the INBOX."""
    try:
        max_results = max(1, min(int(args.get("max_results", 10) or 10), 50))
        svc = get_service()
        res = svc.users().messages().list(
            userId="me",
            labelIds=["INBOX"],
            maxResults=max_results,
        ).execute()

        msgs = res.get("messages", [])
        if not msgs:
            return text_content("Inbox is empty.")

        # Fetch basic headers for each message
        summaries = []
        for m in msgs:
            detail = svc.users().messages().get(
                userId="me",
                id=m["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            hdrs = _format_headers(detail.get("payload", {}).get("headers", []))
            summaries.append({
                "id": m["id"],
                "from": hdrs.get("From", ""),
                "subject": hdrs.get("Subject", ""),
                "date": hdrs.get("Date", ""),
                "snippet": detail.get("snippet", ""),
            })

        return json_content({"count": len(summaries), "messages": summaries})

    except Exception as e:
        log.exception("Failed to list inbox")
        return error_content(str(e))


async def tool_search(args: Json) -> Json:
    """Search Gmail using Gmail query syntax."""
    try:
        query = str(args.get("query", "")).strip()
        if not query:
            return error_content("Search query is required.")

        max_results = max(1, min(int(args.get("max_results", 10) or 10), 50))
        svc = get_service()
        res = svc.users().messages().list(
            userId="me",
            q=query,
            maxResults=max_results,
        ).execute()

        msgs = res.get("messages", [])
        if not msgs:
            return text_content(f"No messages found for query: {query}")

        summaries = []
        for m in msgs:
            detail = svc.users().messages().get(
                userId="me",
                id=m["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            hdrs = _format_headers(detail.get("payload", {}).get("headers", []))
            summaries.append({
                "id": m["id"],
                "from": hdrs.get("From", ""),
                "subject": hdrs.get("Subject", ""),
                "date": hdrs.get("Date", ""),
                "snippet": detail.get("snippet", ""),
            })

        return json_content({"query": query, "count": len(summaries), "messages": summaries})

    except Exception as e:
        log.exception("Failed to search Gmail")
        return error_content(str(e))


async def tool_get(args: Json) -> Json:
    """Get full details for a specific message."""
    try:
        mid = str(args.get("message_id", "")).strip()
        if not mid:
            return error_content("message_id is required.")

        svc = get_service()
        msg = svc.users().messages().get(
            userId="me",
            id=mid,
            format="full",
        ).execute()

        headers = _format_headers(msg.get("payload", {}).get("headers", []))
        snippet = msg.get("snippet", "")

        # Extract plain-text body
        body = ""
        payload = msg.get("payload", {})
        if payload.get("mimeType") == "text/plain":
            import base64
            data = payload.get("body", {}).get("data", "")
            if data:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
        else:
            # Walk parts for text/plain
            for part in payload.get("parts", []):
                if part.get("mimeType") == "text/plain":
                    import base64
                    data = part.get("body", {}).get("data", "")
                    if data:
                        body = base64.urlsafe_b64decode(data).decode("utf-8", errors="replace")
                    break

        result: Dict[str, Any] = {
            "id": mid,
            "threadId": msg.get("threadId", ""),
            "from": headers.get("From", ""),
            "to": headers.get("To", ""),
            "cc": headers.get("Cc", ""),
            "subject": headers.get("Subject", ""),
            "date": headers.get("Date", ""),
            "snippet": snippet,
            "labels": msg.get("labelIds", []),
        }
        if body:
            result["body"] = body

        return json_content(result)

    except Exception as e:
        log.exception("Failed to get message %s", args.get("message_id"))
        return error_content(str(e))


async def tool_send(args: Json) -> Json:
    """Send an email via Gmail."""
    try:
        to = str(args.get("to", "")).strip()
        subject = str(args.get("subject", "")).strip()
        body_text = str(args.get("body_text", "")).strip()
        cc = args.get("cc")
        bcc = args.get("bcc")
        reply_to = args.get("reply_to_message_id")

        if not to or not subject or not body_text:
            return error_content("Required fields: to, subject, body_text")

        svc = get_service()
        mime_msg = build_message(
            to=to,
            subject=subject,
            body_text=body_text,
            cc=cc,
            bcc=bcc,
            reply_to_message_id=reply_to,
        )
        sent = svc.users().messages().send(userId="me", body=mime_msg).execute()
        return text_content(f"Email sent successfully. Message ID: {sent.get('id')}")

    except Exception as e:
        log.exception("Failed to send email")
        return error_content(str(e))


TOOLS = [
    ToolDef(
        name="gmail.messages.list_inbox",
        description="List recent messages from the Gmail inbox with headers and snippets.",
        input_schema={
            "type": "object",
            "properties": {
                "max_results": {
                    "type": "integer",
                    "default": 10,
                    "description": "Maximum messages to return (1-50).",
                }
            },
        },
        handler=tool_list_inbox,
    ),
    ToolDef(
        name="gmail.messages.search",
        description="Search Gmail using Gmail query syntax (e.g., 'from:user@example.com subject:invoice').",
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Gmail search query string."},
                "max_results": {"type": "integer", "default": 10, "description": "Maximum results (1-50)."},
            },
            "required": ["query"],
        },
        handler=tool_search,
    ),
    ToolDef(
        name="gmail.messages.get",
        description="Get full details (headers, body, labels) for a specific message ID.",
        input_schema={
            "type": "object",
            "properties": {
                "message_id": {"type": "string", "description": "Gmail message ID."}
            },
            "required": ["message_id"],
        },
        handler=tool_get,
    ),
    ToolDef(
        name="gmail.messages.send",
        description="Send an email via Gmail. Supports CC, BCC, and reply threading.",
        input_schema={
            "type": "object",
            "properties": {
                "to": {"type": "string", "description": "Recipient email address."},
                "subject": {"type": "string", "description": "Email subject."},
                "body_text": {"type": "string", "description": "Plain-text email body."},
                "cc": {"type": "string", "description": "CC recipients (comma-separated)."},
                "bcc": {"type": "string", "description": "BCC recipients (comma-separated)."},
                "reply_to_message_id": {"type": "string", "description": "Message ID to reply to."},
            },
            "required": ["to", "subject", "body_text"],
        },
        handler=tool_send,
    ),
]
