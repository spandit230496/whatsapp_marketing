# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT o.business AS `Business:Link/Business Profile:130`, o.campaign_name AS `Campaign:Data:200`, o.occasion_type AS `Occasion:Select:120`, o.sending_mode AS `Mode:Select:90`, o.eligible_count AS `Eligible:Int:80`, o.sent_count AS `Sent:Int:80`, o.delivered_count AS `Delivered:Int:90`, o.failed_count AS `Failed:Int:80`, o.campaign_status AS `Status:Select:90` FROM `tabOccasion Campaign` o WHERE o.docstatus<2 ORDER BY o.modified DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Campaign:Data:200", "label": "Campaign", "fieldtype": "Data", "width": 200},
        {"fieldname": "Occasion:Select:120", "label": "Occasion", "fieldtype": "Select", "width": 120},
        {"fieldname": "Mode:Select:90", "label": "Mode", "fieldtype": "Select", "width": 90},
        {"fieldname": "Eligible:Int:80", "label": "Eligible", "fieldtype": "Int", "width": 80},
        {"fieldname": "Sent:Int:80", "label": "Sent", "fieldtype": "Int", "width": 80},
        {"fieldname": "Delivered:Int:90", "label": "Delivered", "fieldtype": "Int", "width": 90},
        {"fieldname": "Failed:Int:80", "label": "Failed", "fieldtype": "Int", "width": 80},
        {"fieldname": "Status:Select:90", "label": "Status", "fieldtype": "Select", "width": 90}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
