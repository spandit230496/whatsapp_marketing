"""Whitelisted actions for Message Queue rows (Retry button).

Retry resets the retry counter and re-enqueues a Failed/Cancelled message to the
background worker. Business access is enforced so a user can only retry messages
that belong to a business they manage.
"""
import frappe
from frappe import _


@frappe.whitelist()
def retry_message(message_id):
    """Reset attempt_count and re-enqueue a Failed/Cancelled message."""
    if not message_id:
        frappe.throw(_("Message ID is required."), frappe.ValidationError)

    doc = frappe.get_doc("Message Queue", message_id)

    # Business access: the acting user must manage the message's business.
    from whatsapp_marketing.services.security import assert_business_access

    assert_business_access(doc.business)

    result = doc.retry()

    # Audit trail.
    from whatsapp_marketing.services.security import log_audit

    log_audit(
        user=frappe.session.user,
        action="Message Sent",
        doctype="Message Queue",
        docname=doc.name,
        details=f"manual retry of message for {doc.customer} ({doc.message_type})",
    )

    return {"status": result["status"], "attempt_count": result["attempt_count"], "name": doc.name}


@frappe.whitelist()
def resend_message(message_id):
    """Re-enqueue a message in ANY state (Sent/Delivered/Read/Failed/Completed).

    This is the manual "Resend" action from the Message History. It allows
    re-sending a message that was already delivered (e.g. the customer missed it),
    or retrying a failed one, regardless of the current status. Business access is
    enforced so a user can only resend messages that belong to a business they manage.
    """
    if not message_id:
        frappe.throw(_("Message ID is required."), frappe.ValidationError)

    doc = frappe.get_doc("Message Queue", message_id)

    # Business access: the acting user must manage the message's business.
    from whatsapp_marketing.services.security import assert_business_access

    assert_business_access(doc.business)

    result = doc.resend()

    # Audit trail.
    from whatsapp_marketing.services.security import log_audit

    log_audit(
        user=frappe.session.user,
        action="Message Sent",
        doctype="Message Queue",
        docname=doc.name,
        details=f"manual resend of message for {doc.customer} ({doc.message_type})",
    )

    return {"status": result["status"], "attempt_count": result["attempt_count"], "name": doc.name}
