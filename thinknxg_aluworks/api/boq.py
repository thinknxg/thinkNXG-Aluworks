import json

import frappe
from frappe import _

from thinknxg_aluworks.boq import service


def _doc(boq, ptype="write"):
	doc = frappe.get_doc("NXG Project BOQ", boq)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_boq(sales_order):
	"""The open Draft BOQ of a Sales Order, or a new one."""
	frappe.has_permission("NXG Project BOQ", "create", throw=True)
	existing = frappe.db.get_value("NXG Project BOQ", {"sales_order": sales_order, "status": ["in", ["Draft", "Pending Review"]]})
	if existing:
		return existing
	doc = frappe.get_doc({"doctype": "NXG Project BOQ", "sales_order": sales_order})
	doc.insert()
	return doc.name


@frappe.whitelist()
def create_boq_from_requirement(requirement):
	"""A BOQ for the Sales Order of a Material Requirement, with that requirement's shortage fetched into it."""
	frappe.has_permission("NXG Project BOQ", "create", throw=True)
	order = frappe.db.get_value("NXG Material Requirement", requirement, "sales_order")
	if not order:
		frappe.throw(_("Material Requirement {0} not found").format(requirement))
	name = create_boq(order)
	doc = _doc(name)
	doc.flags.ignore_permissions = True
	doc.fetch_requirements([requirement])
	return doc.name


@frappe.whitelist()
def requirement_candidates(boq):
	doc = _doc(boq, "read")
	return service.candidates(doc.sales_order, doc.name)


@frappe.whitelist()
def fetch_requirements(boq, requirements):
	doc = _doc(boq)
	doc.flags.ignore_permissions = True
	return doc.fetch_requirements(json.loads(requirements) if isinstance(requirements, str) else requirements)


@frappe.whitelist()
def refresh_preview(boq):
	return service.refresh_preview(_doc(boq, "read"))


@frappe.whitelist()
def apply_refresh(boq, keys):
	doc = _doc(boq)
	doc.flags.ignore_permissions = True
	return doc.apply_refresh(json.loads(keys) if isinstance(keys, str) else keys)


_ACTIONS = ("submit_review", "send_approval", "approve", "reject", "reopen", "revise", "cancel_boq")


@frappe.whitelist()
def act(boq, action, reason=None):
	"""A workflow step on a BOQ. Roles are checked in the service, not by document permission."""
	if action not in _ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = _doc(boq, "read")
	doc.flags.ignore_permissions = True
	method = getattr(doc, action)
	return method(reason) if action in ("reject", "revise") else method()


@frappe.whitelist()
def create_material_request(boq):
	doc = _doc(boq, "read")
	doc.flags.ignore_permissions = True
	return {"material_request": doc.create_material_request()}
