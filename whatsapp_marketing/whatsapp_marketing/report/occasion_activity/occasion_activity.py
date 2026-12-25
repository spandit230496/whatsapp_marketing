# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT business AS `Business:Link/Business Profile:130`, message_type AS `Occasion:Select:120`, COUNT(*) AS `Messages:Int:90`, SUM(status IN ('Sent','Delivered','Read')) AS `Delivered/Sent:Int:110`, DATE(scheduled_datetime) AS `Sent Date:Date:110` FROM `tabMessage Queue` WHERE message_type IN ('Birthday','Wedding Anniversary') AND docstatus<2 GROUP BY business, message_type, DATE(scheduled_datetime) ORDER BY `Sent Date` DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Occasion:Select:120", "label": "Occasion", "fieldtype": "Select", "width": 120},
        {"fieldname": "Messages:Int:90", "label": "Messages", "fieldtype": "Int", "width": 90},
        {"fieldname": "Delivered/Sent:Int:110", "label": "Delivered/Sent", "fieldtype": "Int", "width": 110},
        {"fieldname": "Sent Date:Date:110", "label": "Sent Date", "fieldtype": "Date", "width": 110}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
