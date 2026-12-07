import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	o = frappe.qb.DocType("NXG Production Order")
	c = frappe.qb.DocType("NXG Production Opening")
	q = (
		frappe.qb.from_(c).join(o).on(c.parent == o.name)
		.select(o.name.as_("production_order"), o.sales_order, o.customer_name, o.project_name, o.status, o.due_date,
				c.opening_ref, c.location, c.quantity, c.stage, c.stage_on)
		.where(c.parenttype == "NXG Production Order")
		.where(o.status != "Cancelled")
		.orderby(o.due_date).orderby(o.name).orderby(c.idx)
	)
	for key in ("company", "sales_order", "status"):
		if filters.get(key):
			q = q.where(o[key] == filters[key])
	if filters.get("stage"):
		q = q.where(c.stage == filters["stage"])
	if filters.get("only_open"):
		q = q.where(o.status != "Completed")
	columns = [
		{"label": _("Production Order"), "fieldname": "production_order", "fieldtype": "Link", "options": "NXG Production Order", "width": 130},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 150},
		{"label": _("Due"), "fieldname": "due_date", "fieldtype": "Date", "width": 95},
		{"label": _("Order Status"), "fieldname": "status", "fieldtype": "Data", "width": 100},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 90},
		{"label": _("Location"), "fieldname": "location", "fieldtype": "Data", "width": 130},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Int", "width": 60},
		{"label": _("Stage"), "fieldname": "stage", "fieldtype": "Data", "width": 100},
		{"label": _("Stage Since"), "fieldname": "stage_on", "fieldtype": "Datetime", "width": 150},
	]
	return columns, q.run(as_dict=True), None, None, None
