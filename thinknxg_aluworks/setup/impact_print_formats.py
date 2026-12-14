"""Make the Impact print formats the default ones."""
import frappe
from frappe.custom.doctype.property_setter.property_setter import make_property_setter


def set_impact_print_formats():
	for doctype, title in (("Quotation", "Quotation"), ("Sales Order", "Job Order"), ("Purchase Order", "Purchase Order")):
		name = "Impact " + title
		if not frappe.db.exists("Print Format", name):
			continue
		frappe.delete_doc("Print Format", "IMF " + title, force=True, ignore_permissions=True, ignore_missing=True)
		make_property_setter(doctype, None, "default_print_format", name, "Data", for_doctype=True)
