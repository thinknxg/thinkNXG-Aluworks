"""Idempotent foundation master data: UOMs and Item Groups used by Aluworks stock items."""

ITEM_GROUPS = [
	"Aluminium Profiles",
	"uPVC Profiles",
	"Timber",
	"Glass",
	"Window and Door Hardware",
	"Accessories",
	"Consumables",
	"Finished Windows and Doors",
	"Scrap and Offcuts"
]

# UOM name -> must be whole number. "Bar" supports length-aware profile stock (Phase 6).
UOMS = {"Bar": 1}


def create_master_data():
	import frappe

	set_default_company()
	create_uoms()
	create_item_groups()


def set_default_company():
	import frappe

	if not frappe.db.exists("DocType", "NXG Aluworks Settings"):
		return
	settings = frappe.get_doc("NXG Aluworks Settings")
	if settings.default_company:
		return
	company = frappe.defaults.get_global_default("company") or frappe.db.get_single_value("Global Defaults", "default_company")
	if company:
		settings.default_company = company
		settings.save(ignore_permissions=True)


def create_uoms():
	import frappe

	if not frappe.db.exists("DocType", "UOM"):
		return
	for name, whole in UOMS.items():
		if not frappe.db.exists("UOM", name):
			frappe.get_doc({"doctype": "UOM", "uom_name": name, "must_be_whole_number": whole}).insert(ignore_permissions=True)


def create_item_groups():
	import frappe

	if not frappe.db.exists("DocType", "Item Group") or not frappe.db.exists("Item Group", "All Item Groups"):
		return
	for name in ITEM_GROUPS:
		if not frappe.db.exists("Item Group", name):
			frappe.get_doc(
				{"doctype": "Item Group", "item_group_name": name, "parent_item_group": "All Item Groups", "is_group": 0}
			).insert(ignore_permissions=True)
