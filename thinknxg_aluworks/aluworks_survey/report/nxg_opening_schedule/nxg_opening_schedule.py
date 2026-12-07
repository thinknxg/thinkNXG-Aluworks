import frappe
from frappe import _

from thinknxg_aluworks.utils.survey import floor_sort_key, floor_summary


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {"status": filters.status or "Active"}
	for key in ("enquiry", "company", "building", "floor"):
		if filters.get(key):
			conditions[key] = filters[key]
	rows = frappe.get_list(
		"NXG Project Opening",
		filters=conditions,
		fields=["name", "enquiry", "building", "floor", "room", "opening_ref", "product_category", "product_system",
				"product_series", "quantity", "width_mm", "height_mm", "area_sqm", "installation_type",
				"opening_direction", "frame_requirement", "revision"],
		limit_page_length=0,
	)
	rows.sort(key=lambda r: ((r.building or "").lower(), floor_sort_key(r.floor), (r.room or "").lower(), r.opening_ref or ""))
	for r in rows:
		r["total_area_sqm"] = round((r.area_sqm or 0) * (r.quantity or 0), 2)
	columns = [
		{"label": _("Opening"), "fieldname": "name", "fieldtype": "Link", "options": "NXG Project Opening", "width": 110},
		{"label": _("Enquiry"), "fieldname": "enquiry", "fieldtype": "Link", "options": "NXG Enquiry", "width": 130},
		{"label": _("Building"), "fieldname": "building", "fieldtype": "Data", "width": 90},
		{"label": _("Floor"), "fieldname": "floor", "fieldtype": "Data", "width": 80},
		{"label": _("Room"), "fieldname": "room", "fieldtype": "Data", "width": 100},
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Category"), "fieldname": "product_category", "fieldtype": "Data", "width": 100},
		{"label": _("System"), "fieldname": "product_system", "fieldtype": "Link", "options": "NXG Product System", "width": 140},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Int", "width": 60},
		{"label": _("Width (mm)"), "fieldname": "width_mm", "fieldtype": "Float", "precision": 1, "width": 100},
		{"label": _("Height (mm)"), "fieldname": "height_mm", "fieldtype": "Float", "precision": 1, "width": 100},
		{"label": _("Area each (m2)"), "fieldname": "area_sqm", "fieldtype": "Float", "precision": 3, "width": 110},
		{"label": _("Total Area (m2)"), "fieldname": "total_area_sqm", "fieldtype": "Float", "precision": 2, "width": 110},
		{"label": _("Installation"), "fieldname": "installation_type", "fieldtype": "Data", "width": 120},
		{"label": _("Direction"), "fieldname": "opening_direction", "fieldtype": "Data", "width": 110},
		{"label": _("Rev"), "fieldname": "revision", "fieldtype": "Int", "width": 50},
	]
	data = rows
	if filters.floor_wise:
		data = []
		for f in floor_summary(rows):
			data.append({"floor": _("Floor total: {0}").format(f["floor"]), "quantity": f["openings"], "total_area_sqm": f["area_sqm"]})
		# opening-wise rows first is the default view; floor-wise shows the summary only
	return columns, data
