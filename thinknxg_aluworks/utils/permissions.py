"""Permission helpers. Cost/price visibility is enforced at field level via permlevel 1 on cost fields;
these helpers let server code (reports, print formats, APIs) make the same decision."""

from thinknxg_aluworks.setup.roles import COST_READ_ROLES, ROLES


def user_can_view_cost(user=None):
	import frappe

	roles = set(frappe.get_roles(user or frappe.session.user))
	return bool(roles & ({"System Manager"} | set(COST_READ_ROLES)))


def check_app_permission():
	"""Show the app on the Apps screen only for users holding an Aluworks role (or System Manager)."""
	import frappe

	if frappe.session.user == "Administrator":
		return True
	roles = set(frappe.get_roles())
	return bool(roles & (set(ROLES) - {"Accounts User"}) or "System Manager" in roles)
