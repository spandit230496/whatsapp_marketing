# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Coupon generator — unique codes, issue/expiry, dedup, ERPNext redemption hook.

`generate_coupon` creates a unique Marketing Coupon for a customer+offer+campaign,
applying the offer's validity_days, coupon_prefix, and max_usage. Ensures a
customer gets at most one coupon per occasion-type per year (per-year dedup,
matching the occasion engine's once-per-year rule).

NOTE: uses `Marketing Coupon` (per-business SaaS coupon), NOT ERPNext's
`Coupon Code` (which is ERP pricing and ships with ERPNext).
"""

import secrets
import string

import frappe
from frappe import _
from frappe.utils import getdate, nowdate, add_days, flt, cint, now_datetime

COUPON_DOCTYPE = "Marketing Coupon"


def generate_coupon(business, customer, offer=None, campaign=None, occasion_campaign=None, occasion_type=None):
    """Create a unique coupon for a customer.

    offer: Occasion Offer name or doc. Returns the Marketing Coupon name.
    Dedups: if the customer already has a coupon for this occasion_type in the
    current year, returns the existing one.

    campaign: Marketing Campaign name (promo coupons).
    occasion_campaign: Occasion Campaign name (birthday/anniversary coupons).
    Exactly one of these should be set.
    """
    if isinstance(offer, str):
        offer = frappe.get_doc("Occasion Offer", offer)
    if not offer:
        raise frappe.ValidationError(_("An Occasion Offer is required to generate a coupon."))

    occasion_type = occasion_type or offer.occasion_type
    year = getdate(nowdate()).year

    # Per-year dedup: one coupon per customer+occasion_type per year.
    existing = frappe.get_value(
        COUPON_DOCTYPE,
        {
            "customer": customer,
            "occasion_type": occasion_type,
            "business": business,
            "issue_date": ["between", [f"{year}-01-01", f"{year}-12-31"]],
        },
        "name",
    )
    if existing:
        return existing

    code = _generate_unique_code(offer)
    coupon = frappe.new_doc(COUPON_DOCTYPE)
    coupon.coupon_code = code
    coupon.business = business
    coupon.customer = customer
    coupon.campaign = campaign
    coupon.occasion_campaign = occasion_campaign
    coupon.occasion_type = occasion_type
    coupon.offer = offer.name
    coupon.issue_date = getdate(nowdate())
    coupon.expiry_date = add_days(getdate(nowdate()), cint(offer.validity_days or 7))
    coupon.max_usage = cint(offer.maximum_usage or 1)
    coupon.redemption_status = "Unused"
    coupon.flags.ignore_permissions = True
    coupon.insert()
    return coupon.name


def _generate_unique_code(offer, length=8):
    """Generate a unique, human-friendly coupon code."""
    alphabet = string.ascii_uppercase + string.digits
    prefix = (offer.coupon_prefix or "VFL").upper().replace(" ", "")
    for _ in range(20):
        suffix = "".join(secrets.choice(alphabet) for _ in range(length))
        code = f"{prefix}-{suffix}"
        if not frappe.db.exists(COUPON_DOCTYPE, {"coupon_code": code}):
            return code
    raise frappe.ValidationError(_("Could not generate a unique coupon code after 20 attempts."))


def get_coupon_details(coupon_code):
    """Resolve a coupon by code (for ERPNext redemption). Returns dict or None."""
    return frappe.get_value(
        COUPON_DOCTYPE,
        {"coupon_code": coupon_code},
        ["name", "business", "customer", "offer", "occasion_type", "redemption_status",
         "expiry_date", "max_usage", "usage_count"],
        as_dict=True,
    )


def redeem_coupon(coupon_code, via_doc=None):
    """Redemption entry point (called by ERPNext Sales Order/Sales Invoice hook)."""
    coupon = frappe.get_value(COUPON_DOCTYPE, {"coupon_code": coupon_code}, "name")
    if not coupon:
        raise frappe.ValidationError(_("Coupon {0} not found.").format(coupon_code))
    doc = frappe.get_doc(COUPON_DOCTYPE, coupon)
    return doc.redeem(via_doc=via_doc)
