# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT business AS `Business:Link/Business Profile:150`, COUNT(*) AS `Total:Int:80`, SUM(status IN ('Sent','Delivered','Read')) AS `Sent:Int:80`, SUM(status='Delivered') AS `Delivered:Int:80`, SUM(status='Read') AS `Read:Int:80`, SUM(status='Failed') AS `Failed:Int:80`, SUM(status='Pending') AS `Pending:Int:80` FROM `tabMessage Queue` WHERE docstatus<2 GROUP BY business"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:150", "label": "Business", "fieldtype": "Link/Business Profile", "width": 150},
        {"fieldname": "Total:Int:80", "label": "Total", "fieldtype": "Int", "width": 80},
        {"fieldname": "Sent:Int:80", "label": "Sent", "fieldtype": "Int", "width": 80},
        {"fieldname": "Delivered:Int:80", "label": "Delivered", "fieldtype": "Int", "width": 80},
        {"fieldname": "Read:Int:80", "label": "Read", "fieldtype": "Int", "width": 80},
        {"fieldname": "Failed:Int:80", "label": "Failed", "fieldtype": "Int", "width": 80},
        {"fieldname": "Pending:Int:80", "label": "Pending", "fieldtype": "Int", "width": 80}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
