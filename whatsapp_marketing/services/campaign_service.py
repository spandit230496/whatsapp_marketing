# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Campaign service — segmentation, scheduling, enqueue, and preview.

Central logic for Marketing Campaign and Occasion Campaign. All sending modes
(Automatic, Manual, Scheduled) share the same enqueue/processing pipeline
(message_processor.enqueue_message). Manual mode never enqueues until the user
explicitly confirms via the Desk "Send WhatsApp Messages" button.
"""

import json

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime, add_to_date, cint, flt


def resolve_target(campaign):
    """Return list of eligible Customer Contact names for a campaign.

    Eligibility = business match + consent + optional segmentation.
    If the campaign has EXPLICIT recipients (Campaign Recipient child table),
    those override segmentation — the campaign sends only to the listed
    customers (still consent-gated).
    """
    if campaign.get("recipients"):
        eligible = []
        for r in campaign.recipients:
            if _has_consent(r.customer):
                eligible.append(r.customer)
        return eligible
    filters = {"business": campaign.business, "docstatus": ["<", 2]}
    if campaign.target_customer_group:
        filters["customer_group"] = campaign.target_customer_group
    if campaign.target_customer_segment:
        filters["customer_category"] = campaign.target_customer_segment
    customers = frappe.get_all("Customer Contact", filters=filters, fields=["name"])
    eligible = []
    for c in customers:
        if _has_consent(c.name):
            eligible.append(c.name)
    return eligible


def _has_consent(customer_name):
    """Consent check: flag on AND no recent Opted-Out record."""
    flag = frappe.db.get_value("Customer Contact", customer_name, "whatsapp_marketing_consent")
    if not flag:
        return False
    last = frappe.get_all(
        "Customer Communication Consent",
        filters={"customer": customer_name},
        fields=["consent_status"],
        order_by="creation desc, name desc",
        limit=1,
    )
    if last and last[0].consent_status == "Opted-Out":
        return False
    return True


def preview_campaign(campaign):
    """Return the message preview + eligible count for the Desk confirm dialog."""
    eligible = resolve_target(campaign)
    preview = _render_preview(campaign)
    return {"eligible_count": len(eligible), "preview": preview, "recipients": eligible}


def _render_preview(campaign):
    """Render a sample message using the campaign's template (first customer)."""
    customers = resolve_target(campaign)
    sample_customer = customers[0] if customers else None
    if not sample_customer:
        return campaign.promotional_content or ""
    # Substitute placeholders using a sample customer
    cust = frappe.get_doc("Customer Contact", sample_customer)
    body = campaign.promotional_content or ""
    if campaign.whatsapp_template:
        tpl = frappe.get_doc("WhatsApp Template", campaign.whatsapp_template)
        body = tpl.message_body or body
    import re
    mapping = {
        "customer_name": cust.customer_name,
        "partner_name": cust.partner_name or "",
        "business": campaign.business,
        "mobile_number": cust.mobile_number,
    }
    for m in re.finditer(r"\{\{\s*(\w+)\s*\}\}", body):
        key = m.group(1)
        body = body.replace(m.group(0), str(mapping.get(key, "")))
    return body


def enqueue_campaign(campaign_name, commit=False):
    """Enqueue a Marketing Campaign for sending (all eligible customers).

    Automatic mode calls this directly. Manual mode calls this ONLY after the
    user clicks "Send WhatsApp Messages" + confirms.
    """
    campaign = frappe.get_doc("Marketing Campaign", campaign_name)
    eligible = resolve_target(campaign)
    if not eligible:
        return {"enqueued": 0, "eligible": 0}

    # Create a Campaign Log for this run.
    log = frappe.new_doc("Campaign Log")
    log.campaign_name = campaign.campaign_name
    log.reference_doctype = "Marketing Campaign"
    log.reference_name = campaign.name
    log.business = campaign.business
    log.run_type = campaign.sending_mode
    log.started_at = now_datetime()
    log.total_eligible = len(eligible)
    log.status = "Running"
    log.flags.ignore_permissions = True
    log.insert()

    from whatsapp_marketing.services.message_processor import enqueue_message

    enqueued = 0
    for cust in eligible:
        try:
            enqueue_message(
                business=campaign.business,
                customer=cust,
                message_type="Marketing",
                sending_mode=campaign.sending_mode,
                scheduled_datetime=now_datetime(),
                message_content=campaign.promotional_content,
                whatsapp_template=campaign.whatsapp_template,
                campaign=campaign.name,
                campaign_log=log.name,
                media_url=campaign.advertisement_image or campaign.advertisement_video,
                commit=commit,
            )
            enqueued += 1
        except Exception as e:
            frappe.log_error(str(e), "Campaign enqueue failed for {0}".format(cust))

    frappe.db.set_value("Marketing Campaign", campaign.name, {
        "campaign_status": "Completed" if enqueued else "Failed",
        "last_run_at": now_datetime(),
        "sent_count": enqueued,
    })
    frappe.db.set_value("Campaign Log", log.name, {
        "total_sent": enqueued,
        "finished_at": now_datetime(),
        "status": "Completed",
    })
    if commit:
        frappe.db.commit()
    return {"enqueued": enqueued, "eligible": len(eligible), "campaign_log": log.name}


def run_scheduled_campaigns():
    """Scheduler entry: fire campaigns whose scheduled_datetime has arrived.

    Only Automatic-mode campaigns with a scheduled_datetime <= now and status
    Draft/Scheduled are dispatched. Manual campaigns are NEVER auto-fired.
    """
    now = now_datetime()
    campaigns = frappe.get_all(
        "Marketing Campaign",
        filters={
            "sending_mode": "Automatic",
            "scheduled_datetime": ["<=", now],
            "campaign_status": ["in", ["Draft", "Scheduled"]],
        },
        fields=["name"],
    )
    fired = 0
    for c in campaigns:
        try:
            enqueue_campaign(c.name)
            fired += 1
        except Exception as e:
            frappe.log_error(str(e), "Scheduled campaign failed: {0}".format(c.name))
    return fired
