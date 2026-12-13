"""Fill the Opening Series on the openings and materials of existing estimates (new in 1.16.0).

Only the new display column is written; no quantity, rate or amount is touched, and submitted estimates stay as they were.
"""

import frappe


def execute():
    frappe.db.sql(
        """update `tabNXG Estimate Opening` i join `tabNXG Project Opening` o on o.name = i.project_opening
        set i.opening_series = o.opening_series where ifnull(i.opening_series, '') = '' and ifnull(o.opening_series, '') != ''"""
    )
    frappe.db.sql(
        """update `tabNXG Estimate Material` m join `tabNXG Estimate` e on e.name = m.parent
        join `tabNXG Project Opening` o on o.enquiry = e.enquiry and o.opening_ref = m.opening_ref and o.status = 'Active'
        set m.opening_series = o.opening_series
        where m.parenttype = 'NXG Estimate' and ifnull(m.opening_series, '') = '' and ifnull(o.opening_series, '') != ''"""
    )
