import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.estimation.costing import cost_breakdown

PARTS = (
	("material", "Materials", "unit_material"), ("fabrication", "Fabrication", "unit_fabrication"), ("labour", "Labour", "unit_labour"),
	("installation", "Installation", "unit_installation"), ("transport", "Transport", "unit_transport"), ("contingency", "Contingency", "unit_contingency"),
	("overhead", "Overhead", "unit_overhead"), ("margin", "Margin", "unit_margin"),
)


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("estimate"):
		frappe.throw(_("Choose an estimate"))
	doc = frappe.get_doc("NXG Estimate", filters.estimate)
	doc.check_permission("read")
	columns = [
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Data", "width": 120},
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 90},
		{"label": _("Location"), "fieldname": "location", "fieldtype": "Data", "width": 150},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Int", "width": 60},
		{"label": _("Area (m2)"), "fieldname": "area_sqm", "fieldtype": "Float", "precision": 3, "width": 90},
	]
	for key, label, _unit in PARTS:
		columns.append({"label": _(label), "fieldname": key, "fieldtype": "Currency", "options": "currency", "width": 110})
	columns += [
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Total Selling"), "fieldname": "total_selling", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60},
	]
	rows = []
	for i in sorted(doc.items, key=lambda r: (r.section or "", r.opening_ref or "")):
		row = {"section": i.section, "opening_ref": i.opening_ref, "location": i.location, "quantity": i.quantity, "area_sqm": flt(i.area_sqm) * i.quantity,
			   "total_cost": flt(i.total_cost), "total_selling": flt(i.total_selling), "currency": doc.currency}
		for key, _label, unit in PARTS:
			row[key] = flt(i.get(unit)) * i.quantity
		rows.append(row)
	total = {"section": _("Total"), "quantity": doc.total_units, "area_sqm": sum(r["area_sqm"] for r in rows), "currency": doc.currency,
			 "total_cost": flt(doc.total_cost), "total_selling": flt(doc.total_selling)}
	for key, _label, unit in PARTS:
		total[key] = flt(doc.get("total_" + key if key != "margin" else "total_margin"))
	rows.append(total)
	split = cost_breakdown(doc.as_dict())
	chart = {"data": {"labels": [p["category"] for p in split], "datasets": [{"name": _("Selling price"), "values": [p["amount"] for p in split]}]}, "type": "bar"}
	return columns, rows, None, chart, None
