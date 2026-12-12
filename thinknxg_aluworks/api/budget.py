import frappe
from frappe import _

from thinknxg_aluworks.budget import service

_ACTIONS = ("submit_review", "send_approval", "approve", "reject", "reopen", "revise", "close_budget", "cancel_budget")


def _doc(budget, ptype="read"):
	doc = frappe.get_doc("NXG Project Budget", budget)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_budget_from_boq(boq):
	frappe.has_permission("NXG Project Budget", "create", throw=True)
	return service.create_from_boq(boq)


@frappe.whitelist()
def act(budget, action, reason=None):
	"""A workflow step on a budget. Roles are checked in the service."""
	if action not in _ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = _doc(budget)
	doc.flags.ignore_permissions = True
	method = getattr(doc, action)
	return method(reason) if action in ("reject", "revise") else method()


@frappe.whitelist()
def update_from_boq(budget):
	doc = _doc(budget, "write")
	return doc.update_from_boq()


@frappe.whitelist()
def refresh_costs(budget):
	doc = _doc(budget)
	return doc.refresh_costs()
