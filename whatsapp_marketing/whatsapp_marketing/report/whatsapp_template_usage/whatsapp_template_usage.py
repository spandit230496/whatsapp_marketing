# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT t.business AS `Business:Link/Business Profile:130`, t.template_name AS `Template:Data:180`, t.template_language AS `Language:Data:80`, t.template_category AS `Category:Select:110`, t.status AS `Status:Select:90` FROM `tabWhatsApp Template` t WHERE t.docstatus<2 ORDER BY t.modified DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Template:Data:180", "label": "Template", "fieldtype": "Data", "width": 180},
        {"fieldname": "Language:Data:80", "label": "Language", "fieldtype": "Data", "width": 80},
        {"fieldname": "Category:Select:110", "label": "Category", "fieldtype": "Select", "width": 110},
        {"fieldname": "Status:Select:90", "label": "Status", "fieldtype": "Select", "width": 90}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
