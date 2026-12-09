import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Kind"), "fieldname": "material_kind", "fieldtype": "Data", "width": 90},
		{"label": _("Description"), "fieldname": "description", "fieldtype": "Data", "width": 260},
		{"label": _("NXG Colour Finish"), "fieldname": "colour_finish", "fieldtype": "Link", "options": "NXG Colour Finish", "width": 170},
		{"label": _("Finish Type"), "fieldname": "finish_type", "fieldtype": "Data", "width": 120},
		{"label": _("Finish Rate"), "fieldname": "finish_rate", "fieldtype": "Float", "precision": 4, "width": 100},
		{"label": _("Finish Rate Basis"), "fieldname": "finish_basis", "fieldtype": "Data", "width": 100},
		{"label": _("Finish Rate Source"), "fieldname": "finish_rate_source", "fieldtype": "Data", "width": 220},
		{"label": _("Unit"), "fieldname": "unit_basis", "fieldtype": "Data", "width": 60},
		{"label": _("Net Qty"), "fieldname": "net_quantity", "fieldtype": "Float", "precision": 3, "width": 100},
		{"label": _("Wastage %"), "fieldname": "wastage_percent", "fieldtype": "Percent", "width": 90},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Float", "precision": 3, "width": 100},
		{"label": _("Length incl. Wastage (m)"), "fieldname": "gross_length_m", "fieldtype": "Float", "precision": 3, "width": 130},
		{"label": _("Rate"), "fieldname": "rate", "fieldtype": "Float", "precision": 4, "width": 100},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Float", "precision": 3, "width": 120},
		{"label": _("Priced"), "fieldname": "priced", "fieldtype": "Check", "width": 70},
		{"label": _("Note"), "fieldname": "note", "fieldtype": "Data", "width": 300},
	]
	if not filters.estimate:
		return columns, []
	doc = frappe.get_doc("NXG Estimate", filters.estimate)
	doc.check_permission("read")
	data = [row.as_dict() for row in doc.materials]
	total = {"material_kind": _("Total"), "amount": sum(r["amount"] or 0 for r in data), "priced": 1 if all(r["priced"] for r in data) else 0}
	return columns, data + [total], None, None, None
