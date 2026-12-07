import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions = {k: filters[k] for k in ("company", "status", "enquiry") if filters.get(k)}
	if filters.from_date:
		conditions["quotation_date"] = [">=", filters.from_date]
	if filters.to_date:
		conditions["quotation_date"] = ["between", [filters.from_date or "1900-01-01", filters.to_date]] if filters.from_date else ["<=", filters.to_date]
	rows = frappe.get_list(
		"NXG Quotation", filters=conditions, order_by="quotation_date desc, enquiry asc, version desc", limit_page_length=0,
		fields=[
			"name", "enquiry", "quotation_to", "customer_name", "project_name", "version", "status", "quotation_date", "valid_till", "currency", "total_list",
			"total_after_discount", "grand_total", "effective_discount_percent", "approval_required", "erp_quotation", "sales_order",
		],
	)
	columns = [
		{"label": _("Quotation"), "fieldname": "name", "fieldtype": "Link", "options": "NXG Quotation", "width": 110},
		{"label": _("Enquiry"), "fieldname": "enquiry", "fieldtype": "Link", "options": "NXG Enquiry", "width": 110},
		{"label": _("Quoted To"), "fieldname": "customer_name", "fieldtype": "Data", "width": 150},
		{"label": _("Party Type"), "fieldname": "quotation_to", "fieldtype": "Data", "width": 80},
		{"label": _("Project"), "fieldname": "project_name", "fieldtype": "Data", "width": 150},
		{"label": _("Version"), "fieldname": "version", "fieldtype": "Int", "width": 70},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Date"), "fieldname": "quotation_date", "fieldtype": "Date", "width": 95},
		{"label": _("Valid Till"), "fieldname": "valid_till", "fieldtype": "Date", "width": 95},
		{"label": _("List Total"), "fieldname": "total_list", "fieldtype": "Currency", "options": "currency", "width": 120},
		{"label": _("Total before Tax"), "fieldname": "total_after_discount", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Total incl. VAT"), "fieldname": "grand_total", "fieldtype": "Currency", "options": "currency", "width": 130},
		{"label": _("Discount %"), "fieldname": "effective_discount_percent", "fieldtype": "Percent", "width": 90},
		{"label": _("Needs Approval"), "fieldname": "approval_required", "fieldtype": "Check", "width": 90},
		{"label": _("thinkNXG ERP Quotation"), "fieldname": "erp_quotation", "fieldtype": "Link", "options": "Quotation", "width": 130},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 120},
		{"label": _("Currency"), "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "hidden": 1, "width": 60},
	]
	return columns, rows, None, None, None
