# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""ERPNext integration — coupon redemption on Sales Order / Sales Invoice.

Wired via hooks.py doc_events. When an ERPNext document is submitted with a
coupon_code set (or a coupon is found in the order), the coupon is redeemed
through the standard Coupon Code flow. Safe: no-op if the coupon is already
used, expired, or not found (never blocks the order on coupon errors).
"""

import frappe
from frappe import _

from whatsapp_marketing.services.coupon_generator import redeem_coupon, get_coupon_details


def redeem_on_sales_order(doc, method=None):
    """Hook on Sales Order submit: redeem the coupon referenced by the doc."""
    _redeem_from_doc(doc)


def redeem_on_sales_invoice(doc, method=None):
    """Hook on Sales Invoice submit: redeem the coupon referenced by the doc."""
    _redeem_from_doc(doc)


def _redeem_from_doc(doc):
    coupon_code = None
    if hasattr(doc, "coupon_code") and doc.coupon_code:
        coupon_code = doc.coupon_code
    elif hasattr(doc, "coupon_list"):
        # ERPNext Coupon Code child table (coupon_list) — take the first.
        for row in doc.get("coupon_list") or []:
            if row.get("coupon_code"):
                coupon_code = row.get("coupon_code")
                break
    if not coupon_code:
        return

    details = get_coupon_details(coupon_code)
    if not details:
        frappe.log_error("Coupon {0} not found on {1} submit".format(coupon_code, doc.doctype), "Coupon Redemption")
        return
    try:
        redeem_coupon(coupon_code, via_doc=doc.name)
    except Exception as e:
        # Never block the ERPNext order; log and continue.
        frappe.log_error(str(e), "Coupon Redemption failed: {0}".format(coupon_code))
