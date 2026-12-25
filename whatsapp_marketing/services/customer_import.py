# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

"""Customer bulk import (Excel/CSV) with per-business duplicate prevention.

Supported columns (headers, case-insensitive):
  customer_name*, mobile_number*, whatsapp_number, email_address, date_of_birth,
  wedding_anniversary_date, partner_name, customer_category, customer_group,
  address, whatsapp_marketing_consent, customer_status
  (* = required)

Returns a summary dict {total, created, updated, skipped, errors:[...]}.
"""

import frappe
from frappe import _
from frappe.utils import cint, getdate


# Allowed header names -> field names
FIELD_MAP = {
    "customer_name": "customer_name",
    "customer name": "customer_name",
    "mobile_number": "mobile_number",
    "mobile number": "mobile_number",
    "mobile": "mobile_number",
    "whatsapp_number": "whatsapp_number",
    "whatsapp number": "whatsapp_number",
    "whatsapp": "whatsapp_number",
    "email_address": "email_address",
    "email": "email_address",
    "date_of_birth": "date_of_birth",
    "dob": "date_of_birth",
    "date of birth": "date_of_birth",
    "wedding_anniversary_date": "wedding_anniversary_date",
    "anniversary": "wedding_anniversary_date",
    "wedding anniversary": "wedding_anniversary_date",
    "partner_name": "partner_name",
    "partner name": "partner_name",
    "customer_category": "customer_category",
    "category": "customer_category",
    "customer_group": "customer_group",
    "group": "customer_group",
    "address": "address",
    "whatsapp_marketing_consent": "whatsapp_marketing_consent",
    "consent": "whatsapp_marketing_consent",
    "customer_status": "customer_status",
    "status": "customer_status",
}

DATE_FIELDS = {"date_of_birth", "wedding_anniversary_date"}


def import_customers(rows, business, consent_source="CSV Import", ignore_errors=False):
    """Import a list of dict rows into Customer Contact for `business`.

    rows: list of dicts (header -> value). Returns summary.
    """
    summary = {"total": len(rows), "created": 0, "updated": 0, "skipped": 0, "errors": []}
    for idx, row in enumerate(rows, start=1):
        try:
            result = _import_one(row, business, consent_source)
            summary[result] += 1
        except Exception as e:
            summary["errors"].append({"row": idx, "error": str(e)})
            if not ignore_errors:
                raise
    return summary


def _import_one(row, business, consent_source):
    data = _normalize_row(row, business)
    existing = frappe.db.get_value(
        "Customer Contact",
        {"business": business, "mobile_number": data["mobile_number"]},
        "name",
    )
    if existing:
        doc = frappe.get_doc("Customer Contact", existing)
        for k, v in data.items():
            if k not in ("customer_name", "business"):
                doc.set(k, v)
        doc.flags.importing = True
        doc.save(ignore_permissions=True)
        return "updated"

    doc = frappe.new_doc("Customer Contact")
    for k, v in data.items():
        doc.set(k, v)
    doc.flags.importing = True
    doc.insert(ignore_permissions=True)
    return "created"


def _normalize_row(row, business):
    data = {}
    for raw_key, raw_val in row.items():
        if raw_key is None:
            continue
        key = FIELD_MAP.get(str(raw_key).strip().lower())
        if not key:
            continue
        val = raw_val
        if val is None:
            continue
        if isinstance(val, str):
            val = val.strip()
            if not val:
                continue
        if key in DATE_FIELDS and val:
            try:
                val = getdate(val)
            except Exception:
                raise frappe.ValidationError(_("Invalid date '{0}' for {1}").format(val, key))
        if key == "whatsapp_marketing_consent":
            if isinstance(val, str):
                val = cint(val.lower() in ("1", "true", "yes", "y", "on"))
            data[key] = bool(val)
            continue
        data[key] = val

    if not data.get("customer_name"):
        raise frappe.ValidationError(_("customer_name is required"))
    if not data.get("mobile_number"):
        raise frappe.ValidationError(_("mobile_number is required"))
    data["business"] = business
    if not data.get("whatsapp_number"):
        data["whatsapp_number"] = data["mobile_number"]
    return data
