# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Scheduler entry points for the WhatsApp Marketing app.

`process_daily_occasions` is wired as a `daily` scheduler event and detects
customers whose Birthday / Wedding Anniversary falls on today, then dispatches
the occasion engine (consent check + per-year dedup + coupon + personalized
message) for each eligible business.

`process_scheduled_campaigns` fires Marketing Campaigns and Occasion Campaigns
whose scheduled_datetime has arrived (Automatic mode only). Manual campaigns
are NEVER auto-fired.
"""

import frappe
from frappe import _
from frappe.utils import now_datetime

from whatsapp_marketing.services.occasion_engine import run_daily_occasions


def process_daily_occasions():
    """Daily scheduler: detect today's birthdays/anniversaries and enqueue messages."""
    run_daily_occasions()


def process_scheduled_campaigns():
    """Scheduler: fire due Automatic campaigns (Marketing + Occasion)."""
    from whatsapp_marketing.services.campaign_service import run_scheduled_campaigns
    from whatsapp_marketing.services.occasion_campaign_service import run_scheduled_occasion_campaigns

    fired = 0
    try:
        fired += run_scheduled_campaigns()
    except Exception as e:
        frappe.log_error(str(e), "Scheduled Marketing Campaigns failed")
    try:
        fired += run_scheduled_occasion_campaigns()
    except Exception as e:
        frappe.log_error(str(e), "Scheduled Occasion Campaigns failed")
    return fired


def maintain_message_queue():
    """Scheduler: sweep stalled/stuck messages and requeue due Pending ones."""
    from whatsapp_marketing.services.queue_maintenance import sweep_stalled_messages

    return sweep_stalled_messages()
