import frappe
from frappe import _
from frappe.utils import add_days, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	w = frappe.qb.DocType("NXG Warranty")
	q = (
		frappe.qb.from_(w)
		.select(w.name.as_("warranty"), w.sales_order, w.customer_name, w.project_name, w.opening_ref, w.status, w.start_date,
				w.frame_until, w.glass_until, w.hardware_until, w.finish_until, w.installation_until, w.last_cover_date)
		.orderby(w.last_cover_date)
	)
	if filters.get("company"):
		q = q.where(w.company == filters.company)
	if filters.get("status"):
		q = q.where(w.status == filters.status)
	if filters.get("within_days"):
		q = q.where(w.status == "Active").where(w.last_cover_date <= add_days(today(), int(filters.within_days)))
	columns = [
		{"label": _("Warranty"), "fieldname": "warranty", "fieldtype": "Link", "options": "NXG Warranty", "width": 110},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 140},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 80},
		{"label": _("Starts"), "fieldname": "start_date", "fieldtype": "Date", "width": 95},
		{"label": _("Frame Until"), "fieldname": "frame_until", "fieldtype": "Date", "width": 95},
		{"label": _("Glass Until"), "fieldname": "glass_until", "fieldtype": "Date", "width": 95},
		{"label": _("Hardware Until"), "fieldname": "hardware_until", "fieldtype": "Date", "width": 100},
		{"label": _("Finish Until"), "fieldname": "finish_until", "fieldtype": "Date", "width": 95},
		{"label": _("Installation Until"), "fieldname": "installation_until", "fieldtype": "Date", "width": 110},
		{"label": _("Cover Ends"), "fieldname": "last_cover_date", "fieldtype": "Date", "width": 95},
	]
	return columns, q.run(as_dict=True), None, None, None
