import frappe
from frappe import _

from thinknxg_aluworks.calculators.status import label_for, pick_current
from thinknxg_aluworks.utils.survey import floor_sort_key


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {"status": "Active", "enquiry": filters.enquiry}
	if filters.company:
		conditions["company"] = filters.company
	openings = frappe.get_list(
		"NXG Project Opening", filters=conditions,
		fields=["name", "opening_ref", "building", "floor", "room", "product_category", "quantity", "width_mm", "height_mm"],
		limit_page_length=0,
	)
	names = [o.name for o in openings]
	configs = frappe.get_all(
		"NXG Product Configuration", filters={"project_opening": ["in", names or [""]]},
		fields=["name", "project_opening", "status", "version", "product_system", "product_series", "layout_template", "unresolved_count", "total_components"],
	) if names else []
	by_opening = {}
	for c in configs:
		by_opening.setdefault(c.project_opening, []).append(c)
	openings.sort(key=lambda o: ((o.building or "").lower(), floor_sort_key(o.floor), (o.room or "").lower(), o.opening_ref or ""))
	data = []
	for o in openings:
		cur = pick_current(by_opening.get(o.name, []))
		data.append({**o, "configuration": cur.name if cur else None, "config_status": label_for(cur),
					 "product_system": cur.product_system if cur else None, "product_series": cur.product_series if cur else None,
					 "layout_template": cur.layout_template if cur else None,
					 "unresolved_count": cur.unresolved_count if cur else None, "version": cur.version if cur else None})
	columns = [
		{"label": _("Opening"), "fieldname": "name", "fieldtype": "Link", "options": "NXG Project Opening", "width": 110},
		{"label": _("Floor"), "fieldname": "floor", "fieldtype": "Data", "width": 70},
		{"label": _("Room"), "fieldname": "room", "fieldtype": "Data", "width": 100},
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 70},
		{"label": _("Qty"), "fieldname": "quantity", "fieldtype": "Int", "width": 50},
		{"label": _("Width (mm)"), "fieldname": "width_mm", "fieldtype": "Float", "precision": 1, "width": 90},
		{"label": _("Height (mm)"), "fieldname": "height_mm", "fieldtype": "Float", "precision": 1, "width": 90},
		{"label": _("Configuration"), "fieldname": "configuration", "fieldtype": "Link", "options": "NXG Product Configuration", "width": 120},
		{"label": _("Version"), "fieldname": "version", "fieldtype": "Int", "width": 70},
		{"label": _("Status"), "fieldname": "config_status", "fieldtype": "Data", "width": 160},
		{"label": _("System"), "fieldname": "product_system", "fieldtype": "Link", "options": "NXG Product System", "width": 160},
		{"label": _("Layout"), "fieldname": "layout_template", "fieldtype": "Link", "options": "NXG Layout Template", "width": 150},
		{"label": _("Unresolved"), "fieldname": "unresolved_count", "fieldtype": "Int", "width": 90},
	]
	done = sum(1 for d in data if d["config_status"] == "Approved")
	summary = [{"value": len(data), "label": _("Active openings"), "datatype": "Int"}, {"value": done, "label": _("Approved"), "datatype": "Int"}]
	return columns, data, None, None, summary
