# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class OccasionOfferProduct(Document):
    """Child table: product (Item) an offer applies to."""
