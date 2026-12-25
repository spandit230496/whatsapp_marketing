# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document


class OccasionCampaign(Document):
    """A birthday / wedding-anniversary automation instance.

    Automatic: daily scheduler dispatches eligible customers for this
    occasion type. Manual: Desk dashboard shows today's eligibles + button.
    """

    def validate(self):
        self._validate_offer_occasion()

    def _validate_offer_occasion(self):
        """The linked Occasion Offer must match this campaign's occasion type."""
        if self.occasion_offer:
            offer = frappe.get_doc("Occasion Offer", self.occasion_offer)
            if offer.business != self.business:
                frappe.throw(
                    _("Occasion Offer {0} belongs to a different business.").format(self.occasion_offer),
                    frappe.ValidationError,
                )
            if offer.occasion_type != self.occasion_type:
                frappe.throw(
                    _("Occasion Offer {0} is for '{1}', not '{2}'.").format(
                        self.occasion_offer, offer.occasion_type, self.occasion_type
                    ),
                    frappe.ValidationError,
                )
