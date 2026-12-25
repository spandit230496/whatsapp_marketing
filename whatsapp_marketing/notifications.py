# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Desk notification config for the WhatsApp Marketing app.

Shows a Desk notification when messages fail, campaigns complete, or coupons
are redeemed — so business users get in-app feedback without polling.
"""

import frappe


def get_notification_config():
    """Return the notification config dict (hooks.notification_config)."""
    return {
        "forgotten": [],
        "forgotten_missing": [],
        "dependencies": [],
        "for_doctype": {
            "Message Queue": {"message_failed": "Message failed"},
            "Campaign Log": {"campaign_completed": "Campaign completed"},
            "Marketing Coupon": {"coupon_redeemed": "Coupon redeemed"},
        },
    }


def message_failed(mq):
    """Message Queue failed → notify the business users."""
    return {
        "message": f"Message {mq.name} failed: {mq.last_error}",
        "indicator": "red",
    }


def campaign_completed(log):
    """Campaign Log completed → notify business users."""
    return {
        "message": f"Campaign {log.campaign_name} completed: {log.total_sent} sent, {log.total_failed} failed",
        "indicator": "green",
    }


def coupon_redeemed(coupon):
    """Marketing Coupon redeemed → notify business users."""
    return {
        "message": f"Coupon {coupon.coupon_code} redeemed via {coupon.redeemed_via}",
        "indicator": "blue",
    }
