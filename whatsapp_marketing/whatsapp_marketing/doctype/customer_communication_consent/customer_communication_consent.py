# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class CustomerCommunicationConsent(Document):
    """Audit trail of a customer's WhatsApp marketing consent (opt-in/out).

    Every consent change writes a new row with source + timestamp. Opted-out
    customers are suppressed by the occasion/campaign engines.
    """

    def validate(self):
        if self.consent_date is None:
            self.consent_date = frappe.utils.now_datetime()
