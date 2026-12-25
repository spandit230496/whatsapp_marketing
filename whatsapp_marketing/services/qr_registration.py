# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""QR-code registration flow — customer self-service onboarding per business.

Business Profile owns a QR code that encodes its registration Web Form URL
(with `?business=<name>`). A customer scans the QR, opens the webform (business
pre-filled & read-only), fills their data, and is linked to that business.

The same customer (same mobile) can be connected to MULTIPLE businesses via the
`Customer Contact.customer_businesses` child table.

Key service functions:
  - `get_registration_url(business)`      — the webform URL for a business.
  - `generate_qr(business)`               — render the QR PNG and attach it.
  - `register_customer(business, data)`   — find-or-create + link (webform submit).
"""

import base64
import json

import frappe
from frappe import _


def get_registration_url(business_name, webform_name=None):
    """Return the public registration URL for a business.

    Uses the business's linked Web Form route, or the app's default
    `customer-registration` webform. Falls back to a friendly message if neither.

    NOTE: the URL points to `/<route>/new?business=<name>` (NOT `/<route>?business=`)
    because Frappe 301-redirects `/<route>` to `/<route>/new` and the redirect
    DROPS arbitrary query params (only `web_form_request_key` survives via
    `get_web_form_request_query()`). Hitting `/new` directly avoids the redirect
    so the `business` param reaches the webform JS which prefills the field.
    """
    biz = frappe.get_doc("Business Profile", business_name)
    webform = webform_name or biz.registration_webform
    if webform:
        route = frappe.db.get_value("Web Form", webform, "route") or webform
        return f"/{route}/new?business={biz.name}"
    return None


def generate_qr(business_name):
    """Generate a QR code PNG encoding the business's registration URL.

    Attaches the PNG to the Business Profile (`qr_code` Attach Image field).
    Returns the file URL, or raises if no URL is available.
    """
    biz = frappe.get_doc("Business Profile", business_name)
    url = get_registration_url(business_name)
    if not url:
        frappe.throw(
            _("No registration Web Form linked to this business. Set 'Registration Web Form' first."),
            frappe.ValidationError,
        )

    # Build the absolute URL the QR should encode.
    site_url = frappe.utils.get_url(url)
    try:
        import pyqrcode

        qr = pyqrcode.create(site_url)
        png_b64 = qr.png_as_base64_str(scale=6)
        png_bytes = base64.b64decode(png_b64)
    except Exception as e:
        frappe.throw(_("Could not generate QR code: {0}").format(str(e)), frappe.ValidationError)

    # Remove any prior QR file for this business (keep one per business).
    for old in frappe.get_all(
        "File",
        filters={"attached_to_doctype": "Business Profile", "attached_to_name": business_name,
                 "file_name": ["like", "qr_%"]},
        pluck="name",
    ):
        try:
            frappe.delete_doc("File", old, force=True, ignore_permissions=True)
        except Exception:
            pass

    file_doc = frappe.get_doc({
        "doctype": "File",
        "file_name": f"qr_{business_name.replace(' ', '_')}.png",
        "attached_to_doctype": "Business Profile",
        "attached_to_name": business_name,
        "is_private": 0,
        "content": png_bytes,
    })
    file_doc.insert(ignore_permissions=True)

    frappe.db.set_value("Business Profile", business_name, {
        "qr_code": file_doc.file_url,
        "registration_url": site_url,
    })
    frappe.db.commit()
    return {"qr_code": file_doc.file_url, "url": site_url, "file": file_doc.name}


def register_customer(business_name, data):
    """Webform submit handler: find-or-create a customer and link it to the business.

    `data` is a dict of customer fields: customer_name, mobile_number,
    whatsapp_number, email_address, date_of_birth, wedding_anniversary_date,
    partner_name, address, whatsapp_marketing_consent.

    Returns the Customer Contact name + whether it was newly created.
    """
    mobile = (data.get("mobile_number") or "").strip()
    if not mobile:
        frappe.throw(_("Mobile number is required."), frappe.ValidationError)

    biz = frappe.get_doc("Business Profile", business_name)

    # Find existing customer by mobile (business-agnostic — same person may
    # shop at many businesses).
    existing = frappe.get_all(
        "Customer Contact",
        filters={"mobile_number": mobile},
        fields=["name"],
        limit=1,
    )

    if existing:
        cust = frappe.get_doc("Customer Contact", existing[0].name)
        created = False
    else:
        cust = frappe.new_doc("Customer Contact")
        cust.mobile_number = mobile
        created = True

    # Update person-level fields.
    for field in ("customer_name", "whatsapp_number", "email_address", "date_of_birth",
                  "wedding_anniversary_date", "partner_name", "address"):
        if data.get(field):
            cust.set(field, data.get(field))

    # Primary business: first link becomes the primary.
    if not cust.business:
        cust.business = business_name

    # Ensure the business link exists (idempotent — one link per business).
    linked = False
    for row in cust.customer_businesses:
        if row.business == business_name:
            row.consent = 1 if data.get("whatsapp_marketing_consent") else 0
            row.customer_category = data.get("customer_category") or row.customer_category
            row.customer_group = data.get("customer_group") or row.customer_group
            row.customer_status = "Active"
            linked = True
            break
    if not linked:
        cust.append("customer_businesses", {
            "business": business_name,
            "consent": 1 if data.get("whatsapp_marketing_consent") else 0,
            "customer_category": data.get("customer_category"),
            "customer_group": data.get("customer_group"),
            "customer_status": "Active",
            "joined_date": frappe.utils.today(),
        })

    cust.flags.ignore_permissions = True
    cust.save()

    # Mirror consent onto the legacy fields for backward compat.
    if data.get("whatsapp_marketing_consent"):
        frappe.db.set_value("Customer Contact", cust.name, {
            "whatsapp_marketing_consent": 1,
            "consent_date": frappe.utils.now_datetime(),
        })
    frappe.db.commit()

    return {"customer": cust.name, "created": created}
