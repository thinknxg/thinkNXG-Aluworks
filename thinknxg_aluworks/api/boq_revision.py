import frappe
from frappe import _

_ACTIONS = ("submit_approval", "approve", "reject", "reopen", "cancel_request", "reload_rows")


@frappe.whitelist()
def create(boq, reason):
	"""A draft revision of a BOQ with every row ready to change."""
	frappe.has_permission("NXG BOQ Revision Request", "create", throw=True)
	return frappe.get_doc({"doctype": "NXG BOQ Revision Request", "boq": boq, "reason": reason}).insert().name


@frappe.whitelist()
def act(request, action, reason=None):
	if action not in _ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = frappe.get_doc("NXG BOQ Revision Request", request)
	doc.check_permission("read")
	doc.flags.ignore_permissions = True
	method = getattr(doc, action)
	return method(reason) if action == "reject" else method()
