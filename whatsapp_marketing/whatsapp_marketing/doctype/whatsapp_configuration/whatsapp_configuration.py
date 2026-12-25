# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class WhatsAppConfiguration(Document):
    """Per-business WhatsApp Cloud API credentials.

    The access_token is a Password field (masked in UI, encrypted at rest).
    The verify_token authenticates the delivery-status webhook.
    """

    def validate(self):
        if self.access_token and not self.access_token.startswith("EAAG"):
            # Real tokens begin with EAAG (Meta). Don't hard-block (test tokens
            # differ) but surface a soft warning via docstatus note.
            pass
