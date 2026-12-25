# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Test-send endpoint for the WhatsApp Configuration Desk button.

Lets an admin/manager verify their Cloud API credentials (access token +
phone number id) by sending ONE free-form text message to a chosen recipient,
synchronously, and see the real Cloud API response in the dialog.

Security: business-scope access control (assert_business_access) + audit log.
"""

import frappe
from frappe import _

from whatsapp_marketing.services.security import assert_business_access, log_audit

_MAX_TEXT = 4096


def _normalize_recipient(phone):
    """Return digits-only international number, or raise ValueError.

    Strips spaces/dashes/plus. A bare 10-digit Indian number is prefixed with
    the +91 country code. Returns None (raises) on invalid input.
    """
    if not phone:
        raise ValueError("Recipient phone number is required.")
    p = str(phone).strip()
    p = p.replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if p.startswith("+"):
        p = p[1:]
    if not p.isdigit():
        raise ValueError("Recipient phone number contains invalid characters.")
    if len(p) == 10:
        p = "91" + p  # default to India for a bare 10-digit number
    if not (11 <= len(p) <= 15):
        raise ValueError("Recipient phone number must be 10-15 digits (international format).")
    return p


@frappe.whitelist()
def send_test_message(config, recipient, message):
    """Synchronously send one test text message and return a structured result.

    Returns: {success: bool, message: str, api_response?: dict}
    Never throws for API/validation failures — the caller renders the result.
    """
    cfg = frappe.get_doc("WhatsApp Configuration", config)
    assert_business_access(cfg.business)

    # Validate inputs (catch and return as a clean result, not a throw).
    try:
        to = _normalize_recipient(recipient)
    except ValueError as e:
        return {"success": False, "message": str(e)}

    text = (message or "").strip()
    if not text:
        return {"success": False, "message": "Test message text is required."}
    if len(text) > _MAX_TEXT:
        text = text[:_MAX_TEXT]

    if not cfg.access_token:
        return {"success": False, "message": "Access token is not set. Add the WhatsApp Cloud API token first."}
    if not cfg.phone_number_id:
        return {"success": False, "message": "Phone Number ID is not set."}

    api_url = "{0}/{1}/{2}/messages".format(
        cfg.api_base_url or "https://graph.facebook.com",
        cfg.graph_api_version or "v19.0",
        cfg.phone_number_id,
    )
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }

    import requests

    try:
        resp = requests.post(
            api_url,
            headers={
                "Authorization": "Bearer {0}".format(cfg.access_token),
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )
    except requests.exceptions.RequestException as e:
        return {"success": False, "message": "Network error contacting WhatsApp: {0}".format(e)}

    try:
        data = resp.json()
    except ValueError:
        data = {"raw": resp.text}

    if resp.status_code == 200:
        log_audit(
            frappe.session.user,
            "Message Sent",
            "WhatsApp Configuration",
            cfg.name,
            details="test message to={0}".format(to),
        )
        return {
            "success": True,
            "message": "Test message sent successfully to {0}.".format(to),
            "api_response": data,
        }

    err = data.get("error", {}) if isinstance(data, dict) else {}
    err_msg = err.get("message") if isinstance(err, dict) else None
    err_msg = err_msg or (data.get("raw") if isinstance(data, dict) else None) or resp.text or "HTTP {0}".format(resp.status_code)
    return {
        "success": False,
        "message": "WhatsApp returned HTTP {0}: {1}".format(resp.status_code, err_msg),
    }
