# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""API security hardening for the WhatsApp Marketing app.

Centralizes:
- Business-scope access control (is the current user allowed on this business?)
- Input validation helpers
- Lightweight rate limiting (in-process, keyed by user + action)
- Audit logging of sensitive operations
"""

import frappe
from frappe import _

# In-process rate-limit bucket: {key: [timestamps]}
_rate_buckets = {}

# Actions that require a manual-confirm gate are enforced at the API layer,
# never re-invented here — this module only adds defensive checks.
BUSINESS_SCOPED_DOCTYPES = (
    "Customer Contact",
    "Customer Occasion",
    "Customer Communication Consent",
    "Customer Category",
    "Marketing Campaign",
    "Occasion Campaign",
    "Campaign Log",
    "Occasion Offer",
    "Marketing Coupon",
    "WhatsApp Configuration",
    "WhatsApp Template",
    "Message Queue",
)


def get_business_for_user(user=None):
    """Return the Business Profile the user belongs to (or None if none / System Manager)."""
    user = user or frappe.session.user
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return None  # System-level access: no single business
    rows = frappe.get_all(
        "Business Profile User",
        filters={"user": user},
        fields=["parent"],
        limit=1,
    )
    if not rows:
        return None
    return rows[0].parent


def assert_business_access(business, user=None, raise_error=True):
    """Raise if the user has no access to the given business.

    System Manager / Administrator bypass. Otherwise the user must be listed
    on the Business Profile's users child table.
    """
    user = user or frappe.session.user
    if user == "Administrator" or "System Manager" in frappe.get_roles(user):
        return True
    rows = frappe.get_all(
        "Business Profile User",
        filters={"user": user, "parent": business},
        fields=["parent"],
        limit=1,
    )
    allowed = bool(rows)
    if not allowed and raise_error:
        frappe.throw(
            _("You do not have access to Business {0}.").format(business),
            frappe.PermissionError,
        )
    return allowed


def require_role(role, user=None):
    """Raise unless the user holds the given role."""
    user = user or frappe.session.user
    if role not in frappe.get_roles(user):
        frappe.throw(
            _("You do not have the required role: {0}").format(role),
            frappe.PermissionError,
        )


def check_send_permission(doctype, docname):
    """Confirm the user may read the doc AND belongs to its business."""
    doc = frappe.get_doc(doctype, docname)
    frappe.has_permission(doc, ptype="read", throw=True)
    if getattr(doc, "business", None):
        assert_business_access(doc.business)
    return doc


def rate_limit(action, limit=60, window=60, key=None):
    """Simple sliding-window rate limit. Returns True if allowed, False if exceeded.

    Not a security boundary (in-process only) — a defensive guard against
    accidental double-fires from the Desk UI.
    """
    key = key or f"{frappe.session.user}:{action}"
    now = frappe.utils.now_datetime().timestamp()
    bucket = _rate_buckets.setdefault(key, [])
    bucket[:] = [t for t in bucket if now - t < window]
    if len(bucket) >= limit:
        return False
    bucket.append(now)
    return True


def log_audit(user, action, doctype=None, docname=None, details=None):
    """Write an audit trail row (best-effort; never blocks the caller)."""
    try:
        frappe.get_doc(
            {
                "doctype": "Audit Log",
                "user": user,
                "action": action,
                "reference_doctype": doctype,
                "reference_name": docname,
                "details": frappe.utils.cstr(details or "")[:2000],
            }
        ).insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception:
        # Audit must never break the main flow.
        frappe.db.rollback()


def validate_phone(phone):
    """Return a normalized E.164 phone or None if invalid.

    Accepts digits with optional leading +; strips spaces/dashes; requires
    10-15 digits (country code included).
    """
    if not phone:
        return None
    p = str(phone).strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if p.startswith("+"):
        p = p[1:]
    if not p.isdigit():
        return None
    if not (10 <= len(p) <= 15):
        return None
    return p
