import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	f = {}
	for key in ("company", "project", "boq", "status", "project_revision"):
		if filters.get(key):
			f[key] = filters[key]
	if filters.get("from_date"):
		f["creation"] = [">=", filters.from_date]
	rows = frappe.get_all("NXG BOQ Revision Request", filters=f, order_by="boq, revision_no", fields=[
		"name", "boq", "project", "project_revision", "revision_no", "status", "previous_total", "revised_total", "net_variation", "variation_percent",
		"positive_variation", "negative_variation", "added_count", "modified_count", "removed_count", "budget_revision", "approved_by", "approved_on"])
	columns = [
		{"fieldname": "name", "label": _("Revision Request"), "fieldtype": "Link", "options": "NXG BOQ Revision Request", "width": 150},
		{"fieldname": "boq", "label": _("BOQ"), "fieldtype": "Link", "options": "NXG Project BOQ", "width": 130},
		{"fieldname": "project", "label": _("Project"), "fieldtype": "Link", "options": "Project", "width": 120},
		{"fieldname": "project_revision", "label": _("Project Revision"), "fieldtype": "Link", "options": "NXG Project Revision", "width": 120},
		{"fieldname": "revision_no", "label": _("Rev"), "fieldtype": "Int", "width": 50},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 110},
		{"fieldname": "previous_total", "label": _("Previous Total"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "revised_total", "label": _("Revised Total"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "net_variation", "label": _("Net Variation"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "variation_percent", "label": _("Variation %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "positive_variation", "label": _("Increase"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "negative_variation", "label": _("Decrease"), "fieldtype": "Currency", "width": 110},
		{"fieldname": "added_count", "label": _("Added"), "fieldtype": "Int", "width": 70},
		{"fieldname": "modified_count", "label": _("Modified"), "fieldtype": "Int", "width": 80},
		{"fieldname": "removed_count", "label": _("Removed"), "fieldtype": "Int", "width": 80},
		{"fieldname": "budget_revision", "label": _("Budget Revision"), "fieldtype": "Link", "options": "NXG Budget Revision Request", "width": 140},
		{"fieldname": "approved_by", "label": _("Approved By"), "fieldtype": "Link", "options": "User", "width": 130},
		{"fieldname": "approved_on", "label": _("Approved On"), "fieldtype": "Datetime", "width": 140},
	]
	applied = [r for r in rows if r.status == "Applied"]
	summary = [
		{"label": _("Applied Revisions"), "value": len(applied), "datatype": "Int", "indicator": "Blue"},
		{"label": _("Net Variation Applied"), "value": round(sum(r.net_variation or 0 for r in applied), 2), "datatype": "Currency", "indicator": "Orange"},
		{"label": _("Waiting for the Budget"), "value": len([r for r in applied if not r.budget_revision]), "datatype": "Int", "indicator": "Red" if [r for r in applied if not r.budget_revision] else "Green"},
	]
	return columns, rows, None, None, summary
