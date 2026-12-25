# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Occasion Campaign service — Automatic + Manual sending for birthday/anniversary.

The Occasion Campaign is the automation instance for a business's birthday /
wedding-anniversary wishes (distinct from a Marketing Campaign promo). It
supports BOTH sending modes:

  Automatic: daily scheduler detects eligible customers, verifies consent,
    checks per-year dedup, generates a unique coupon, renders the template
    (personalized + offer + coupon), and enqueues to the shared pipeline.
  Manual: the Desk shows the eligible customers + preview + count; the user
    clicks "Send WhatsApp Messages" and confirms. ONLY then are messages
    enqueued. The manual mode NEVER sends before explicit confirmation.

All modes share message_processor.enqueue_message / process_message.
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate, now_datetime, cint, add_days

from whatsapp_marketing.services.message_processor import enqueue_message


def get_eligible_customers(campaign, repeat_daily=False):
    """Return eligible Customer Contact names for an Occasion Campaign.

    Eligibility = business match + occasion type + consent + per-year dedup.
    For a `repeat_daily` campaign, the per-year dedup is BYPASSED so the
    campaign re-sends to the day's eligibles every day (not just once a year).
    Returns list of dicts {name, customer_name, whatsapp_number, mobile_number}.
    """
    today = getdate(nowdate())
    month, day = today.month, today.day

    occs = frappe.get_all(
        "Customer Occasion",
        filters={
            "business": campaign.business,
            "occasion_type": campaign.occasion_type,
            "active": 1,
        },
        fields=["name", "customer", "business", "occasion_type", "occasion_date", "partner_name"],
    )
    eligible = []
    seen = set()
    for occ in occs:
        # Only today's occasions (year-independent month+day match).
        occ_date = occ.occasion_date
        if occ_date and (occ_date.month, occ_date.day) != (month, day):
            continue
        if occ.customer in seen:
            continue
        seen.add(occ.customer)
        customer = frappe.get_doc("Customer Contact", occ.customer)
        if not _has_consent(customer):
            continue
        if not repeat_daily and _already_sent_this_year(customer.name, campaign.occasion_type, today.year):
            continue
        eligible.append({
            "name": customer.name,
            "customer_name": customer.customer_name,
            "whatsapp_number": customer.whatsapp_number or customer.mobile_number,
            "mobile_number": customer.mobile_number,
        })
    return eligible


def preview_occasion_campaign(campaign):
    """Return eligible count + sample preview for the Manual confirm dialog."""
    eligible = get_eligible_customers(campaign)
    sample = eligible[0] if eligible else None
    preview = _render_occasion_message(campaign, sample) if sample else ""
    return {
        "eligible_count": len(eligible),
        "recipients": eligible,
        "preview": preview,
        "occasion_type": campaign.occasion_type,
    }


def send_occasion_campaign(campaign_name, commit=False, confirm=False):
    """Enqueue an Occasion Campaign (Automatic or Manual).

    For Manual mode, `confirm` MUST be True (explicit button click +
    confirmation). For Automatic mode, confirm is ignored (scheduler calls
    directly). NEVER sends without confirmation in Manual mode.
    """
    campaign = frappe.get_doc("Occasion Campaign", campaign_name)
    if campaign.sending_mode == "Manual" and not confirm:
        frappe.throw(
            _("Manual sending requires explicit confirmation. Please click 'Send WhatsApp Messages' and confirm."),
            frappe.ValidationError,
        )

    eligible = get_eligible_customers(campaign, repeat_daily=campaign.repeat_daily)
    if not eligible:
        frappe.db.set_value("Occasion Campaign", campaign.name, {
            "eligible_count": 0,
            "sent_count": 0,
            "campaign_status": "Scheduled" if campaign.repeat_daily else "Completed",
            "last_run_at": now_datetime(),
        })
        if campaign.repeat_daily:
            # No eligibles today — reschedule to tomorrow and keep trying.
            next_run = add_days(campaign.scheduled_datetime or now_datetime(), 1)
            frappe.db.set_value("Occasion Campaign", campaign.name, {
                "scheduled_datetime": next_run,
            })
        if commit:
            frappe.db.commit()
        return {"enqueued": 0, "eligible": 0}

    # Create a Campaign Log for this run.
    log = frappe.new_doc("Campaign Log")
    log.campaign_name = campaign.campaign_name
    log.reference_doctype = "Occasion Campaign"
    log.reference_name = campaign.name
    log.business = campaign.business
    log.run_type = campaign.sending_mode
    log.started_at = now_datetime()
    log.total_eligible = len(eligible)
    log.status = "Running"
    log.flags.ignore_permissions = True
    log.insert()

    enqueued = 0
    enqueued_ids = []
    for entry in eligible:
        try:
            coupon = _generate_coupon_for(campaign, entry)
            body = _render_occasion_message(campaign, entry, coupon_code=coupon)
            mq_name = enqueue_message(
                business=campaign.business,
                customer=entry["name"],
                message_type=campaign.occasion_type,
                sending_mode=campaign.sending_mode,
                scheduled_datetime=now_datetime(),
                message_content=body,
                whatsapp_template=campaign.whatsapp_template,
                occasion_campaign=campaign.name,
                campaign_log=log.name,
                offer=campaign.occasion_offer,
                coupon_code=coupon,
                commit=commit,
            )
            # Manual mode creates the row as Pending (enqueue_message only
            # auto-dispatches Automatic). With confirm=True the user has already
            # confirmed, so dispatch the Pending rows now.
            if campaign.sending_mode == "Manual" and confirm:
                enqueued_ids.append(mq_name)
            enqueued += 1
        except Exception as e:
            frappe.log_error(str(e), "Occasion campaign enqueue failed for {0}".format(entry["name"]))

    if enqueued_ids:
        from whatsapp_marketing.services.message_processor import enqueue_messages
        enqueued_ids = [mid for mid in enqueued_ids if frappe.db.exists("Message Queue", mid)]
        if enqueued_ids:
            try:
                # Ensure the Pending rows are committed so the background worker
                # can see them when it picks up the dispatch jobs.
                frappe.db.commit()
                enqueue_messages(enqueued_ids)
            except Exception as e:
                frappe.log_error(str(e), "Manual occasion campaign dispatch failed for {0}".format(campaign.name))

    frappe.db.set_value("Occasion Campaign", campaign.name, {
        "eligible_count": len(eligible),
        "sent_count": enqueued,
        "campaign_status": "Completed" if enqueued else "Failed",
        "last_run_at": now_datetime(),
    })
    frappe.db.set_value("Campaign Log", log.name, {
        "total_sent": enqueued,
        "finished_at": now_datetime(),
        "status": "Completed",
    })

    # Recurring campaign: after firing, reschedule for tomorrow (same time) and
    # keep it Scheduled so the scheduler fires it again tomorrow. A repeat_daily
    # campaign stays alive until it is manually stopped (status Cancelled).
    if campaign.repeat_daily and enqueued:
        next_run = add_days(campaign.scheduled_datetime or now_datetime(), 1)
        frappe.db.set_value("Occasion Campaign", campaign.name, {
            "scheduled_datetime": next_run,
            "campaign_status": "Scheduled",
        })

    if commit:
        frappe.db.commit()
    return {"enqueued": enqueued, "eligible": len(eligible), "campaign_log": log.name}


def _render_occasion_message(campaign, entry, coupon_code=None):
    """Render the occasion message (template body or default), personalized."""
    if campaign.whatsapp_template:
        tpl = frappe.get_doc("WhatsApp Template", campaign.whatsapp_template)
        body = tpl.message_body or ""
    else:
        body = (
            f"Happy {campaign.occasion_type}, {{customer_name}}! "
            f"Thank you for being with us. Enjoy a special offer from {{business}}."
        )
    if not entry:
        return body
    import re
    offer = None
    if campaign.occasion_offer:
        offer = frappe.get_doc("Occasion Offer", campaign.occasion_offer)
    biz = frappe.get_doc("Business Profile", campaign.business)
    mapping = {
        "customer_name": entry["customer_name"],
        "partner_name": "",
        "mobile_number": entry["mobile_number"],
        "business": biz.business_name or campaign.business,
        "business_name": biz.business_name or campaign.business,
        "message_type": campaign.occasion_type,
        "coupon_code": coupon_code or "",
    }
    if offer:
        mapping["discount_percentage"] = offer.discount_value
        mapping["discount_value"] = offer.discount_value
        mapping["expiry_date"] = add_days(getdate(nowdate()), cint(offer.validity_days or 7))
    # Match BOTH {{key}} and {key} (single-brace is used by the default body,
    # double-brace by template bodies). The alternation prefers the double-brace
    # so a template using {{...}} is substituted correctly.
    for m in re.finditer(r"\{\{\s*(\w+)\s*\}\}|\{\s*(\w+)\s*\}", body):
        key = m.group(1) or m.group(2)
        body = body.replace(m.group(0), str(mapping.get(key, "")))
    return body


def _generate_coupon_for(campaign, entry):
    """Generate a unique coupon for this customer+offer, if an offer is set."""
    if not campaign.occasion_offer:
        return None
    from whatsapp_marketing.services.coupon_generator import generate_coupon
    try:
        coupon = generate_coupon(
            campaign.business,
            entry["name"],
            offer=campaign.occasion_offer,
            occasion_campaign=campaign.name,
            occasion_type=campaign.occasion_type,
        )
        return coupon
    except Exception as e:
        frappe.log_error(str(e), "Coupon generation failed for {0}".format(entry["name"]))
        return None


def run_scheduled_occasion_campaigns():
    """Scheduler: fire Automatic Occasion Campaigns whose scheduled_datetime <= now.

    Only Automatic mode (scheduled or immediate). Manual campaigns are NEVER
    auto-fired. Returns count fired.
    """
    now = now_datetime()
    campaigns = frappe.get_all(
        "Occasion Campaign",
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
            send_occasion_campaign(c.name)
            fired += 1
        except Exception as e:
            frappe.log_error(str(e), "Scheduled occasion campaign failed: {0}".format(c.name))
    return fired


def _has_consent(customer):
    if not customer.whatsapp_marketing_consent:
        return False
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


def _already_sent_this_year(customer, occasion_type, year):
    """Per-year dedup: any message for this customer+occasion in `year` blocks resend.

    Only counts messages that were ACTUALLY sent (Sent/Delivered/Read). A
    Pending/Queued/Failed/Cancelled row (e.g. a stuck manual send) must NOT
    block a legitimate resend — otherwise a never-delivered message prevents
    the customer from ever receiving the wish.
    """
    return bool(
        frappe.get_all(
            "Message Queue",
            filters={
                "customer": customer,
                "message_type": occasion_type,
                "status": ["in", ["Sent", "Delivered", "Read"]],
                "scheduled_datetime": ["between", [f"{year}-01-01", f"{year}-12-31"]],
            },
            fields=["name"],
            limit=1,
        )
    )
