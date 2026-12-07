import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	e = frappe.qb.DocType("NXG EInvoice Record")
	q = (
		frappe.qb.from_(e)
		.select(e.name.as_("record"), e.sales_invoice, e.company, e.customer_name, e.scheme, e.status, e.problems, e.external_reference, e.handed_over_on)
		.orderby(e.creation, order=frappe.qb.desc)
	)
	for key in ("company", "status", "scheme"):
		if filters.get(key):
			q = q.where(e[key] == filters[key])
	columns = [
		{"label": _("Record"), "fieldname": "record", "fieldtype": "Link", "options": "NXG EInvoice Record", "width": 110},
		{"label": _("Sales Invoice"), "fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 140},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 140},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Scheme"), "fieldname": "scheme", "fieldtype": "Data", "width": 110},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
		{"label": _("What Is Missing"), "fieldname": "problems", "fieldtype": "Data", "width": 300},
		{"label": _("Reference"), "fieldname": "external_reference", "fieldtype": "Data", "width": 140},
		{"label": _("Handed Over"), "fieldname": "handed_over_on", "fieldtype": "Datetime", "width": 140},
	]
	return columns, q.run(as_dict=True), None, None, None
