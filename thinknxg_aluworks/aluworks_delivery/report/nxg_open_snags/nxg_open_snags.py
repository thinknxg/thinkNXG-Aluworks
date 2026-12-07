import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	s = frappe.qb.DocType("NXG Snag")
	j = frappe.qb.DocType("NXG Installation Job")
	q = (
		frappe.qb.from_(s).join(j).on(s.installation_job == j.name)
		.select(s.name.as_("snag"), s.installation_job, s.sales_order, j.customer_name, j.project_name, s.opening_ref, s.severity, s.status, s.description, s.reported_on)
		.orderby(s.reported_on)
	)
	if filters.get("only_open"):
		q = q.where(s.status != "Closed")
	for key in ("company",):
		if filters.get(key):
			q = q.where(j[key] == filters[key])
	for key in ("sales_order", "severity", "status"):
		if filters.get(key):
			q = q.where(s[key] == filters[key])
	columns = [
		{"label": _("Snag"), "fieldname": "snag", "fieldtype": "Link", "options": "NXG Snag", "width": 110},
		{"label": _("Job"), "fieldname": "installation_job", "fieldtype": "Link", "options": "NXG Installation Job", "width": 110},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 140},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 140},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Severity"), "fieldname": "severity", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 80},
		{"label": _("Defect"), "fieldname": "description", "fieldtype": "Data", "width": 280},
		{"label": _("Reported"), "fieldname": "reported_on", "fieldtype": "Datetime", "width": 140},
	]
	return columns, q.run(as_dict=True), None, None, None
