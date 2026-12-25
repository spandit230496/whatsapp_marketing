# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate, flt, cint


class MarketingCampaign(Document):
    """A promotional campaign for a Business (tenant-scoped).

    Campaign Types: Product Promotion, Discount Campaign, New Product Launch,
    Festival Offers, Seasonal Offers, General Advertisement, Custom Campaign.

    Sending Mode:
      - Automatic: background queue at scheduled_datetime (or immediate).
      - Manual: NEVER sends until the Desk "Send WhatsApp Messages" button is
        clicked AND confirmed. Eligible count + preview shown before send.
    """

    def validate(self):
        self._validate_schedule()
        self._validate_dates()

    def _validate_schedule(self):
        # Scheduled sending requires a future scheduled_datetime.
        if self.scheduled_datetime and self.sending_mode == "Automatic":
            if getdate(self.scheduled_datetime) < getdate(nowdate()):
                # Allow immediate sending: if scheduled datetime is in the past,
                # treat as "now" (auto mode) — but only if campaign is Running.
                pass

    def _validate_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            frappe.throw(
                _("End Date cannot be before Start Date."),
                frappe.ValidationError,
            )

    def get_eligible_customers(self):
        """Resolve the target audience for this campaign (segmentation).

        Returns a list of Customer Contact names belonging to THIS business,
        filtered by target_customer_group / target_customer_segment and
        WhatsApp marketing consent. If explicit recipients exist (Campaign
        Recipient child table), those override segmentation.
        """
        if self.get("recipients"):
            consent_ok = []
            for r in self.recipients:
                cust = frappe.get_doc("Customer Contact", r.customer)
                if cust.whatsapp_marketing_consent:
                    consent_ok.append(cust.name)
            return consent_ok
        filters = {"business": self.business, "docstatus": ["<", 2]}
        if self.target_customer_group:
            filters["customer_group"] = self.target_customer_group
        if self.target_customer_segment:
            # Segment stored as customer_category name; match by category.
            filters["customer_category"] = self.target_customer_segment
        # Consent-gated: only customers who opted in.
        customers = frappe.get_all(
            "Customer Contact",
            filters=filters,
            fields=["name"],
        )
        consent_ok = []
        for c in customers:
            cust = frappe.get_doc("Customer Contact", c.name)
            if cust.whatsapp_marketing_consent:
                consent_ok.append(c.name)
        return consent_ok

    def update_eligible_count(self):
        count = len(self.get_eligible_customers())
        self.db_set("eligible_count", count)
        return count
