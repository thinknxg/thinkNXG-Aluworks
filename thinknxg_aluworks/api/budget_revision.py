import frappe
from frappe import _

_ACTIONS = ("submit_approval", "approve", "reject", "reopen", "cancel_request", "reload_lines", "propose_from_boq")


@frappe.whitelist()
def create(budget, reason, reason_category=None, propose=0):
	"""A draft revision of an approved budget with every line ready to change. propose=1 fills it from the applied BOQ revisions."""
	frappe.has_permission("NXG Budget Revision Request", "create", throw=True)
	doc = frappe.get_doc({"doctype": "NXG Budget Revision Request", "budget": budget, "reason": reason, "reason_category": reason_category}).insert()
	if int(propose or 0):
		doc.propose_from_boq()
	return doc.name


@frappe.whitelist()
def create_for_boq_revision(request):
	"""A budget revision proposed from an applied BOQ revision: the budget of that BOQ, filled with what the BOQ now justifies."""
	boq = frappe.db.get_value("NXG BOQ Revision Request", request, "boq")
	budget = frappe.db.get_value("NXG Project Budget", {"boq": boq, "status": "Approved"}, "name")
	if not budget:
		frappe.throw(_("{0} has no approved budget").format(boq))
	return create(budget, _("Proposed from BOQ revision {0}").format(request), "Design Change", 1)


@frappe.whitelist()
def act(request, action, reason=None):
	if action not in _ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = frappe.get_doc("NXG Budget Revision Request", request)
	doc.check_permission("read")
	doc.flags.ignore_permissions = True
	method = getattr(doc, action)
	return method(reason) if action == "reject" else method()
