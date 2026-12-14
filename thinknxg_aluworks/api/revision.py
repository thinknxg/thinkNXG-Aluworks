import frappe
from frappe import _


@frappe.whitelist()
def current(project):
	"""The current approved revision of a project, or None."""
	frappe.has_permission("NXG Project Revision", "read", throw=True)
	return frappe.db.get_value("NXG Project Revision", {"project": project, "is_current": 1}, "name")
