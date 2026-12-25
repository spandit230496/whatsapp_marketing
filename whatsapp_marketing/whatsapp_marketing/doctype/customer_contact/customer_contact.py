# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, nowdate, flt


class CustomerContact(Document):
    """Customer of a Business (tenant-scoped).

    Rules:
      - mobile_number must be unique WITHIN a business (no cross-business clash).
      - whatsapp_marketing_consent toggling writes a Customer Communication Consent
        audit record (opt-in / opt-out with source + timestamp).
      - date_of_birth / wedding_anniversary_date auto-create / update the
        Customer Occasion records (reusable occasion engine).
    """

    def validate(self):
        self._normalize_phones()
        self._validate_unique_mobile()
        if not self.is_new():
            self._prev_consent = frappe.db.get_value(
                "Customer Contact", self.name, "whatsapp_marketing_consent"
            )

    def on_update(self):
        # Runs after insert/update when self.name is a real, saved value.
        self._sync_consent_record()
        self._sync_occasions()

    def after_insert(self):
        # Initial consent audit on first insert (name is real here).
        if self.whatsapp_marketing_consent:
            self._log_consent_change()

    def _sync_consent_record(self):
        """Write an audit row on consent change for EXISTING docs."""
        # _prev_consent is set in validate() only for existing docs; fresh
        # inserts are handled by after_insert() and must not double-log.
        if not hasattr(self, "_prev_consent"):
            return
        prev = self._prev_consent
        if prev != self.whatsapp_marketing_consent:
            self._log_consent_change()

    def _normalize_phones(self):
        for f in ("mobile_number", "whatsapp_number"):
            v = self.get(f)
            if v:
                v = v.strip().replace(" ", "").replace("-", "")
                self.set(f, v)
        if not self.whatsapp_number:
            self.whatsapp_number = self.mobile_number

    def _validate_unique_mobile(self):
        if not self.mobile_number:
            return
        dup = frappe.db.sql(
            """SELECT name FROM `tabCustomer Contact`
               WHERE mobile_number = %s AND business = %s AND name != %s
               AND docstatus < 2""",
            (self.mobile_number, self.business, self.name or ""),
        )
        if dup:
            frappe.throw(
                _("A customer with mobile {0} already exists for business {1} ({2}).").format(
                    self.mobile_number, self.business, dup[0][0]
                ),
                frappe.ValidationError,
            )

    def _log_consent_change(self):
        consent = frappe.new_doc("Customer Communication Consent")
        consent.customer = self.name
        consent.business = self.business
        consent.consent_status = "Opted-In" if self.whatsapp_marketing_consent else "Opted-Out"
        consent.consent_source = "Manual"
        consent.consent_date = get_datetime()
        consent.flags.ignore_permissions = True
        consent.save()
        self.consent_date = get_datetime()

    def _sync_occasions(self):
        """Auto-create/update Customer Occasion for birthday + anniversary."""
        self._upsert_occasion("Birthday", self.date_of_birth)
        self._upsert_occasion("Wedding Anniversary", self.wedding_anniversary_date)

    def _upsert_occasion(self, occasion_type, occasion_date):
        if not occasion_date:
            return
        occ = frappe.db.get_value(
            "Customer Occasion",
            {"customer": self.name, "occasion_type": occasion_type, "business": self.business},
            "name",
        )
        if occ:
            frappe.db.set_value("Customer Occasion", occ, "occasion_date", occasion_date)
        else:
            o = frappe.new_doc("Customer Occasion")
            o.customer = self.name
            o.business = self.business
            o.occasion_type = occasion_type
            o.occasion_date = occasion_date
            o.partner_name = self.partner_name
            o.active = 1
            o.flags.ignore_permissions = True
            o.save()
