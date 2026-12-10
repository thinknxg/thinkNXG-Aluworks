"""Give the components of existing configurations the title of their configuration (new in 1.8.0)."""

import frappe


def execute():
    for name, title in frappe.get_all("NXG Product Configuration", fields=["name", "title"], as_list=True, limit_page_length=0):
        frappe.db.sql(
            "update `tabNXG Configuration Component` set configuration_title = %s where parent = %s and parenttype = 'NXG Product Configuration'",
            (title, name),
        )
