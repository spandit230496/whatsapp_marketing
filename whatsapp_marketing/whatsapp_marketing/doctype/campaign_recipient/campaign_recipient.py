# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

from frappe.model.document import Document


class CampaignRecipient(Document):
    """An explicitly-selected recipient for a Marketing Campaign.

    Child table of Marketing Campaign. When a campaign has explicit
    recipients (this table), they override segmentation-based targeting:
    the campaign sends ONLY to the customers listed here.
    """
    pass
