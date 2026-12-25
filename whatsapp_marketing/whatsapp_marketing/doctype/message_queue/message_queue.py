# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime, cint, flt


class MessageQueue(Document):
    """The message unit. Shared by Automatic, Manual, and Scheduled sending.

    Status lifecycle:
      Pending -> Queued -> Sending -> Sent -> Delivered -> Read
      Pending -> Queued -> Sending -> Failed (safe retry up to MAX_RETRIES)
      Cancelled (user abort before send)

    Delivery statuses (Delivered/Read) are monotonic — a message never regresses
    from Delivered back to Sent. The webhook calls mark_delivered/mark_read only
    after Sent. Retries only apply to send failures (pre-Sent).
    """

    MAX_RETRIES = 3

    def validate(self):
        self._set_idempotency_key()
        self._set_delivery_priority()

    def _set_idempotency_key(self):
        if not self.idempotency_key and self.customer:
            self.idempotency_key = (
                f"{self.business}:{self.customer}:{self.message_type}:{self.scheduled_datetime}"
            )

    def _set_delivery_priority(self):
        # High priority for manual/campaign sends; low for bulk.
        if not self.priority:
            self.priority = 2

    def enqueue(self):
        """Mark Queued and enqueue a background job to send."""
        if self.status == "Cancelled":
            frappe.throw(_("Cannot enqueue a cancelled message."), frappe.ValidationError)
        self.status = "Queued"
        self.save(ignore_permissions=True)
        frappe.enqueue(
            "whatsapp_marketing.services.message_processor.process_message",
            queue="default",
            timeout=300,
            message_id=self.name,
            now=False,
        )

    def mark_sent(self, api_response=None, wamid=None):
        self.status = "Sent"
        self.sent_date = now_datetime()
        if api_response:
            self.api_response = api_response
        if wamid:
            self.wamid = wamid
        self.save(ignore_permissions=True)

    def mark_delivered(self):
        # Monotonic: only advance from Sent.
        if self.status in ("Delivered", "Read"):
            return
        self.status = "Delivered"
        self.delivered_date = now_datetime()
        self.save(ignore_permissions=True)

    def mark_read(self):
        # Monotonic: only advance to Read.
        if self.status == "Read":
            return
        self.status = "Read"
        self.read_date = now_datetime()
        self.save(ignore_permissions=True)

    def mark_failed(self, error):
        self.error_message = error
        self.last_error = error
        self.last_attempt_at = now_datetime()
        self.attempt_count = cint(self.attempt_count) + 1
        if self.attempt_count <= self.MAX_RETRIES:
            self.status = "Queued"
            self.save(ignore_permissions=True)
            frappe.enqueue(
                "whatsapp_marketing.services.message_processor.process_message",
                queue="default",
                timeout=300,
                message_id=self.name,
                now=False,
            )
        else:
            self.status = "Failed"
            self.save(ignore_permissions=True)

    def retry(self):
        """Reset the retry counter and re-enqueue a Failed/Cancelled message.

        This is the manual "Retry" button on the Message Queue form. It resets
        attempt_count (so MAX_RETRIES applies fresh), clears the error, and
        re-enqueues the message to the background worker.
        """
        if self.status not in ("Failed", "Cancelled"):
            frappe.throw(
                _("Only a Failed or Cancelled message can be retried. Current status: {0}").format(self.status),
                frappe.ValidationError,
            )
        self.attempt_count = 0
        self.retry_count = cint(self.retry_count) + 1
        self.error_message = None
        self.last_error = None
        self.status = "Queued"
        self.save(ignore_permissions=True)
        frappe.enqueue(
            "whatsapp_marketing.services.message_processor.process_message",
            queue="default",
            timeout=300,
            message_id=self.name,
            now=False,
        )
        return {"status": self.status, "attempt_count": self.attempt_count}

    def resend(self):
        """Re-enqueue a message in ANY terminal state (Sent/Delivered/Read/Failed).

        This is the manual "Resend" button on the Message History. It resets the
        attempt counter, clears the error, and re-enqueues a fresh send attempt to
        the background worker — regardless of the current status, so a previously
        delivered message can be re-sent on request (e.g. a customer missed it).
        """
        if self.status in ("Queued", "Sending"):
            frappe.throw(
                _("Message is already being sent (status: {0}).").format(self.status),
                frappe.ValidationError,
            )
        self.attempt_count = 0
        self.retry_count = cint(self.retry_count) + 1
        self.error_message = None
        self.last_error = None
        self.last_attempt_at = None
        self.wamid = None
        self.status = "Queued"
        self.save(ignore_permissions=True)
        frappe.enqueue(
            "whatsapp_marketing.services.message_processor.process_message",
            queue="default",
            timeout=300,
            message_id=self.name,
            now=False,
        )
        return {"status": self.status, "attempt_count": self.attempt_count}

    def cancel(self):
        self.status = "Cancelled"
        self.save(ignore_permissions=True)
