# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class CustomerBusinessLink(Document):
    """Join table: a customer connected to a business.

    One customer may be linked to MANY businesses; each business row carries
    its own consent, category, group, and status. This powers the multi-business
    SaaS model where a single person shops at several partner businesses.
    """
    pass
