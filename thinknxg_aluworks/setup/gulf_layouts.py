"""Creates the layout templates for the Gulf Extrusions systems:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_layouts.load

A template that already exists is left as it is, so your edits are never overwritten. Returns what was created.
"""

import frappe

from thinknxg_aluworks.setup.gulf_layouts_data import LAYOUTS, description, panels


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "skipped": 0}
	for layout in LAYOUTS:
		name, category, cols, rows, frame, mullion = layout[:6]
		if frappe.db.exists("NXG Layout Template", name):
			result["skipped"] += 1
			continue
		frappe.get_doc({
			"doctype": "NXG Layout Template", "template_name": name, "product_category": category, "applicable_technology": "Aluminium",
			"columns": cols, "rows": rows, "frame_face_mm": frame, "mullion_face_mm": mullion, "panels": panels(layout),
			"description": description(layout),
		}).insert(ignore_permissions=True)
		result["created"] += 1
	frappe.db.commit()
	return result
