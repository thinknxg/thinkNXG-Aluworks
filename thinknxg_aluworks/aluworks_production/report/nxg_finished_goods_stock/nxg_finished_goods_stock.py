import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	filters = frappe._dict(filters or {})
	columns = [
		{"label": _("Production Order"), "fieldname": "production_order", "fieldtype": "Link", "options": "NXG Production Order", "width": 120},
		{"label": _("Sales Order"), "fieldname": "sales_order", "fieldtype": "Link", "options": "Sales Order", "width": 130},
		{"label": _("Opening"), "fieldname": "opening_ref", "fieldtype": "Data", "width": 80},
		{"label": _("Location"), "fieldname": "location", "fieldtype": "Data", "width": 140},
		{"label": _("Finished Item"), "fieldname": "item", "fieldtype": "Link", "options": "Item", "width": 190},
		{"label": _("Stock Entry"), "fieldname": "entry", "fieldtype": "Link", "options": "Stock Entry", "width": 130},
		{"label": _("Entry Status"), "fieldname": "entry_status", "fieldtype": "Data", "width": 90},
		{"label": _("Produced"), "fieldname": "produced", "fieldtype": "Float", "width": 80},
		{"label": _("Delivered"), "fieldname": "delivered", "fieldtype": "Float", "width": 80},
		{"label": _("In Stock"), "fieldname": "in_stock", "fieldtype": "Float", "width": 80},
		{"label": _("Unit Cost"), "fieldname": "rate", "fieldtype": "Currency", "width": 110},
		{"label": _("Stock Value"), "fieldname": "value", "fieldtype": "Currency", "width": 120},
		{"label": _("Warehouse"), "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 150},
	]
	orders = {"docstatus": ["<", 2]}
	for key in ("company", "sales_order"):
		if filters.get(key):
			orders[key] = filters[key]
	if filters.get("production_order"):
		orders["name"] = filters["production_order"]
	rows = []
	for order in frappe.get_all("NXG Production Order", filters=orders, fields=["name", "sales_order", "fg_warehouse"], order_by="creation desc", limit_page_length=0):
		for o in frappe.get_all("NXG Production Opening", filters={"parent": order.name, "parenttype": "NXG Production Order", "finished_item": ["is", "set"]},
								fields=["opening_ref", "location", "quantity", "finished_item", "finished_entry"], order_by="idx asc"):
			status = frappe.db.get_value("Stock Entry", o.finished_entry, "docstatus") if o.finished_entry else None
			produced = flt(o.quantity) if status == 1 else 0
			bin_ = frappe.db.get_value("Bin", {"item_code": o.finished_item, "warehouse": order.fg_warehouse}, ["actual_qty", "valuation_rate"], as_dict=True) or {}
			delivered = frappe.db.sql(
				"""select coalesce(sum(i.qty), 0) from `tabDelivery Note Item` i join `tabDelivery Note` d on d.name = i.parent
				   where i.item_code = %s and d.docstatus = 1 and d.is_return = 0""", o.finished_item)[0][0]
			rows.append({
				"production_order": order.name, "sales_order": order.sales_order, "opening_ref": o.opening_ref, "location": o.location, "item": o.finished_item,
				"entry": o.finished_entry, "entry_status": {0: _("Draft"), 1: _("Submitted"), 2: _("Cancelled")}.get(status, ""), "produced": produced,
				"delivered": flt(delivered), "in_stock": flt(bin_.get("actual_qty")), "rate": flt(bin_.get("valuation_rate")),
				"value": flt(bin_.get("actual_qty")) * flt(bin_.get("valuation_rate")), "warehouse": order.fg_warehouse,
			})
	return columns, rows
