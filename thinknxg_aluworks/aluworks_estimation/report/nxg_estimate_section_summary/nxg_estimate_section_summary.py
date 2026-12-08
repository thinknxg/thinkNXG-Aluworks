import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not filters.get("estimate"):
		frappe.throw(_("Choose an estimate"))
	doc = frappe.get_doc("NXG Estimate", filters.estimate)
	doc.check_permission("read")
	cols = (("total_material", "Materials"), ("total_fabrication", "Fabrication"), ("total_labour", "Labour"), ("total_installation", "Installation"),
			("total_transport", "Transport"), ("total_contingency", "Contingency"), ("total_overhead", "Overhead"), ("total_cost", "Total Cost"),
			("total_margin", "Margin"), ("total_selling", "Total Selling"))
	columns = [
		{"label": _("Section"), "fieldname": "section", "fieldtype": "Data", "width": 140},
		{"label": _("Openings"), "fieldname": "openings", "fieldtype": "Int", "width": 80},
		{"label": _("Units"), "fieldname": "units", "fieldtype": "Int", "width": 70},
		{"label": _("Area (m2)"), "fieldname": "area_sqm", "fieldtype": "Float", "precision": 3, "width": 90},
	] + [{"label": _(label), "fieldname": key, "fieldtype": "Currency", "options": "currency", "width": 115} for key, label in cols] + [
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60}]
	rows = [{**{k: r.get(k) for k in ("section", "openings", "units", "area_sqm", *[c for c, _l in cols])}, "currency": doc.currency} for r in doc.sections]
	total = {"section": _("Estimate total"), "openings": doc.total_openings, "units": doc.total_units, "area_sqm": sum(flt(r.area_sqm) for r in doc.sections), "currency": doc.currency}
	for key, _label in cols:
		total[key] = flt(doc.get(key))
	rows.append(total)
	chart = {"data": {"labels": [r.section for r in doc.sections], "datasets": [{"name": _("Total Selling"), "values": [flt(r.total_selling) for r in doc.sections]}]}, "type": "bar"}
	return columns, rows, None, chart, None
