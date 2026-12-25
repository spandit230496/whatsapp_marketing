# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Whitelisted campaign endpoints (Desk + API).

`preview` and `send` back the manual-sending flow. The send endpoint requires
an explicit `confirm` flag — it NEVER enqueues without the user having clicked
"Send WhatsApp Messages" and confirmed, enforcing the manual-mode guarantee.

Security: business-scope access control + audit logging via services/security.py.
"""

import frappe
from frappe import _

from whatsapp_marketing.services.campaign_service import (
    preview_campaign,
    enqueue_campaign,
)
from whatsapp_marketing.services.security import (
    check_send_permission,
    rate_limit,
    log_audit,
)


@frappe.whitelist()
def set_recipients(campaign, customers):
    """Persist the explicit recipient list for a campaign (child table).

    Replaces all Campaign Recipient rows with the given Customer Contact names
    and recomputes eligible_count. Used by the portal's campaign wizard so the
    recipient count shown on the card matches what was selected.

    customers: list of Customer Contact names (strings).
    """
    doc = check_send_permission("Marketing Campaign", campaign)
    names = list(dict.fromkeys([c for c in (customers or []) if c]))
    # Validate all belong to this business + are real docs.
    for n in names:
        if not frappe.db.exists("Customer Contact", n):
            frappe.throw(_("Customer {0} does not exist").format(n), frappe.ValidationError)
        cust_business = frappe.db.get_value("Customer Contact", n, "business")
        if cust_business != doc.business:
            frappe.throw(
                _("Customer {0} does not belong to this business").format(n),
                frappe.ValidationError,
            )
    doc.recipients = []
    for n in names:
        row = doc.append("recipients", {})
        row.customer = n
    doc.save(ignore_permissions=True)
    doc.update_eligible_count()
    log_audit(
        frappe.session.user,
        "Campaign Recipients Updated",
        "Marketing Campaign",
        campaign,
        details=f"recipients={len(names)}",
    )
    return {
        "recipients": len(names),
        "eligible_count": doc.eligible_count,
    }


@frappe.whitelist()
def preview(campaign):
    """Return eligible count + message preview for the confirm dialog."""
    doc = check_send_permission("Marketing Campaign", campaign)
    return preview_campaign(doc)


@frappe.whitelist()
def send(campaign, confirm=False):
    """Send a campaign to all eligible customers.

    Manual mode: requires confirm=True (explicit button click + confirmation).
    Automatic mode: allowed, but still requires a valid campaign.

    Business isolation: the user must belong to the campaign's business.
    Rate limit: 60 sends/minute per user (defensive).
    """
    doc = check_send_permission("Marketing Campaign", campaign)
    if doc.sending_mode == "Manual" and not confirm:
        frappe.throw(
            _("Manual sending requires explicit confirmation. Please click 'Send WhatsApp Messages' and confirm."),
            frappe.ValidationError,
        )
    if not rate_limit("campaign_send", limit=60, window=60):
        frappe.throw(_("Too many send requests. Please wait a moment and try again."), frappe.TooManyRequestsError)
    result = enqueue_campaign(campaign)
    log_audit(
        frappe.session.user,
        "Campaign Sent",
        "Marketing Campaign",
        campaign,
        details=f"mode={doc.sending_mode}, confirm={confirm}",
    )
    return result
