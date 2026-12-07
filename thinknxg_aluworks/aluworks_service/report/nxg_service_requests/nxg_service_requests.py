import frappe
from frappe import _
from frappe.utils import date_diff, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	s = frappe.qb.DocType("NXG Service Request")
	q = (
		frappe.qb.from_(s)
		.select(s.name.as_("request"), s.sales_order, s.customer_name, s.opening_ref, s.component, s.priority, s.status, s.verdict, s.chargeable,
				s.charge_amount, s.reported_on, s.sales_invoice)
		.orderby(s.reported_on)
	)
	if filters.get("only_open"):
		q = q.where(s.status.notin(["Closed", "Cancelled"]))
	for key in ("company", "status", "priority", "verdict"):
		if filters.get(key):
			q = q.where(s[key] == filters[key])
	rows = q.run(as_dict=True)
	for r in rows:
		r["age_days"] = date_diff(today(), r.reported_on) if r.status not in ("Closed", "Cancelled") and r.reported_on else None
	columns = [
		{"label": _("Request"), "fieldname": "request", "fieldtype": "Link", "options": "NXG Service Request", "width": 110},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Part"), "fieldname": "component", "fieldtype": "Data", "width": 95},
		{"label": _("Priority"), "fieldname": "priority", "fieldtype": "Data", "width": 80},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
		{"label": _("Cover"), "fieldname": "verdict", "fieldtype": "Data", "width": 110},
		{"label": _("Chargeable"), "fieldname": "chargeable", "fieldtype": "Check", "width": 85},
		{"label": _("Amount"), "fieldname": "charge_amount", "fieldtype": "Currency", "width": 100},
		{"label": _("Reported"), "fieldname": "reported_on", "fieldtype": "Date", "width": 95},
		{"label": _("Age (days)"), "fieldname": "age_days", "fieldtype": "Int", "width": 85},
		{"label": _("Invoice"), "fieldname": "sales_invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 120},
	]
	return columns, rows, None, None, None
