"""Link fields added to thinkNXG ERP documents (Custom Fields, never a change to thinkNXG ERP itself).

Same-named fields on Quotation / Sales Order and their item tables are copied by thinkNXG ERP's own
Quotation -> Sales Order mapping, so the opening and its approved configuration travel to the order.
"""

LINKS = {
	"Quotation": [("nxg_quotation", "NXG Quotation", "NXG Quotation"), ("nxg_enquiry", "NXG Enquiry", "NXG Enquiry")],
	"Sales Order": [("nxg_quotation", "NXG Quotation", "NXG Quotation"), ("nxg_enquiry", "NXG Enquiry", "NXG Enquiry")],
	"Material Request": [("nxg_requirement", "NXG Requirement", "NXG Material Requirement"), ("nxg_boq", "NXG BOQ", "NXG Project BOQ")],
	"Material Request Item": [("nxg_boq_item", "NXG BOQ Item", None, "Data")],
	"Stock Entry": [("nxg_production_order", "NXG Production Order", "NXG Production Order")],
	"Sales Invoice": [("nxg_service_request", "NXG Service Request", "NXG Service Request")],
	"Quotation Item": [("nxg_project_opening", "NXG Opening", "NXG Project Opening"), ("nxg_configuration", "NXG Configuration", "NXG Product Configuration")],
	"Sales Order Item": [("nxg_project_opening", "NXG Opening", "NXG Project Opening"), ("nxg_configuration", "NXG Configuration", "NXG Product Configuration")],
}


_PROCUREMENT_LINKS = [("nxg_requirement", "NXG Requirement", "NXG Material Requirement"), ("nxg_boq", "NXG BOQ", "NXG Project BOQ")]
for _dt in ("Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"):
	LINKS[_dt] = list(_PROCUREMENT_LINKS)
for _dt in ("Quotation", "Sales Order"):
	LINKS[_dt] = LINKS[_dt] + [("nxg_estimate", "NXG Estimate", "NXG Estimate")]
LINKS["Work Order"] = [("nxg_production_order", "NXG Production Order", "NXG Production Order"),
					   ("nxg_project_opening", "NXG Opening", "NXG Project Opening"), ("nxg_configuration", "NXG Configuration", "NXG Product Configuration")]
# links a person fills in (every other link is set by the system and read only)
EDITABLE = {("Work Order", "nxg_production_order")}


def custom_field_spec():
	return {
		doctype: [
			{"fieldname": name, "label": label, "fieldtype": rest[0] if rest else "Link", "read_only": 0 if (doctype, name) in EDITABLE else 1, "no_copy": 0, "insert_after": "append", "print_hide": 1,
			 **({"options": options} if options else {})}
			for name, label, options, *rest in rows
		]
		for doctype, rows in LINKS.items()
	}


def create_aluworks_custom_fields():
	import frappe

	if not frappe.db.exists("DocType", "Quotation") or not frappe.db.exists("DocType", "Sales Order"):
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(custom_field_spec())
