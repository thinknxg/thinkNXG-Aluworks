import frappe
from frappe import _
from frappe.utils import flt

OPEN_BOQ = ["Approved", "Material Request Created", "Partially Procured", "Completed"]


def execute(filters=None):
	frappe.has_permission("NXG Project BOQ", "read", throw=True)
	filters = frappe._dict(filters or {})
	b = frappe.qb.DocType("NXG Project BOQ")
	i = frappe.qb.DocType("NXG BOQ Item")
	q = (
		frappe.qb.from_(i).join(b).on(i.parent == b.name)
		.select(b.name.as_("boq"), b.project, b.sales_order, b.status, i.item_code, i.item_name, i.uom, i.boq_qty, i.requested_qty, i.ordered_qty,
				i.received_qty, i.pending_qty, i.procurement_status, i.last_material_request, i.required_date, i.amount)
		.where(i.parenttype == "NXG Project BOQ")
		.orderby(b.name).orderby(i.idx)
	)
	if filters.get("status"):
		q = q.where(b.status == filters["status"])
	else:
		q = q.where(b.status.isin(OPEN_BOQ))
	for key in ("company", "project", "sales_order"):
		if filters.get(key):
			q = q.where(b[key] == filters[key])
	if filters.get("boq"):
		q = q.where(b.name == filters["boq"])
	if filters.get("item_code"):
		q = q.where(i.item_code == filters["item_code"])
	if filters.get("only_open"):
		q = q.where(i.procurement_status != "Received")
	rows = q.run(as_dict=True)
	for r in rows:
		r["outstanding_qty"] = max(flt(r.boq_qty) - flt(r.received_qty), 0)
	columns = [
		{"label": _("BOQ"), "fieldname": "boq", "fieldtype": "Link", "options": "NXG Project BOQ", "width": 130},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 130},
		{"label": _("BOQ Status"), "fieldname": "status", "fieldtype": "Data", "width": 130},
		{"label": _("Item"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 130},
		{"label": _("Item Name"), "fieldname": "item_name", "fieldtype": "Data", "width": 170},
		{"label": _("UOM"), "fieldname": "uom", "fieldtype": "Link", "options": "UOM", "width": 60},
		{"label": _("BOQ Qty"), "fieldname": "boq_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Requested"), "fieldname": "requested_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Ordered"), "fieldname": "ordered_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Received"), "fieldname": "received_qty", "fieldtype": "Float", "width": 90},
		{"label": _("To Request"), "fieldname": "pending_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Outstanding"), "fieldname": "outstanding_qty", "fieldtype": "Float", "width": 90},
		{"label": _("Procurement"), "fieldname": "procurement_status", "fieldtype": "Data", "width": 120},
		{"label": _("Required By"), "fieldname": "required_date", "fieldtype": "Date", "width": 95},
		{"label": _("Last Material Request"), "fieldname": "last_material_request", "fieldtype": "Link", "options": "Material Request", "width": 140},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 110},
	]
	summary = [
		{"label": _("Items"), "value": len(rows), "datatype": "Int"},
		{"label": _("Fully Received"), "value": sum(1 for r in rows if r.procurement_status == "Received"), "datatype": "Int", "indicator": "Green"},
		{"label": _("Not Yet Requested"), "value": sum(1 for r in rows if r.procurement_status == "Not Requested"), "datatype": "Int", "indicator": "Orange"},
	]
	return columns, rows, None, None, summary
