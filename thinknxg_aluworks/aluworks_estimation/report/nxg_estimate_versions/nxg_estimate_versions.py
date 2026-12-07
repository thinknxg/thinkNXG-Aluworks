import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {}
	for key in ("enquiry", "company", "status"):
		if filters.get(key):
			conditions[key] = filters[key]
	rows = frappe.get_list(
		"NXG Estimate", filters=conditions, order_by="enquiry asc, version desc",
		fields=[
			"name", "enquiry", "customer_name", "project_name", "version", "status", "estimate_date", "cost_sheet", "cost_sheet_currency",
			"currency", "conversion_rate", "total_cost", "total_selling", "margin_of_selling_percent", "unpriced_count", "approved_by",
		],
		limit_page_length=0,
	)
	columns = [
		{"label": _("Estimate"), "fieldname": "name", "fieldtype": "Link", "options": "NXG Estimate", "width": 110},
		{"label": _("Enquiry"), "fieldname": "enquiry", "fieldtype": "Link", "options": "NXG Enquiry", "width": 110},
		{"label": _("Customer"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 150},
		{"label": _("Version"), "fieldname": "version", "fieldtype": "Int", "width": 70},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
		{"label": _("Date"), "fieldname": "estimate_date", "fieldtype": "Date", "width": 95},
		{"label": _("Cost Sheet"), "fieldname": "cost_sheet", "fieldtype": "Link", "options": "NXG Cost Sheet", "width": 100},
		{"label": _("Sheet Currency"), "fieldname": "cost_sheet_currency", "fieldtype": "Link", "options": "Currency", "width": 80},
		{"label": _("Rate"), "fieldname": "conversion_rate", "fieldtype": "Float", "precision": 6, "width": 90},
		{"label": _("Total Cost"), "fieldname": "total_cost", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Total Selling"), "fieldname": "total_selling", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Margin %"), "fieldname": "margin_of_selling_percent", "fieldtype": "Percent", "width": 80},
		{"label": _("Unpriced"), "fieldname": "unpriced_count", "fieldtype": "Int", "width": 80},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60},
		{"label": _("Approved By"), "fieldname": "approved_by", "fieldtype": "Link", "options": "User", "width": 130},
	]
	return columns, rows, None, None, None
