# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT l.business AS `Business:Link/Business Profile:130`, l.campaign_name AS `Campaign:Data:200`, l.run_type AS `Mode:Select:90`, l.started_at AS `Started:Datetime:150`, l.total_eligible AS `Eligible:Int:80`, l.total_sent AS `Sent:Int:80`, l.total_delivered AS `Delivered:Int:90`, l.total_failed AS `Failed:Int:80`, l.status AS `Status:Select:90` FROM `tabCampaign Log` l WHERE l.docstatus<2 ORDER BY l.started_at DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Campaign:Data:200", "label": "Campaign", "fieldtype": "Data", "width": 200},
        {"fieldname": "Mode:Select:90", "label": "Mode", "fieldtype": "Select", "width": 90},
        {"fieldname": "Started:Datetime:150", "label": "Started", "fieldtype": "Datetime", "width": 150},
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
