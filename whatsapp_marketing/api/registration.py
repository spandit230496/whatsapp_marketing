# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Whitelisted endpoints for QR registration.

- `generate_qr`  — Desk button: render + attach the QR to a Business Profile.
- `submit`       — Webform submit: link a customer to a business (guest-safe).
"""

import frappe
from frappe import _

from whatsapp_marketing.services.qr_registration import (
    generate_qr as _generate_qr,
    register_customer,
)


@frappe.whitelist()
def generate_qr(business):
    """Generate + attach a QR code to a Business Profile (Desk button)."""
    from whatsapp_marketing.services.security import assert_business_access

    biz = frappe.get_doc("Business Profile", business)
    assert_business_access(biz.name)
    return _generate_qr(business)


@frappe.whitelist(allow_guest=True)
def submit(business, **data):
    """Webform submit: find-or-create the customer and link to the business.

    Guest-safe (allow_guest) because the customer may not be logged in — they
    scanned the QR. The business is passed in the QR URL; data is validated here.
    """
    if not business:
        frappe.throw(_("Business is required."), frappe.ValidationError)
    if not frappe.db.exists("Business Profile", business):
        frappe.throw(_("Business not found."), frappe.ValidationError)

    # Only accept known customer fields (no arbitrary key injection).
    allowed = {
        "customer_name", "mobile_number", "whatsapp_number", "email_address",
        "date_of_birth", "wedding_anniversary_date", "partner_name", "address",
        "whatsapp_marketing_consent", "customer_category", "customer_group",
    }
    clean = {k: v for k, v in data.items() if k in allowed}
    return register_customer(business, clean)


@frappe.whitelist(allow_guest=True)
def get_business(business):
    """Return public, safe business info for pre-filling the webform header.

    Only non-sensitive fields are exposed (no credentials, no user list).
    """
    if not frappe.db.exists("Business Profile", business):
        frappe.throw(_("Business not found."), frappe.ValidationError)
    b = frappe.get_doc("Business Profile", business)
    return {
        "name": b.name,
        "business_name": b.business_name,
        "business_category": b.business_category,
        "business_logo": b.business_logo,
        "business_address": b.business_address,
    }
