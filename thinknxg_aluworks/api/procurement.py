import frappe
from frappe import _

from thinknxg_aluworks.procurement import service


def _doc(requirement, ptype="write"):
	doc = frappe.get_doc("NXG Material Requirement", requirement)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_requirement(sales_order):
	"""The open requirement of a Sales Order (built from its approved estimate when it has none yet). Returns its name."""
	frappe.has_permission("NXG Material Requirement", "create", throw=True)
	existing = frappe.db.get_value("NXG Material Requirement", {"sales_order": sales_order, "status": ["in", ["Draft", "Planned"]]})
	if existing:
		return existing
	values = service.build(sales_order)
	doc = frappe.get_doc(dict(values, doctype="NXG Material Requirement"))
	doc.insert()
	return doc.name


@frappe.whitelist()
def plan_requirement(requirement):
	doc = _doc(requirement)
	doc.flags.ignore_permissions = True
	doc.plan_materials()
	return {"status": doc.status, "short_items": doc.short_items}


@frappe.whitelist()
def request_materials(requirement):
	doc = _doc(requirement)
	doc.flags.ignore_permissions = True
	return {"material_request": doc.request_materials()}


@frappe.whitelist()
def close_requirement(requirement, cancel=0):
	doc = _doc(requirement)
	doc.flags.ignore_permissions = True
	doc.close_requirement(bool(int(cancel)))
	return doc.status
