# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class CustomerOccasion(Document):
    """A customer's recurring occasion (Birthday / Wedding Anniversary / custom).

    The occasion engine reads active occasions to detect eligibility each day,
    applies per-year dedup, and records last_message_sent / last_campaign.
    """

    def validate(self):
        if self.occasion_date:
            # store as YYYY-MM-DD; keep it simple
            from frappe.utils import getdate

            self.occasion_date = getdate(self.occasion_date)
