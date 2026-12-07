import frappe
from frappe import _

from thinknxg_aluworks.utils.enquiry_rules import GROUP_FIELDS, conversion_table


def execute(filters=None):
	filters = frappe._dict(filters or {})
	group_by = filters.group_by or "Month"
	conditions = {}
	if filters.company:
		conditions["company"] = filters.company
	if filters.from_date and filters.to_date:
		conditions["enquiry_date"] = ["between", [filters.from_date, filters.to_date]]
	elif filters.from_date:
		conditions["enquiry_date"] = [">=", filters.from_date]
	elif filters.to_date:
		conditions["enquiry_date"] = ["<=", filters.to_date]
	rows = frappe.get_list(
		"NXG Enquiry",
		filters=conditions,
		fields=["name", "enquiry_date", "status", "sales_representative", "enquiry_source", "material_type",
				"project_type", "estimated_project_value"],
		limit_page_length=0,
	)
	data = conversion_table(rows, group_by)
	columns = [
		{"label": _(group_by), "fieldname": "group", "fieldtype": "Data", "width": 200},
		{"label": _("Enquiries"), "fieldname": "total", "fieldtype": "Int", "width": 100},
		{"label": _("Won"), "fieldname": "won", "fieldtype": "Int", "width": 80},
		{"label": _("Lost"), "fieldname": "lost", "fieldtype": "Int", "width": 80},
		{"label": _("In Progress"), "fieldname": "open", "fieldtype": "Int", "width": 100},
		{"label": _("Conversion %"), "fieldname": "conversion_pct", "fieldtype": "Percent", "width": 110},
		{"label": _("Win Rate % (Won of Decided)"), "fieldname": "win_rate_pct", "fieldtype": "Percent", "width": 160},
		{"label": _("Estimated Value"), "fieldname": "total_value", "fieldtype": "Float", "width": 130},
		{"label": _("Won Value"), "fieldname": "won_value", "fieldtype": "Float", "width": 130},
	]
	note = _("Values are in each enquiry's own company currency; filter by Company for a single currency.")
	return columns, data, note
