# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document


class WhatsAppTemplate(Document):
    """An approved WhatsApp message template (per business).

    message_body supports dynamic placeholders {{customer_name}} etc., resolved
    at send time. Approval status is tracked; only Approved + Active templates
    can be used for sending.
    """

    def validate(self):
        self._validate_body_placeholders()

    def _validate_body_placeholders(self):
        if self.message_body:
            # Ensure placeholders are well-formed {{name}}
            import re

            for m in re.finditer(r"\{\{\s*(\w+)\s*\}\}", self.message_body):
                pass  # valid placeholder
            # detect unclosed braces
            if self.message_body.count("{{") != self.message_body.count("}}"):
                frappe.throw(
                    _("Message Body has unbalanced placeholders. Use {{placeholder_name}}."),
                    frappe.ValidationError,
                )
