# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class OccasionOffer(Document):
    """A discount offer attached to an occasion (Birthday / Anniversary).

    Drives coupon generation (prefix + validity) and the message placeholders
    {{discount_percentage}} / {{coupon_code}} / {{expiry_date}}.
    """

    def validate(self):
        self._validate_discount()

    def _validate_discount(self):
        if self.discount_type == "Percentage" and flt(self.discount_value) > 100:
            frappe.throw(
                _("Percentage discount cannot exceed 100."),
                frappe.ValidationError,
            )
        if flt(self.discount_value) <= 0:
            frappe.throw(
                _("Discount Value must be greater than zero."),
                frappe.ValidationError,
            )
