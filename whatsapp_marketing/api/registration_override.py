# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Override the Web Form `accept` endpoint for the customer-registration form.

Frappe's default `web_form.accept` inserts a brand-new Customer Contact on
every submit. For QR registration we need find-or-create semantics (one person,
many businesses), so we intercept the submit and route it through
`qr_registration.register_customer`.

Only the `customer-registration` web form is intercepted; all other web forms
fall through to the default implementation.
"""

import json

import frappe
from frappe import _


@frappe.whitelist(methods=["POST", "PUT"], allow_guest=True)
def customer_registration_accept(web_form, data, web_form_request_key=None):
    """Handle customer-registration web form submit (find-or-create + link)."""
    if web_form != "customer-registration":
        # Not ours — delegate to the original implementation.
        from frappe.website.doctype.web_form.web_form import accept as _original_accept

        return _original_accept(web_form, data, web_form_request_key)

    data = frappe._dict(json.loads(data))
    from whatsapp_marketing.services.qr_registration import register_customer

    business = data.get("business")
    if not business:
        frappe.throw(_("Business is required. Please scan the QR code again."), frappe.ValidationError)

    payload = {
        "customer_name": data.get("customer_name"),
        "mobile_number": data.get("mobile_number"),
        "whatsapp_number": data.get("whatsapp_number"),
        "email_address": data.get("email_address"),
        "date_of_birth": data.get("date_of_birth"),
        "wedding_anniversary_date": data.get("wedding_anniversary_date"),
        "partner_name": data.get("partner_name"),
        "address": data.get("address"),
        "whatsapp_marketing_consent": data.get("whatsapp_marketing_consent"),
        "customer_category": data.get("customer_category"),
        "customer_group": data.get("customer_group"),
    }
    result = register_customer(business, payload)
    return {"name": result["customer"], "doctype": "Customer Contact", "created": result["created"]}
