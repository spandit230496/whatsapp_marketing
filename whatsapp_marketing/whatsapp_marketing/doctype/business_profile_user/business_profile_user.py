# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class BusinessProfileUser(Document):
    """Child table: users granted access to a Business (tenant).

    `user` is a Frappe User; `role` is one of Business Admin / Manager / Viewer.
    This is the assignment table that powers the isolation in services/permissions.py.
    """
    pass
