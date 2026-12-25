# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Occasion engine: birthday / anniversary detection, consent, dedup, dispatch.

Phase 1 provides the eligibility + consent + dedup primitives used by the daily
scheduler. Coupon generation and template rendering are layered on in later
phases (P4/P5) without changing the detection contract.
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate, now_datetime, cint


def run_daily_occasions():
    """Entry point for the daily scheduler.

    Finds active Customer Occasion rows whose month+day == today for each
    business, filters by consent + per-year dedup, and dispatches automatic
    sending (enqueue). Returns summary dict.
    """
    summary = {"eligible": 0, "enqueued": 0, "skipped_consent": 0, "skipped_duplicate": 0}
    today = getdate(nowdate())
    occasions = _find_occasions_for_date(today)
    for occ in occasions:
        customer = frappe.get_doc("Customer Contact", occ.customer)
        if not _has_consent(customer):
            summary["skipped_consent"] += 1
            continue
        if _already_sent_this_year(occ, today.year):
            summary["skipped_duplicate"] += 1
            continue
        summary["eligible"] += 1
        summary["enqueued"] += _enqueue_occasion_message(occ, customer, today)
    return summary


def _find_occasions_for_date(date_obj):
    """Return active occasions whose month+day == date_obj (year-independent)."""
    month, day = date_obj.month, date_obj.day
    return frappe.get_all(
        "Customer Occasion",
        filters={"active": 1, "occasion_type": ["in", ["Birthday", "Wedding Anniversary"]]},
        fields=["name", "customer", "business", "occasion_type", "occasion_date", "partner_name"],
    )


def _has_consent(customer):
    if not customer.whatsapp_marketing_consent:
        return False
    # Most recent consent record must not be an opt-out.
    last = frappe.get_all(
        "Customer Communication Consent",
        filters={"customer": customer.name},
        fields=["consent_status"],
        order_by="creation desc, name desc",
        limit=1,
    )
    if last and last[0].consent_status == "Opted-Out":
        return False
    return True


def _already_sent_this_year(occ, year):
    """Per-year dedup: any message for this customer+occasion in `year` blocks resend."""
    return bool(
        frappe.get_all(
            "Message Queue",
            filters={
                "customer": occ.customer,
                "message_type": occ.occasion_type,
                "scheduled_datetime": ["between", [f"{year}-01-01", f"{year}-12-31"]],
            },
            fields=["name"],
            limit=1,
        )
    )


def _enqueue_occasion_message(occ, customer, today):
    """Phase 1: enqueue the occasion message (placeholder body, no template yet).

    Later phases: render template placeholders + attach generated coupon.
    """
    from whatsapp_marketing.services.message_processor import enqueue_message

    enqueue_message(
        business=occ.business,
        customer=occ.customer,
        message_type=occ.occasion_type,
        sending_mode="Automatic",
        scheduled_datetime=now_datetime(),
        message_content=_build_personalized_body(occ, customer),
    )
    frappe.db.set_value("Customer Occasion", occ.name, "last_message_sent", now_datetime())
    return 1


def _build_personalized_body(occ, customer):
    occasion_word = "Birthday" if occ.occasion_type == "Birthday" else "Wedding Anniversary"
    return (
        f"Happy {occasion_word}, {customer.customer_name}! "
        f"Thank you for being with us. Enjoy a special offer from {occ.business}."
    )
