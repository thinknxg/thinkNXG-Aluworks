"""Generic layout templates (no vendor data). Idempotent; created on install and migrate."""

LAYOUTS = [
	# name, category, columns, rows, frame, mullion, panel types row-major
	("1 Panel Fixed", "Window", 1, 1, 50, 0, ["Fixed"]),
	("1 Panel Casement Left", "Window", 1, 1, 50, 0, ["Casement Left"]),
	("1 Panel Casement Right", "Window", 1, 1, 50, 0, ["Casement Right"]),
	("1 Panel Tilt and Turn Right", "Window", 1, 1, 50, 0, ["Tilt and Turn Right"]),
	("2 Panel Sliding", "Window", 2, 1, 50, 0, ["Sliding Left", "Sliding Right"]),
	("3 Panel Sliding", "Window", 3, 1, 50, 0, ["Sliding Left", "Fixed", "Sliding Right"]),
	("2 Panel Casement", "Window", 2, 1, 50, 60, ["Casement Left", "Casement Right"]),
	("3 Panel Fixed and Casement", "Window", 3, 1, 50, 60, ["Casement Left", "Fixed", "Casement Right"]),
	("Fixed Top and Casement Bottom", "Window", 1, 2, 50, 60, ["Fixed", "Casement Left"]),
	("Single Door Leaf Left", "Door", 1, 1, 50, 0, ["Door Leaf Left"]),
	("Single Door Leaf Right", "Door", 1, 1, 50, 0, ["Door Leaf Right"]),
	("Double Door Leaf", "Door", 2, 1, 50, 0, ["Door Leaf Left", "Door Leaf Right"]),
	("2 Panel Sliding Door", "Door", 2, 1, 50, 0, ["Sliding Left", "Sliding Right"]),
]


def create_layout_templates():
	import frappe

	for name, category, cols, rows, frame, mull, types in LAYOUTS:
		if frappe.db.exists("NXG Layout Template", name):
			continue
		panels = [
			{"row_no": r, "col_no": c, "panel_type": types[(r - 1) * cols + c - 1]}
			for r in range(1, rows + 1)
			for c in range(1, cols + 1)
		]
		frappe.get_doc(
			{
				"doctype": "NXG Layout Template", "template_name": name, "product_category": category, "applicable_technology": "All",
				"columns": cols, "rows": rows, "frame_face_mm": frame, "mullion_face_mm": mull, "panels": panels,
			}
		).insert(ignore_permissions=True)
