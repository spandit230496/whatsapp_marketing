# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Message processor — shared by Automatic, Manual, and Scheduled sending.

`enqueue_message` creates a Message Queue row; `process_message` runs in a
background job and dispatches to the WhatsApp client (or marks failure with
safe retry). This is the single processing pipeline for ALL sending modes.

Delivery status (delivered/read) is applied by the webhook (api/webhook.py)
via monotonic status transitions. Send failures are retried up to
MessageQueue.MAX_RETRIES with exponential backoff between attempts.
"""

import json

import frappe
from frappe import _
from frappe.utils import now_datetime, cint, flt

MAX_RETRIES = 3


def enqueue_message(
    business,
    customer,
    message_type="Marketing",
    sending_mode="Automatic",
    scheduled_datetime=None,
    message_content=None,
    whatsapp_template=None,
    campaign=None,
    occasion_campaign=None,
    campaign_log=None,
    coupon_code=None,
    offer=None,
    media_url=None,
    priority=None,
    commit=False,
):
    """Create a Message Queue row and, for immediate Automatic sending, enqueue it.

    For Manual sending the row is created as Pending; the Desk "Send WhatsApp
    Messages" button + confirmation then calls `enqueue_messages()` which flips
    them to Queued and dispatches.
    """
    mq = frappe.new_doc("Message Queue")
    mq.business = business
    mq.customer = customer
    mq.message_type = message_type
    mq.sending_mode = sending_mode
    mq.scheduled_datetime = scheduled_datetime or now_datetime()
    mq.message_content = message_content
    mq.whatsapp_template = whatsapp_template
    mq.campaign = campaign
    mq.occasion_campaign = occasion_campaign
    mq.campaign_log = campaign_log
    mq.coupon_code = coupon_code
    mq.offer = offer
    mq.media_url = media_url
    if priority:
        mq.priority = priority
    mq.status = "Pending"
    mq.flags.ignore_permissions = True
    mq.insert()

    if sending_mode == "Automatic":
        if commit:
            frappe.db.commit()
        mq.enqueue()
    return mq.name


def enqueue_messages(message_ids):
    """Flip a set of Pending messages to Queued and dispatch them (Manual/Scheduled).

    Called ONLY after explicit user confirmation for Manual mode.
    """
    queued = 0
    for mid in message_ids:
        mq = frappe.get_doc("Message Queue", mid)
        if mq.status == "Pending":
            mq.enqueue()
            queued += 1
    return queued


def process_message(message_id):
    """Background job: actually send one message through the WhatsApp client."""
    mq = frappe.get_doc("Message Queue", message_id)
    if mq.status not in ("Queued", "Pending"):
        return
    mq.status = "Sending"
    mq.last_attempt_at = now_datetime()
    mq.save(ignore_permissions=True)

    try:
        from whatsapp_marketing.services.whatsapp_client import send_message

        result = send_message(mq)
        mq.mark_sent(
            api_response=result.get("api_response"),
            wamid=_extract_wamid(result.get("api_response")),
        )
        _rollup_delivery(mq)
    except Exception as e:
        frappe.db.rollback()
        doc = frappe.get_doc("Message Queue", message_id)
        doc.mark_failed(str(e))
        frappe.log_error(str(e), f"WhatsApp message send failed: {message_id}")


def _extract_wamid(api_response):
    """Extract the WhatsApp message ID (wamid) from the Cloud API response."""
    if not api_response:
        return None
    try:
        data = json.loads(api_response)
    except (TypeError, ValueError):
        return None
    return data.get("messages", [{}])[0].get("id") or data.get("message_id")


def _rollup_delivery(mq):
    """After a send, roll delivery counts up to the Campaign Log and campaign."""
    if not mq.campaign_log:
        return
    counts = frappe.db.sql(
        """
        SELECT
            SUM(status IN ('Sent','Delivered','Read')) as sent,
            SUM(status = 'Delivered') as delivered,
            SUM(status = 'Read') as read_cnt,
            SUM(status = 'Failed') as failed
        FROM `tabMessage Queue`
        WHERE campaign_log = %s
        """,
        mq.campaign_log,
        as_dict=True,
    )[0]
    frappe.db.set_value("Campaign Log", mq.campaign_log, {
        "total_sent": int(counts.sent or 0),
        "total_delivered": int(counts.delivered or 0),
        "total_failed": int(counts.failed or 0),
    })
