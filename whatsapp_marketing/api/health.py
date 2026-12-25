# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Health / status endpoints for monitoring and the Desk dashboard."""

import frappe
from frappe import _


@frappe.whitelist()
def ping():
    """Liveness probe — returns the app version + service status."""
    return {
        "app": "whatsapp_marketing",
        "status": "ok",
        "site": frappe.local.site,
    }


@frappe.whitelist()
def get_csrf_token():
    """Return the current session's CSRF token.

    Frappe 16 exposes no public REST endpoint for this (frappe.auth.get_csrf_token
    does not exist; frappe.sessions.get_csrf_token is not whitelisted). The SPA
    needs it to send X-Frappe-CSRF-Token on unsafe methods once a session has a
    csrf_token generated (e.g. after visiting the Desk). Mirrors frappe.csrf_token
    used by the Desk client.
    """
    from frappe.sessions import get_csrf_token as _get_csrf_token

    return _get_csrf_token()


@frappe.whitelist()
def dashboard(business=None):
    """Return summary metrics for a Business dashboard.

    If no business is given, aggregates across the user's accessible businesses.
    """
    from whatsapp_marketing.services.permissions import get_user_businesses

    user_businesses = get_user_businesses()
    if business:
        if business not in user_businesses and not (
            frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles()
        ):
            frappe.throw(_("You do not have access to this business."), frappe.PermissionError)
        business_list = [business]
    else:
        business_list = user_businesses

    if not business_list:
        return {"businesses": [], "totals": {}}

    biz_placeholders = ",".join(["%s"] * len(business_list))

    totals = frappe.db.sql(
        f"""
        SELECT
            (SELECT COUNT(*) FROM `tabCustomer Contact` WHERE business IN ({biz_placeholders})) AS customers,
            (SELECT COUNT(*) FROM `tabMarketing Campaign` WHERE business IN ({biz_placeholders})) AS campaigns,
            (SELECT COUNT(*) FROM `tabMessage Queue` WHERE business IN ({biz_placeholders})) AS messages,
            (SELECT COUNT(*) FROM `tabMessage Queue` WHERE business IN ({biz_placeholders}) AND status='Failed') AS failed,
            (SELECT COUNT(*) FROM `tabMarketing Coupon` WHERE business IN ({biz_placeholders})) AS coupons,
            (SELECT COUNT(*) FROM `tabAudit Log`) AS audits
        """,
        business_list * 5,
        as_dict=True,
    )[0]

    per_business = frappe.db.sql(
        f"""
        SELECT b.name AS business, b.business_name,
            (SELECT COUNT(*) FROM `tabCustomer Contact` c WHERE c.business=b.name) AS customers,
            (SELECT COUNT(*) FROM `tabMessage Queue` m WHERE m.business=b.name) AS messages,
            (SELECT COUNT(*) FROM `tabMarketing Coupon` cp WHERE cp.business=b.name) AS coupons
        FROM `tabBusiness Profile` b
        WHERE b.name IN ({biz_placeholders})
        """,
        business_list,
        as_dict=True,
    )

    return {
        "businesses": per_business,
        "totals": {k: int(v or 0) for k, v in totals.items()},
    }


@frappe.whitelist()
def campaign_trend(business=None, days=30):
    """Return daily sent/delivered counts for the last N days (dashboard chart)."""
    from whatsapp_marketing.services.permissions import get_user_businesses

    business_list = [business] if business else get_user_businesses()
    if not business_list:
        return {"labels": [], "sent": [], "delivered": []}
    biz_placeholders = ",".join(["%s"] * len(business_list))
    rows = frappe.db.sql(
        f"""
        SELECT DATE(creation) AS day,
               SUM(status IN ('Sent','Delivered','Read')) AS sent,
               SUM(status IN ('Delivered','Read')) AS delivered
        FROM `tabMessage Queue`
        WHERE business IN ({biz_placeholders})
          AND creation >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
        GROUP BY DATE(creation)
        ORDER BY day ASC
        """,
        business_list + [days],
        as_dict=True,
    )
    return {
        "labels": [str(r.day) for r in rows],
        "sent": [int(r.sent or 0) for r in rows],
        "delivered": [int(r.delivered or 0) for r in rows],
    }
