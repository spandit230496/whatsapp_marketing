# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""WhatsApp Cloud API client (Meta Graph API).

Sends messages through the official WhatsApp Business Platform Cloud API.
Supports:
  - Approved message templates (template messages) with dynamic placeholders
  - Free-form text messages (text)
  - Media messages (image / video via media id or URL)
  - Safe retries with exponential backoff (max 3 attempts)
  - Delivery status handled by the webhook (api/webhook.py)

Requires a per-business `WhatsApp Configuration` (access token + phone_number_id).
"""

import json
import re
import time

import frappe
from frappe import _
from frappe.utils import cint, getdate, nowdate, add_days

import requests

MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds base


class WhatsAppAPIError(Exception):
    """Raised when the Cloud API returns a non-2xx response or a message error."""


def get_configuration(business):
    """Return the active WhatsApp Configuration for a business, or None."""
    return frappe.get_value(
        "WhatsApp Configuration",
        {"business": business, "active": 1},
        ["name", "access_token", "phone_number_id", "graph_api_version", "api_base_url"],
        as_dict=True,
    )


def send_message(mq):
    """Send one Message Queue doc via the Cloud API.

    mq: Message Queue document. Reads the customer's WhatsApp number, the
    template / free text, and dispatches. Returns dict with api_response.
    """
    config = get_configuration(mq.business)
    if not config:
        raise WhatsAppAPIError("No active WhatsApp Configuration for business {0}".format(mq.business))

    recipient = _resolve_recipient(mq)
    payload = _build_payload(mq, config)

    api_url = "{0}/{1}/{2}/messages".format(
        config.api_base_url or "https://graph.facebook.com",
        config.graph_api_version or "v19.0",
        config.phone_number_id,
    )

    last_err = None
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.post(
                api_url,
                headers={
                    "Authorization": "Bearer {0}".format(config.access_token),
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=30,
            )
            if resp.status_code == 200:
                data = resp.json()
                return {"api_response": json.dumps(data)}
            body = resp.text
            # Retry only on transient (5xx / 429); 4xx are permanent.
            if resp.status_code >= 500 or resp.status_code == 429:
                last_err = WhatsAppAPIError("HTTP {0}: {1}".format(resp.status_code, body))
                time.sleep(RETRY_BACKOFF * (attempt + 1))
                continue
            raise WhatsAppAPIError("HTTP {0}: {1}".format(resp.status_code, body))
        except requests.exceptions.RequestException as e:
            last_err = WhatsAppAPIError(str(e))
            time.sleep(RETRY_BACKOFF * (attempt + 1))
            continue
    raise last_err or WhatsAppAPIError("Unknown send failure")


def _resolve_recipient(mq):
    """WhatsApp number in international format without '+', digits only.

    A bare 10-digit number is treated as an Indian mobile and prefixed with the
    +91 country code (the Cloud API rejects numbers without a country code).
    """
    customer = frappe.get_doc("Customer Contact", mq.customer)
    number = customer.whatsapp_number or customer.mobile_number
    number = number.replace("+", "").replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if len(number) == 10:
        number = "91" + number
    return number


def _build_payload(mq, config):
    """Build the Cloud API request payload for a Message Queue doc."""
    to = _resolve_recipient(mq)

    # Template message path
    if mq.whatsapp_template:
        template = frappe.get_doc("WhatsApp Template", mq.whatsapp_template)
        return _template_payload(to, template, mq)

    # Free-form text path (fallback / marketing without template)
    return _text_payload(to, mq.message_content or "")


def _template_payload(to, template, mq):
    components = []
    if template.header_type and template.header_type not in ("None", "Text"):
        if template.header_type == "Image":
            components.append({"type": "header", "parameters": [{"type": "image", "image": {"link": mq.media_url or mq.message_content or ""}}]})
        elif template.header_type == "Video":
            components.append({"type": "header", "parameters": [{"type": "video", "video": {"link": mq.media_url or mq.message_content or ""}}]})

    if template.message_body:
        params = _extract_placeholder_values(template.message_body, mq)
        if params:
            components.append({"type": "body", "parameters": [{"type": "text", "text": p} for p in params]})

    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "template",
        "template": {
            "name": template.template_name,
            "language": {"code": template.template_language or "en"},
        },
    }
    if components:
        payload["template"]["components"] = components
    return payload


def _text_payload(to, text):
    return {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text[:4096]},
    }


def _extract_placeholder_values(body, mq):
    """Resolve {{placeholders}} in template body from the message/customer context."""
    customer = frappe.get_doc("Customer Contact", mq.customer)
    values = []
    for m in re.finditer(r"\{\{\s*(\w+)\s*\}\}", body):
        key = m.group(1)
        values.append(_resolve_placeholder(key, customer, mq))
    return values


def _resolve_placeholder(key, customer, mq):
    mapping = {
        "customer_name": customer.customer_name,
        "partner_name": customer.partner_name or "",
        "mobile_number": customer.mobile_number,
        "email_address": customer.email_address or "",
        "business": mq.business,
        "message_type": mq.message_type,
        "coupon_code": mq.coupon_code or "",
    }
    val = mapping.get(key, "")
    # Offer-derived values (discount, expiry) resolved from the offer context.
    if key in ("discount_percentage", "discount_value"):
        val = _offer_value(mq, "discount_value", key)
    elif key == "expiry_date":
        val = mq.expiry_date or _offer_value(mq, "validity_days", key)
    return str(val or "")


def _offer_value(mq, field, key):
    """Resolve a value from the linked Occasion Offer (or the mq literal)."""
    if mq.offer:
        offer = frappe.get_doc("Occasion Offer", mq.offer)
        if key == "expiry_date":
            days = cint(offer.validity_days or 7)
            return add_days(getdate(nowdate()), days)
        return offer.get(field)
    return mq.get(field) or ""
