# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class BusinessProfile(Document):
    """Tenant root — a business that runs WhatsApp marketing.

    Every customer, campaign, template, offer, coupon, and message belongs to
    exactly one Business Profile (strict business-level data isolation).
    """

    def validate(self):
        self._validate_whatsapp_phone()

    def _validate_whatsapp_phone(self):
        if self.whatsapp_business_phone and not self.whatsapp_business_phone.startswith("+"):
            frappe.throw(
                "WhatsApp Business Phone Number must be in international format with + "
                "(e.g. +919876543210).",
                frappe.ValidationError,
            )
