"""thinkNXG ERP documents and reports that belong to each Aluworks module.

One entry per module: a list of (group label, [(label, link type, target)]). A native target appears in exactly one module,
so a user finds it in one place in the sidebar and in the workspace (tests/test_native_navigation.py checks this and that every
target exists in the installed thinkNXG ERP). Aluworks has no separate Inventory or Accounts module: inventory documents sit
with Procurement and Production, and accounting documents with Aluworks Tax.
"""
D, R = "DocType", "Report"

NATIVE = {
	"Aluworks Foundation": [
		("Projects", [("Project", D, "Project"), ("Task", D, "Task"), ("Timesheet", D, "Timesheet"), ("Company", D, "Company"), ("Cost Center", D, "Cost Center")]),
	],
	"Aluworks CRM": [
		("Customers", [("Customer", D, "Customer"), ("Contact", D, "Contact"), ("Address", D, "Address")]),
	],
	"Aluworks Product Engineering": [
		("Items and Prices", [("Item", D, "Item"), ("Item Group", D, "Item Group"), ("Brand", D, "Brand"), ("UOM", D, "UOM"),
							  ("Price List", D, "Price List"), ("Item Price", D, "Item Price")]),
	],
	"Aluworks Quotation": [
		("Selling", [("Sales Order", D, "Sales Order"), ("Terms and Conditions", D, "Terms and Conditions"),
					 ("Payment Terms Template", D, "Payment Terms Template"), ("Quotation Lost Reason", D, "Quotation Lost Reason")]),
		("Selling Reports", [("Sales Order Analysis", R, "Sales Order Analysis"), ("Pending SO Items For Purchase Request", R, "Pending SO Items For Purchase Request")]),
	],
	"Aluworks Procurement": [
		("Purchasing", [("Supplier", D, "Supplier"), ("Material Request", D, "Material Request"), ("Request for Quotation", D, "Request for Quotation"),
						("Supplier Quotation", D, "Supplier Quotation"), ("Purchase Order", D, "Purchase Order"), ("Purchase Receipt", D, "Purchase Receipt"),
						("Purchase Invoice", D, "Purchase Invoice")]),
		("Inventory", [("Warehouse", D, "Warehouse"), ("Stock Entry", D, "Stock Entry"), ("Stock Reconciliation", D, "Stock Reconciliation"),
					   ("Stock Reservation Entry", D, "Stock Reservation Entry"), ("Serial No", D, "Serial No"), ("Batch", D, "Batch")]),
		("Purchasing and Stock Reports", [("Purchase Order Analysis", R, "Purchase Order Analysis"), ("Requested Items to Order and Receive", R, "Requested Items to Order and Receive"),
										  ("Procurement Tracker", R, "Procurement Tracker"), ("Supplier Quotation Comparison", R, "Supplier Quotation Comparison"),
										  ("Stock Balance", R, "Stock Balance"), ("Stock Ledger", R, "Stock Ledger"), ("Stock Projected Qty", R, "Stock Projected Qty")]),
	],
	"Aluworks Production": [
		("Manufacturing", [("BOM", D, "BOM")]),
	],
	"Aluworks Quality": [
		("Quality Documents", [("Non Conformance", D, "Non Conformance")]),
	],
	"Aluworks Delivery": [
		("Delivery", [("Pick List", D, "Pick List"), ("Shipment", D, "Shipment"), ("Delivery Trip", D, "Delivery Trip")]),
	],
	"Aluworks Service": [
		("After Sales", [("Maintenance Visit", D, "Maintenance Visit"), ("Maintenance Schedule", D, "Maintenance Schedule")]),
	],
	"Aluworks Tax": [
		("Accounts", [("Sales Invoice", D, "Sales Invoice"), ("Payment Entry", D, "Payment Entry"), ("Journal Entry", D, "Journal Entry"),
					  ("Account", D, "Account")]),
		("Taxes", [("Sales Taxes and Charges Template", D, "Sales Taxes and Charges Template"), ("Purchase Taxes and Charges Template", D, "Purchase Taxes and Charges Template"),
				   ("Item Tax Template", D, "Item Tax Template"), ("Tax Category", D, "Tax Category"), ("Tax Rule", D, "Tax Rule")]),
		("Accounts Reports", [("General Ledger", R, "General Ledger"), ("Trial Balance", R, "Trial Balance"), ("Accounts Receivable", R, "Accounts Receivable"),
							  ("Accounts Payable", R, "Accounts Payable"), ("Profit and Loss Statement", R, "Profit and Loss Statement"), ("Balance Sheet", R, "Balance Sheet")]),
	],
		# Aluworks Survey, Configurator and Estimation use only Aluworks documents.
}

# One primary document per business function. Where Aluworks has its own document for a function, the thinkNXG ERP document of the
# same function is NOT offered as a second menu entry. It stays reachable from the Aluworks document's Connections panel and from
# every link to it, and it is still listed here (hidden in the sidebar, never in the workspace) so the desk keeps the user inside
# Aluworks when one is opened: a sidebar item flagged as the entity's default module is what holds the shell.
#   Quotation			-> NXG Quotation		  Delivery Note -> NXG Dispatch Note	 Lead, Opportunity, Prospect -> NXG Enquiry
#   Quality Inspection   -> NXG QC Inspection	  Work Order, Job Card, Production Plan, Workstation, Operation, Routing -> NXG Production Order
#   Warranty Claim, Issue -> NXG Warranty / NXG Service Request
HIDDEN = {
	"Aluworks CRM": [("Lead", D, "Lead"), ("Opportunity", D, "Opportunity"), ("Prospect", D, "Prospect")],
	"Aluworks Quotation": [("Quotation", D, "Quotation")],
	"Aluworks Production": [("Work Order", D, "Work Order"), ("Job Card", D, "Job Card"), ("Production Plan", D, "Production Plan"),
							("Workstation", D, "Workstation"), ("Operation", D, "Operation"), ("Routing", D, "Routing")],
	"Aluworks Quality": [("Quality Inspection", D, "Quality Inspection"), ("Quality Inspection Template", D, "Quality Inspection Template")],
	"Aluworks Delivery": [("Delivery Note", D, "Delivery Note")],
	"Aluworks Service": [("Warranty Claim", D, "Warranty Claim"), ("Issue", D, "Issue")],
	# linked from Aluworks documents, no menu entry of their own
	"Aluworks Foundation": [("Currency", D, "Currency")],
}


def hidden_targets():
	return [(m, t) for m, rows in HIDDEN.items() for t in rows]


def targets():
	return [(m, g, t) for m, groups in NATIVE.items() for g, rows in groups for t in rows]


# Workspace shortcuts to the thinkNXG ERP documents used most (labels differ from the Aluworks shortcuts so no label repeats)
SHORTCUTS = [
	("Material Requests", "Material Request"), ("Requests for Quotation", "Request for Quotation"), ("Supplier Quotations", "Supplier Quotation"),
	("Purchase Orders", "Purchase Order"), ("Purchase Receipts", "Purchase Receipt"), ("Purchase Invoices", "Purchase Invoice"),
	("Sales Orders", "Sales Order"), ("Sales Invoices", "Sales Invoice"), ("Stock Entries", "Stock Entry"),
]
