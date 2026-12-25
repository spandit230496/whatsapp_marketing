# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT c.business AS `Business:Link/Business Profile:130`, c.consent_status AS `Status:Select:100`, c.consent_source AS `Source:Select:100`, c.consent_date AS `Date:Datetime:150`, c.customer AS `Customer:Link/Customer Contact:150` FROM `tabCustomer Communication Consent` c WHERE c.docstatus<2 ORDER BY c.consent_date DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Status:Select:100", "label": "Status", "fieldtype": "Select", "width": 100},
        {"fieldname": "Source:Select:100", "label": "Source", "fieldtype": "Select", "width": 100},
        {"fieldname": "Date:Datetime:150", "label": "Date", "fieldtype": "Datetime", "width": 150},
        {"fieldname": "Customer:Link/Customer Contact:150", "label": "Customer", "fieldtype": "Link/Customer Contact", "width": 150}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
