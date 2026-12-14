import frappe
from frappe import _

from thinknxg_aluworks.budget import service


def _doc(budget, ptype="read"):
	doc = frappe.get_doc("NXG Project Budget", budget)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_budget_from_boq(boq):
	frappe.has_permission("NXG Project Budget", "create", throw=True)
	return service.create_from_boq(boq)


@frappe.whitelist()
def update_from_boq(budget):
	doc = _doc(budget, "write")
	return doc.update_from_boq()


@frappe.whitelist()
def refresh_costs(budget):
	doc = _doc(budget)
	return doc.refresh_costs()
