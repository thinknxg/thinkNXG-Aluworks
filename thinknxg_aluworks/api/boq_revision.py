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


@frappe.whitelist()
def reconcile(boq=None, request=None):
	"""Reconciliation rows of a BOQ, or the preview of a revision request."""
	from thinknxg_aluworks.boq import reconcile_service as S

	if request:
		frappe.get_doc("NXG BOQ Revision Request", request).check_permission("read")
		return S.preview(request)
	frappe.get_doc("NXG Project BOQ", boq).check_permission("read")
	return S.reconcile_boq(boq)
