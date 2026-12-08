import frappe
from frappe import _
from frappe.utils import flt

MATERIAL = ("Profile", "Finish", "Glass", "Hardware", "Accessory", "Other")
CONVERSION = ("Fabrication", "Labour", "Installation", "Transport")


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("estimate"):
		frappe.throw(_("Choose an estimate"))
	doc = frappe.get_doc("NXG Estimate", filters.estimate)
	doc.check_permission("read")
	group = filters.get("group") or "All"
	kinds = MATERIAL if group == "Materials" else CONVERSION if group == "Labour and Conversion" else MATERIAL + CONVERSION
	columns = [
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Data", "width": 110},
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Kind"), "fieldname": "line_kind", "fieldtype": "Data", "width": 95},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 280},
		{"label": _("Unit"), "fieldname": "unit_basis", "fieldtype": "Data", "width": 60},
		{"label": _("Qty / Unit"), "fieldname": "quantity", "fieldtype": "Float", "precision": 3, "width": 90},
		{"label": _("Rate"), "fieldname": "rate", "fieldtype": "Currency", "options": "currency", "width": 100},
		{"label": _("Amount / Unit"), "fieldname": "unit_amount", "fieldtype": "Currency", "options": "currency", "width": 115},
		{"label": _("Openings"), "fieldname": "opening_quantity", "fieldtype": "Int", "width": 80},
		{"label": _("Total"), "fieldname": "total_amount", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Priced"), "fieldname": "priced", "fieldtype": "Check", "width": 60},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60},
	]
	rows = []
	for c in doc.item_costs:
		if c.line_kind not in kinds or (filters.get("opening") and c.project_opening != filters.opening):
			continue
		rows.append({**{k: c.get(k) for k in ("section", "opening_ref", "line_kind", "description", "unit_basis", "quantity", "rate", "unit_amount",
											  "opening_quantity", "total_amount", "priced")}, "currency": doc.currency})
	rows.append({"section": _("Total"), "total_amount": sum(flt(r["total_amount"]) for r in rows), "currency": doc.currency})
	return columns, rows, None, None, None
