import frappe
from frappe import _

from thinknxg_aluworks.production import service

SUPERVISOR_ROLES = {"Production Planner", "Production Supervisor", "thinkNXG Administrator", "System Manager"}
STAGE_ROLES = SUPERVISOR_ROLES | {"Machine Operator"}


def _doc(order, ptype="write"):
	doc = frappe.get_doc("NXG Production Order", order)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_production_order(sales_order):
	"""The open production order of a Sales Order (made, with its openings, when it has none). Returns its name."""
	frappe.has_permission("NXG Production Order", "create", throw=True)
	existing = frappe.db.get_value("NXG Production Order", {"sales_order": sales_order, "status": ["not in", ["Cancelled", "Completed"]]})
	if existing:
		return existing
	doc = frappe.get_doc({"doctype": "NXG Production Order", "sales_order": sales_order})
	doc.insert()
	return doc.name


@frappe.whitelist()
def plan_cutting(order):
	doc = _doc(order)
	plan = service.plan_cutting(doc)
	return {"cutting_plan": plan.name, "unplaced": plan.unplaced_count, "new_bars": plan.new_bars}


@frappe.whitelist()
def release_cutting(order):
	doc = _doc(order)
	service.release_to_workshop(doc)
	return doc.status


@frappe.whitelist()
def reopen_cutting(order):
	doc = _doc(order)
	service.reopen_cutting(doc)
	return doc.status


@frappe.whitelist()
def set_stage(order, opening, stage):
	doc = _doc(order, "read")
	roles = set(frappe.get_roles())
	if not roles & STAGE_ROLES:
		frappe.throw(_("Only production staff can move an opening to another stage"), frappe.PermissionError)
	service.set_stage(doc, opening, stage, bool(roles & SUPERVISOR_ROLES))
	return {"status": doc.status, "progress": doc.progress_percent}


@frappe.whitelist()
def issue_materials(order):
	doc = _doc(order)
	return {"stock_entry": service.issue_materials(doc)}


@frappe.whitelist()
def cancel_order(order):
	doc = _doc(order)
	service.cancel_order(doc)
	return doc.status


@frappe.whitelist()
def receive_finished_goods(order):
	"""Draft the Manufacture stock entries that put the finished openings into stock. Returns their names."""
	doc = _doc(order)
	return {"stock_entries": service.receive_finished_goods(doc)}
