"""Links a purchasing document (or work order) takes from the documents it was made from.

An RFQ, supplier quotation, purchase order, receipt or invoice is created with thinkNXG ERP's own "Create" buttons, which copy
the Material Request, Purchase Order and so on onto each item row. The header link to the Aluworks requirement and BOQ is
read from those documents, never typed, so it cannot disagree with them. When the items come from more than one BOQ or
requirement the header is left empty (the header holds one document); the item rows still show each source.
"""
FIELDS = ("nxg_boq", "nxg_requirement")

# document -> (item table, item field, document that field points at); the first source that has a value wins
SOURCES = {
	"Request for Quotation": [("items", "material_request", "Material Request")],
	"Supplier Quotation": [("items", "request_for_quotation", "Request for Quotation"), ("items", "material_request", "Material Request")],
	"Purchase Order": [("items", "supplier_quotation", "Supplier Quotation"), ("items", "material_request", "Material Request")],
	"Purchase Receipt": [("items", "purchase_order", "Purchase Order"), ("items", "material_request", "Material Request")],
	"Purchase Invoice": [("items", "purchase_receipt", "Purchase Receipt"), ("items", "purchase_order", "Purchase Order"), ("items", "material_request", "Material Request")],
}


def single_value(values):
	"""The one distinct non-empty value, or None when there are none or several."""
	seen = {v for v in values if v}
	return next(iter(seen)) if len(seen) == 1 else None


def inherit(doc, method=None):
	"""validate hook for the purchasing documents in SOURCES."""
	import frappe

	for field in FIELDS:
		if doc.get(field):
			continue
		for table, item_field, source in SOURCES.get(doc.doctype, []):
			names = {row.get(item_field) for row in doc.get(table) or [] if row.get(item_field)}
			if not names:
				continue
			value = single_value(frappe.db.get_value(source, name, field) for name in names)
			if value:
				doc.set(field, value)
				break


def estimate_of(doc, method=None):
	"""validate hook for Quotation and Sales Order: the estimate comes from the Aluworks quotation."""
	import frappe

	if doc.get("nxg_estimate") or not doc.get("nxg_quotation"):
		return
	doc.nxg_estimate = frappe.db.get_value("NXG Quotation", doc.nxg_quotation, "estimate")


def work_order_links(doc, method=None):
	"""validate hook for Work Order: the opening and configuration of the sales order row it builds."""
	import frappe

	if doc.get("nxg_configuration") and doc.get("nxg_project_opening"):
		return
	if doc.get("sales_order_item"):
		opening, configuration = frappe.db.get_value("Sales Order Item", doc.sales_order_item, ["nxg_project_opening", "nxg_configuration"]) or (None, None)
		doc.nxg_project_opening = doc.get("nxg_project_opening") or opening
		doc.nxg_configuration = doc.get("nxg_configuration") or configuration
