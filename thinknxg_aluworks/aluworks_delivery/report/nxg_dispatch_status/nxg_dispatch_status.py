import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	o = frappe.qb.DocType("NXG Production Order")
	p = frappe.qb.DocType("NXG Production Opening")
	q = (
		frappe.qb.from_(p).join(o).on(p.parent == o.name)
		.select(o.sales_order, o.customer_name, o.project_name, o.name.as_("production_order"), p.project_opening, p.opening_ref, p.location,
				p.quantity.as_("ordered"), p.stage)
		.where(p.parenttype == "NXG Production Order").where(o.status != "Cancelled")
		.orderby(o.sales_order).orderby(p.idx)
	)
	for key in ("company", "sales_order"):
		if filters.get(key):
			q = q.where(o[key] == filters[key])
	rows = q.run(as_dict=True)
	sent = {}
	n = frappe.qb.DocType("NXG Dispatch Note")
	l = frappe.qb.DocType("NXG Dispatch Line")
	for r in frappe.qb.from_(l).join(n).on(l.parent == n.name).select(n.sales_order, l.project_opening, n.status, l.quantity).where(n.status.isin(["Dispatched", "Delivered"])).run(as_dict=True):
		k = (r.sales_order, r.project_opening)
		sent.setdefault(k, {"Dispatched": 0, "Delivered": 0})
		sent[k][r.status] += r.quantity or 0
	out = []
	for r in rows:
		s = sent.get((r.sales_order, r.project_opening), {"Dispatched": 0, "Delivered": 0})
		r["dispatched"] = s["Dispatched"] + s["Delivered"]
		r["delivered"] = s["Delivered"]
		r["to_send"] = max((r.ordered or 0) - r["dispatched"], 0)
		if filters.get("only_open") and not r["to_send"]:
			continue
		out.append(r)
	columns = [
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 150},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 90},
		{"label": _("Location"), "fieldname": "location", "fieldtype": "Data", "width": 130},
		{"label": _("Production Stage"), "fieldname": "stage", "fieldtype": "Data", "width": 110},
		{"label": _("Ordered"), "fieldname": "ordered", "fieldtype": "Int", "width": 80},
		{"label": _("Dispatched"), "fieldname": "dispatched", "fieldtype": "Int", "width": 90},
		{"label": _("Delivered"), "fieldname": "delivered", "fieldtype": "Int", "width": 80},
		{"label": _("Still to Send"), "fieldname": "to_send", "fieldtype": "Int", "width": 90},
	]
	return columns, out, None, None, None
