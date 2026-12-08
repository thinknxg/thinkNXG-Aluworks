"""Give existing NXG Snag and NXG Stock Reservation rows a company, so thinkNXG ERP's Transaction Deletion Record can remove them with the company's other data."""

import frappe


def execute():
	for doctype, link in (("NXG Snag", "installation_job"), ("NXG Stock Reservation", "requirement")):
		parent = frappe.get_meta(doctype).get_field(link).options
		frappe.db.sql(
			f"UPDATE `tab{doctype}` c JOIN `tab{parent}` p ON p.name = c.`{link}` SET c.company = p.company WHERE IFNULL(c.company, '') = ''"
		)
