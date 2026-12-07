import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	p = frappe.qb.DocType("NXG Material Requirement")
	i = frappe.qb.DocType("NXG Requirement Item")
	q = (
		frappe.qb.from_(i).join(p).on(i.parent == p.name)
		.select(p.name.as_("requirement"), p.sales_order, p.project_name, p.status, p.required_by, i.item, i.item_name, i.uom, i.required_qty,
				i.reserved_qty, i.shortage_qty, i.requested_qty, i.incoming_qty, i.on_hand_qty, i.material_request)
		.where(i.parenttype == "NXG Material Requirement")
		.where(p.status.isin(["Draft", "Planned"]))
		.orderby(p.required_by).orderby(p.name).orderby(i.idx)
	)
	for key in ("company", "sales_order"):
		if filters.get(key):
			q = q.where(p[key] == filters[key])
	if filters.get("requirement"):
		q = q.where(p.name == filters["requirement"])
	if filters.get("item"):
		q = q.where(i.item == filters["item"])
	if filters.get("only_short"):
		q = q.where(i.shortage_qty > 0)
	rows = q.run(as_dict=True)
	for r in rows:
		r["still_to_request"] = max((r.shortage_qty or 0) - (r.requested_qty or 0), 0)
	columns = [
		{"label": _("Requirement"), "fieldname": "requirement", "fieldtype": "Link", "options": "NXG Material Requirement", "width": 120},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 140},
		{"label": _("Required By"), "fieldname": "required_by", "fieldtype": "Date", "width": 95},
		{"label": _("Item"), "fieldname": "item", "fieldtype": "Link", "options": "Item", "width": 130},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 170},
		{"label": _("UOM"), "fieldname": "uom", "fieldtype": "Link", "options": "UOM", "width": 70},
		{"label": _("Required"), "fieldname": "required_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Reserved"), "fieldname": "reserved_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Short"), "fieldname": "shortage_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Requested"), "fieldname": "requested_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Still to Request"), "fieldname": "still_to_request", "fieldtype": "Float", "width": 100},
		{"label": _("On Open POs"), "fieldname": "incoming_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Material Request"), "fieldname": "material_request", "fieldtype": "Link", "options": "Material Request", "width": 130},
	]
	return columns, rows, None, None, None
