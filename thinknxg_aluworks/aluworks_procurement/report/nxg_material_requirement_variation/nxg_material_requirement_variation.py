import frappe
from frappe import _

from thinknxg_aluworks.boq import reconcile_rules as R
from thinknxg_aluworks.boq import reconcile_service as S


def get_boqs(filters):
	f = {"status": ["in", ["Approved", "Material Request Created", "Partially Procured", "Completed"]]}
	for key in ("company", "project"):
		if filters.get(key):
			f[key] = filters[key]
	if filters.get("boq"):
		f["name"] = filters["boq"]
	return frappe.get_all("NXG Project BOQ", filters=f, pluck="name", order_by="name")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	rows = []
	for boq in get_boqs(filters):
		rows += S.reconcile_boq(boq)
	if filters.get("status"):
		rows = [r for r in rows if r["status"] == filters.status]
	if filters.get("only_exceptions"):
		rows = [r for r in rows if r["status"] in R.EXCEPTIONS]
	rows.sort(key=lambda r: (R.ORDER.index(r["status"]), r["boq"], r["item_code"]))
	t = R.totals(rows)
	columns = [
		{"fieldname": "boq", "label": _("BOQ"), "fieldtype": "Link", "options": "NXG Project BOQ", "width": 130},
		{"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 120},
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Item", "width": 140},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "uom", "label": _("UOM"), "fieldtype": "Link", "options": "UOM", "width": 60},
		{"fieldname": "boq_qty", "label": _("Revised Qty"), "fieldtype": "Float", "width": 90},
		{"fieldname": "revision_change", "label": _("Revision Change"), "fieldtype": "Float", "width": 100},
		{"fieldname": "requested", "label": _("Requested"), "fieldtype": "Float", "width": 90},
		{"fieldname": "ordered", "label": _("Ordered"), "fieldtype": "Float", "width": 80},
		{"fieldname": "received", "label": _("Received"), "fieldtype": "Float", "width": 80},
		{"fieldname": "consumed", "label": _("Consumed"), "fieldtype": "Float", "width": 80},
		{"fieldname": "to_request", "label": _("To Request"), "fieldtype": "Float", "width": 90},
		{"fieldname": "over_requested", "label": _("Over Requested"), "fieldtype": "Float", "width": 100},
		{"fieldname": "over_ordered", "label": _("Over Ordered"), "fieldtype": "Float", "width": 100},
		{"fieldname": "surplus_received", "label": _("Surplus Received"), "fieldtype": "Float", "width": 110},
		{"fieldname": "remaining_to_receive", "label": _("Remaining to Receive"), "fieldtype": "Float", "width": 120},
		{"fieldname": "in_stock_unused", "label": _("Received, Not Consumed"), "fieldtype": "Float", "width": 130},
		{"fieldname": "rate", "label": _("Rate"), "fieldtype": "Currency", "width": 90},
		{"fieldname": "value_at_risk", "label": _("Value at Risk"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 150},
	]
	summary = [
		{"label": _("Rows Needing Attention"), "value": t["exceptions"], "datatype": "Int", "indicator": "Red" if t["exceptions"] else "Green"},
		{"label": _("Value at Risk"), "value": t["value_at_risk"], "datatype": "Currency", "indicator": "Red" if t["value_at_risk"] else "Green"},
	]
	return columns, rows, None, None, summary
