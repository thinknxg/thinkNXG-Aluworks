"""Give estimates made before 1.1.0 their sections and a grand total, without recalculating or unlocking them.

Their figures stay exactly as they were: labour, transport and contingency did not exist, so they are 0, and the tax is 0 because the
estimate never carried one (the quotation adds VAT). Only the new columns are filled in.
"""

import frappe

from thinknxg_aluworks.estimation.costing import section_totals
from thinknxg_aluworks.patches.v1_0.reload_print_formats import execute as reload_print_formats


def execute():
	reload_print_formats()  # the estimate print format gained sections, labour, transport, contingency, tax and grand total
	for name in frappe.get_all("NXG Estimate", pluck="name"):
		doc = frappe.get_doc("NXG Estimate", name)
		rows = []
		for item in doc.items:
			building = frappe.db.get_value("NXG Project Opening", item.project_opening, "building") if item.project_opening else None
			section = (building or "").strip() or "General"
			frappe.db.set_value("NXG Estimate Opening", item.name, "section", section, update_modified=False)
			rows.append({**item.as_dict(), "section": section})
		if not doc.sections:
			for idx, row in enumerate(section_totals(rows), 1):
				child = doc.append("sections", row)
				child.name, child.idx = frappe.generate_hash(length=10), idx
				child.db_insert()
		if not doc.grand_total:
			frappe.db.set_value("NXG Estimate", name, "grand_total", doc.total_selling, update_modified=False)
