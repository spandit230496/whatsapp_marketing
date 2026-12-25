# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document


class AuditLog(Document):
    """Audit trail of sensitive operations (campaign sends, coupon actions, consent changes).

    Written by services/security.log_audit on a best-effort basis. Never blocks
    the main flow if logging fails.
    """
    pass
