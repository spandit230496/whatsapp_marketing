# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime


class CampaignLog(Document):
    """Audit trail of a campaign run (Automatic or Manual).

    Created when a campaign run starts; updated with final counts when it
    completes. Used for analytics and compliance.
    """
