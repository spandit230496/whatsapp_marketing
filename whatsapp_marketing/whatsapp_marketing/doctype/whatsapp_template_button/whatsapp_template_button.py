# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class WhatsAppTemplateButton(Document):
    """Child table: a button on a WhatsApp Template (URL / Phone / Quick Reply / Call)."""
