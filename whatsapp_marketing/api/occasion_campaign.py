# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Whitelisted Occasion Campaign endpoints (Desk + API).

The Manual-mode flow: preview shows eligible count + sample message; send
requires an explicit `confirm` flag. It NEVER enqueues without the user having
clicked "Send WhatsApp Messages" and confirmed.

Security: business-scope access control + audit logging via services/security.py.
"""

import frappe
from frappe import _

from whatsapp_marketing.services.occasion_campaign_service import (
    preview_occasion_campaign,
    send_occasion_campaign,
)
from whatsapp_marketing.services.security import (
    check_send_permission,
    rate_limit,
    log_audit,
)


@frappe.whitelist()
def preview(campaign):
    """Return eligible count + sample preview for the confirm dialog."""
    doc = check_send_permission("Occasion Campaign", campaign)
    return preview_occasion_campaign(doc)


@frappe.whitelist()
def send(campaign, confirm=False):
    """Send an Occasion Campaign (Manual requires confirm=True)."""
    doc = check_send_permission("Occasion Campaign", campaign)
    if doc.sending_mode == "Manual" and not confirm:
        frappe.throw(
            _("Manual sending requires explicit confirmation. Please click 'Send WhatsApp Messages' and confirm."),
            frappe.ValidationError,
        )
    if not rate_limit("occasion_campaign_send", limit=60, window=60):
        frappe.throw(_("Too many send requests. Please wait a moment and try again."), frappe.TooManyRequestsError)
    result = send_occasion_campaign(campaign, confirm=confirm)
    log_audit(
        frappe.session.user,
        "Campaign Sent",
        "Occasion Campaign",
        campaign,
        details=f"mode={doc.sending_mode}, occasion={doc.occasion_type}, confirm={confirm}",
    )
    return result


@frappe.whitelist()
def stop(campaign):
    """Stop a recurring (repeat_daily) campaign. Sets status Cancelled so the
    scheduler no longer fires it. Safe to call on any campaign."""
    doc = check_send_permission("Occasion Campaign", campaign)
    frappe.db.set_value("Occasion Campaign", doc.name, {"campaign_status": "Cancelled"})
    frappe.db.commit()
    log_audit(
        frappe.session.user,
        "Campaign Stopped",
        "Occasion Campaign",
        doc.name,
        details=f"mode={doc.sending_mode}, repeat_daily={doc.repeat_daily}",
    )
    return {"name": doc.name, "campaign_status": "Cancelled"}


@frappe.whitelist()
def progress(campaign_log):
    """Return sending progress for a Campaign Log (success/failure/pending counts)."""
    log = check_send_permission("Campaign Log", campaign_log)
    counts = frappe.db.sql(
        """
        SELECT
            SUM(status IN ('Sent','Delivered','Read')) as sent,
            SUM(status = 'Failed') as failed,
            SUM(status IN ('Pending','Queued','Sending')) as pending
        FROM `tabMessage Queue`
        WHERE campaign_log = %s
        """,
        log.name,
        as_dict=True,
    )[0]
    return {
        "campaign_log": log.name,
        "status": log.status,
        "total_eligible": log.total_eligible,
        "total_sent": log.total_sent,
        "sent": int(counts.sent or 0),
        "failed": int(counts.failed or 0),
        "pending": int(counts.pending or 0),
    }
