"""The estimate's default Transport per Opening is now the cost sheet's own Transport per Opening (1.25.2).

A value entered in the short-lived Default Transport per Opening (Estimate) column is moved over when the sheet has no Transport per Opening of its own."""

import frappe


def execute():
	if not frappe.db.has_column("NXG Cost Sheet Process Rate", "transport_per_quantity"):
		return
	frappe.db.sql(
		"update `tabNXG Cost Sheet Process Rate` set transport_per_opening = transport_per_quantity "
		"where ifnull(transport_per_opening, 0) = 0 and ifnull(transport_per_quantity, 0) > 0"
	)
