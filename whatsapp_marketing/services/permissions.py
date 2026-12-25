# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Permissions — strict business-level data isolation.

The tenant root is `Business Profile`. Every business-scoped DocType is
filtered so a user sees only records for the Business (or businesses) they
manage. Roles:

  - Business Admin: full access to one business.
  - Business Manager: create/edit, no delete, one business.
  - Business Viewer: read-only, one business.
  - System Manager: full access to all businesses.

The `business` field is the isolation key on: Customer Contact, Customer
Occasion, Customer Communication Consent, Marketing Campaign, Occasion
Campaign, Campaign Log, Occasion Offer, Marketing Coupon, WhatsApp
Configuration, WhatsApp Template, Message Queue.

`get_user_businesses(user)` returns the list of Business names the user can
access (via `Business Profile User` child table or a fallback: all if
System Manager, else empty). `permission_query_conditions(doctype)` filters
queries; `has_permission(doc, user, ptype)` gates document access.
"""

import frappe
from frappe import _
from frappe.utils import cint

BUSINESS_SCOPED = [
    "Customer Contact",
    "Customer Occasion",
    "Customer Communication Consent",
    "Customer Category",
    "Marketing Campaign",
    "Occasion Campaign",
    "Campaign Log",
    "Occasion Offer",
    "Occasion Offer Product",
    "Occasion Offer Category",
    "Marketing Coupon",
    "WhatsApp Configuration",
    "WhatsApp Template",
    "WhatsApp Template Button",
    "Message Queue",
]


def get_user_businesses(user=None):
    """Return the list of Business Profile names the user can access.

    System Manager sees all. A business user sees only businesses where they
    have a `Business Profile User` row. Empty means no access (isolation).
    """
    user = user or frappe.session.user
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return frappe.get_all("Business Profile", filters={"status": ["in", ["Active", ""]]}, pluck="name")
    return frappe.get_all(
        "Business Profile User",
        filters={"user": user},
        pluck="parent",
    )


def get_permission_query_conditions(user, doctype=None):
    """Return a SQL WHERE fragment restricting a query to the user's businesses.

    Frappe calls this hook as `frappe.call(method, user, doctype=doctype)`.
    Signature must be `(user, doctype)`.
    """
    if not hasattr(frappe.local, "permission_checked_doctypes"):
        frappe.local.permission_checked_doctypes = set()
    if doctype not in BUSINESS_SCOPED:
        return ""
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return ""
    businesses = get_user_businesses(user)
    if not businesses:
        return "1=0"
    # MySQL-safe IN list.
    quoted = ",".join(f"'{frappe.db.escape(b)}'" for b in businesses)
    return f"`tab{doctype}`.`business` IN ({quoted})"


def has_permission(doc, ptype="read", user=None, debug=False):
    """Gate document access to the user's businesses.

    Frappe calls this hook as `frappe.call(method, doc=doc, ptype=ptype,
    user=user, debug=debug)`.
    """
    user = user or frappe.session.user
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return True
    if not hasattr(doc, "business") or not doc.business:
        return False
    businesses = get_user_businesses(user)
    return doc.business in businesses
