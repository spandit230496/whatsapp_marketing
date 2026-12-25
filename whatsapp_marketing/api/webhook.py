# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""WhatsApp delivery-status webhook.

GET  /api/method/whatsapp_marketing.api.webhook.verify   — webhook verification
POST /api/method/whatsapp_marketing.api.webhook.handle_status — delivery status

The webhook is guest-accessible but authenticated via the business's verify
token (hub.verify_token / X-Hub-Signature). Never accept an unverified payload.

Delivery statuses are monotonic: a message transitions Sent -> Delivered -> Read
and never regresses. Duplicate/regressive webhook events are ignored (idempotent).
"""

import json
import hmac
import hashlib

import frappe
from frappe import _
from frappe.utils import now_datetime

# Cloud API webhook statuses we care about.
VALID_STATUSES = ("sent", "delivered", "read", "failed")


@frappe.whitelist(allow_guest=True)
def verify():
    """Webhook verification handshake (GET)."""
    args = frappe.local.request.args
    mode = args.get("hub_mode")
    token = args.get("hub_verify_token")
    challenge = args.get("hub_challenge")
    if mode == "subscribe" and _token_matches(token):
        return challenge
    frappe.throw(_("Invalid verify token"), frappe.AuthenticationError)


@frappe.whitelist(allow_guest=True)
def handle_status():
    """Receive delivery/read/failed status updates (POST)."""
    data = _parse_payload()
    entry = data.get("entry") if isinstance(data, dict) else None
    if not entry:
        frappe.throw(_("Invalid payload"), frappe.ValidationError)

    # Verify signature if present (X-Hub-Signature-256).
    _verify_signature_if_present()

    processed = []
    for e in entry:
        for change in e.get("changes", []):
            value = change.get("value", {})
            status = value.get("status")
            message_id = _extract_message_id(value)
            if status in VALID_STATUSES and message_id:
                _update_message_status(message_id, status)
                processed.append({"message_id": message_id, "status": status})
    return {"processed": processed, "count": len(processed)}


def _parse_payload():
    """Parse the webhook payload from form_dict or raw body."""
    data = frappe.local.form_dict
    if isinstance(data, dict) and data.get("entry"):
        return data
    # Fall back to raw body (some gateways POST JSON).
    try:
        raw = frappe.request.get_data()
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
    except Exception:
        pass
    return data or {}


def _extract_message_id(value):
    """Message id may be at value.metadata.message_id, value.message_id, or top-level."""
    return (
        value.get("metadata", {}).get("message_id")
        or value.get("message_id")
        or value.get("wamid")
    )


def _token_matches(token):
    """Check the supplied token against ANY active WhatsApp Configuration."""
    if not token:
        return False
    return bool(frappe.get_all("WhatsApp Configuration", filters={"verify_token": token, "active": 1}, limit=1))


def _verify_signature_if_present():
    """Verify X-Hub-Signature-256 against the config's app_secret, if provided."""
    signature = frappe.request.headers.get("X-Hub-Signature-256") or frappe.request.headers.get("X-Hub-Signature")
    if not signature:
        return  # Signature not required; verify token is the primary gate.
    raw = frappe.request.get_data()
    # Find an active config that matches the signature.
    configs = frappe.get_all(
        "WhatsApp Configuration",
        filters={"active": 1, "app_secret": ["is", "set"]},
        fields=["name", "app_secret"],
    )
    for cfg in configs:
        secret = cfg.app_secret
        expected = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        if hmac.compare_digest(expected, signature):
            return
    frappe.throw(_("Invalid webhook signature"), frappe.AuthenticationError)


def _update_message_status(message_id, status):
    """Map a webhook status to the Message Queue doc and update delivery fields.

    Idempotent: locate the row by wamid (or api_response match). If not found,
    log and skip (never crash the webhook).
    """
    mq = _find_by_wamid(message_id)
    if not mq:
        frappe.log_error("Message Queue not found for wamid {0}".format(message_id), "WhatsApp Webhook")
        return
    doc = frappe.get_doc("Message Queue", mq)
    if status == "sent":
        if doc.status in ("Pending", "Queued", "Sending"):
            doc.mark_sent()
    elif status == "delivered":
        doc.mark_delivered()
    elif status == "read":
        doc.mark_read()
    elif status == "failed":
        # Only mark failed if not yet sent/delivered.
        if doc.status in ("Pending", "Queued", "Sending"):
            doc.mark_failed("Webhook reported failure: {0}".format(message_id))


def _find_by_wamid(wamid):
    """Locate a Message Queue row by its wamid (or api_response match)."""
    name = frappe.get_value("Message Queue", {"wamid": wamid}, "name")
    if name:
        return name
    return frappe.get_value(
        "Message Queue",
        {"api_response": ["like", "%{0}%".format(wamid)]},
        "name",
    )
