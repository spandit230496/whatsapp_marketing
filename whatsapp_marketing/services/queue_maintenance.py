# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Queue maintenance — stalls, retry sweep, and stuck-message recovery.

Runs periodically (scheduler). Handles:
  1. Messages stuck in `Sending` longer than STALL_MINUTES — requeue (retry).
  2. Messages stuck in `Queued` (job lost / worker restart) — requeue.
  3. Messages stuck in `Pending` past their scheduled_datetime (Auto mode) — enqueue.

Never touches Sent/Delivered/Read/Failed (terminal or in-flight terminal).
"""

import frappe
from frappe import _
from frappe.utils import now_datetime, cint, add_to_date

STALL_MINUTES = 10


def sweep_stalled_messages():
    """Requeue messages stuck in Sending/Queued/Pending beyond thresholds."""
    now = now_datetime()
    stall_cutoff = add_to_date(now, minutes=-STALL_MINUTES)
    recovered = 0

    # Stuck in Sending (job crashed / worker died mid-send).
    stalled = frappe.get_all(
        "Message Queue",
        filters={
            "status": "Sending",
            "modified": ["<=", stall_cutoff],
        },
        fields=["name"],
    )
    for row in stalled:
        if _requeue(row.name, "Stalled in Sending"):
            recovered += 1

    # Stuck in Queued (job lost after worker restart).
    queued_stuck = frappe.get_all(
        "Message Queue",
        filters={
            "status": "Queued",
            "modified": ["<=", stall_cutoff],
        },
        fields=["name"],
    )
    for row in queued_stuck:
        if _requeue(row.name, "Stuck in Queued"):
            recovered += 1

    # Pending Automatic messages whose scheduled time has passed.
    pending_due = frappe.get_all(
        "Message Queue",
        filters={
            "status": "Pending",
            "sending_mode": "Automatic",
            "scheduled_datetime": ["<=", now],
        },
        fields=["name"],
    )
    for row in pending_due:
        try:
            doc = frappe.get_doc("Message Queue", row.name)
            doc.enqueue()
            recovered += 1
        except Exception as e:
            frappe.log_error(str(e), "Queue sweep enqueue failed: {0}".format(row.name))

    return recovered


def _requeue(message_id, reason):
    """Requeue a message that is not past max attempts; else mark Failed."""
    doc = frappe.get_doc("Message Queue", message_id)
    if cint(doc.attempt_count) >= doc.MAX_RETRIES:
        doc.status = "Failed"
        doc.last_error = "{0}: {1}".format(reason, doc.last_error or "")
        doc.save(ignore_permissions=True)
        return 0
    doc.status = "Queued"
    doc.last_attempt_at = now_datetime()
    doc.attempt_count = cint(doc.attempt_count) + 1
    doc.last_error = reason
    doc.save(ignore_permissions=True)
    frappe.enqueue(
        "whatsapp_marketing.services.message_processor.process_message",
        queue="default",
        timeout=300,
        message_id=doc.name,
        now=False,
    )
    return 1
