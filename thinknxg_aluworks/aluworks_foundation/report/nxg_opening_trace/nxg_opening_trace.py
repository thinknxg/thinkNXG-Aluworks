import frappe
from frappe import _

from thinknxg_aluworks.traceability import rules, service


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not (filters.get("enquiry") or filters.get("sales_order")):
		frappe.throw(_("Choose an Enquiry or a Sales Order"))
	rows = []
	for opening in service.openings_for(filters.get("enquiry"), filters.get("sales_order")):
		t = service.trace(opening)
		f, steps = t["facts"], {s["key"]: s for s in t["steps"]}
		rows.append({
			"opening": opening, "opening_ref": t["opening_ref"], "enquiry": f.get("enquiry"), "configuration": steps["configuration"]["detail"],
			"quotation": f.get("quotation"), "sales_order": f.get("sales_order"), "stage": f.get("stage"),
			"fabrication_qc": f.get("fabrication_qc"), "final_qc": f.get("final_qc"), "delivery": steps["dispatch"]["detail"],
			"installation": f.get("install_status"), "warranty": f.get("warranty"), "waiting_at": t["waiting_at"], "progress": t["progress"],
		})
	columns = [
		{"label": _("Opening"), "fieldname": "opening", "fieldtype": "Link", "options": "NXG Project Opening", "width": 120},
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 70},
		{"label": _("Configuration"), "fieldname": "configuration", "fieldtype": "Data", "width": 100},
		{"label": _("Quotation"), "fieldname": "quotation", "fieldtype": "Link", "options": "NXG Quotation", "width": 120},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Production Stage"), "fieldname": "stage", "fieldtype": "Data", "width": 100},
		{"label": _("Fabrication QC"), "fieldname": "fabrication_qc", "fieldtype": "Data", "width": 100},
		{"label": _("Final QC"), "fieldname": "final_qc", "fieldtype": "Data", "width": 90},
		{"label": _("Delivery"), "fieldname": "delivery", "fieldtype": "Data", "width": 170},
		{"label": _("Installation"), "fieldname": "installation", "fieldtype": "Data", "width": 100},
		{"label": _("Warranty"), "fieldname": "warranty", "fieldtype": "Link", "options": "NXG Warranty", "width": 110},
		{"label": _("Waiting At"), "fieldname": "waiting_at", "fieldtype": "Data", "width": 170},
		{"label": _("Progress %"), "fieldname": "progress", "fieldtype": "Percent", "width": 90},
	]
	return columns, rows, None, None, None
