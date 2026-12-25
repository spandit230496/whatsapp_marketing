# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT c.business AS `Business:Link/Business Profile:120`, COUNT(*) AS `Total Customers:Int:120`, SUM(c.whatsapp_marketing_consent) AS `Opted In:Int:120`, SUM(c.whatsapp_marketing_consent=0) AS `Opted Out:Int:120` FROM `tabCustomer Contact` c WHERE c.docstatus<2 GROUP BY c.business"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:120", "label": "Business", "fieldtype": "Link/Business Profile", "width": 120},
        {"fieldname": "Total Customers:Int:120", "label": "Total Customers", "fieldtype": "Int", "width": 120},
        {"fieldname": "Opted In:Int:120", "label": "Opted In", "fieldtype": "Int", "width": 120},
        {"fieldname": "Opted Out:Int:120", "label": "Opted Out", "fieldtype": "Int", "width": 120}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
