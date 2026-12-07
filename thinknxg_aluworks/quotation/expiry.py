"""Daily job: issued quotations past their valid-till date become Expired."""

import frappe


def expire_quotations():
	names = frappe.get_all("NXG Quotation", filters={"status": "Issued", "valid_till": ["<", frappe.utils.today()]}, pluck="name")
	for name in names:
		frappe.db.set_value("NXG Quotation", name, "status", "Expired")
	return len(names)
