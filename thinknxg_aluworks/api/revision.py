import frappe
from frappe import _

_ACTIONS = ("submit_approval", "approve", "reject", "reopen", "close_revision", "cancel_revision")


@frappe.whitelist()
def act(revision, action, reason=None):
	"""A workflow step on a Project Revision. Roles are checked in the document."""
	if action not in _ACTIONS:
		frappe.throw(_("Unknown action"))
	doc = frappe.get_doc("NXG Project Revision", revision)
	doc.check_permission("read")
	doc.flags.ignore_permissions = True
	method = getattr(doc, action)
	return method(reason) if action == "reject" else method()


@frappe.whitelist()
def current(project):
	"""The current approved revision of a project, or None."""
	frappe.has_permission("NXG Project Revision", "read", throw=True)
	return frappe.db.get_value("NXG Project Revision", {"project": project, "is_current": 1}, "name")
