import frappe
from frappe import _

from thinknxg_aluworks.api.estimation import compare_versions


def execute(filters=None):
	filters = frappe._dict(filters or {})
	if not (filters.get("old") and filters.get("new")):
		frappe.throw(_("Choose the two versions to compare"))
	res = compare_versions(filters.old, filters.new)
	cur = frappe.db.get_value("NXG Estimate", filters.new, "currency")
	columns = [
		{"label": _("Ref"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 90},
		{"label": _("Change"), "fieldname": "status", "fieldtype": "Data", "width": 85},
		{"label": _("Old Qty"), "fieldname": "old_quantity", "fieldtype": "Float", "width": 80},
		{"label": _("New Qty"), "fieldname": "new_quantity", "fieldtype": "Float", "width": 80},
		{"label": _("Old Selling / Unit"), "fieldname": "old_unit_selling", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("New Selling / Unit"), "fieldname": "new_unit_selling", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Old Total Selling"), "fieldname": "old_total_selling", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("New Total Selling"), "fieldname": "new_total_selling", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Difference (Selling)"), "fieldname": "diff_total_selling", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Difference (Cost)"), "fieldname": "diff_total_cost", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60},
	]
	rows = [{**r, "currency": cur} for r in res["rows"]]
	t = res["totals"]
	rows.append({"opening_ref": _("Estimate total"), "old_total_selling": t["total_selling"]["old"], "new_total_selling": t["total_selling"]["new"],
				 "diff_total_selling": t["total_selling"]["diff"], "diff_total_cost": t["total_cost"]["diff"], "currency": cur})
	message = _("Version {0} ({1}) compared with version {2} ({3}). Cost sheet: {4} then {5}.").format(
		res["old"]["version"], res["old"]["status"], res["new"]["version"], res["new"]["status"], res["old"]["cost_sheet"], res["new"]["cost_sheet"])
	if res["new"].get("reason"):
		message += " " + _("Reason for the new version: {0}").format(frappe.utils.escape_html(res["new"]["reason"]))
	return columns, rows, message, None, None
