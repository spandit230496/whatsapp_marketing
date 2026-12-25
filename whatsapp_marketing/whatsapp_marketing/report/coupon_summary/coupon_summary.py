# Copyright (c) 2026, Sandip Pandit
# License: MIT (see license.txt)

import frappe

QUERY = """SELECT business AS `Business:Link/Business Profile:130`, coupon_code AS `Coupon Code:Data:140`, occasion_type AS `Occasion:Select:120`, redemption_status AS `Status:Select:90`, issue_date AS `Issued:Date:110`, expiry_date AS `Expires:Date:110`, redeemed_date AS `Redeemed:Datetime:150` FROM `tabMarketing Coupon` WHERE docstatus<2 ORDER BY creation DESC"""


def execute(filters=None):
    data = frappe.db.sql(QUERY, as_dict=True)
    cols = [
        {"fieldname": "Business:Link/Business Profile:130", "label": "Business", "fieldtype": "Link/Business Profile", "width": 130},
        {"fieldname": "Coupon Code:Data:140", "label": "Coupon Code", "fieldtype": "Data", "width": 140},
        {"fieldname": "Occasion:Select:120", "label": "Occasion", "fieldtype": "Select", "width": 120},
        {"fieldname": "Status:Select:90", "label": "Status", "fieldtype": "Select", "width": 90},
        {"fieldname": "Issued:Date:110", "label": "Issued", "fieldtype": "Date", "width": 110},
        {"fieldname": "Expires:Date:110", "label": "Expires", "fieldtype": "Date", "width": 110},
        {"fieldname": "Redeemed:Datetime:150", "label": "Redeemed", "fieldtype": "Datetime", "width": 150}
    ]
    if not data:
        data = [{"no_data": "No records found"}]
        cols = [{"fieldname": "no_data", "label": "No Data", "fieldtype": "Data", "width": 140}]
    return cols, data
