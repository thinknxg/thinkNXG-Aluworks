"""Role definitions for thinkNXG Aluworks (framework-free; frappe is imported lazily)."""

ADMIN_ROLE = "thinkNXG Administrator"

ROLES = [
	"thinkNXG Administrator",
	"Sales Executive",
	"Sales Manager",
	"Survey Engineer",
	"Estimation Engineer",
	"Design Engineer",
	"Costing Manager",
	"Purchase Manager",
	"Store Manager",
	"Production Planner",
	"Machine Operator",
	"Production Supervisor",
	"Quality Inspector",
	"Project Manager",
	"Installation Supervisor",
	"Service Engineer",
	"Accounts User",
	"Management User"
]

COST_READ_ROLES = ["thinkNXG Administrator", "Costing Manager", "Purchase Manager", "Management User", "Accounts User"]
COST_WRITE_ROLES = ["thinkNXG Administrator", "Purchase Manager"]
MASTER_WRITE_ROLES = ["thinkNXG Administrator", "Design Engineer", "Purchase Manager"]


def ensure_roles():
	"""Create any missing Aluworks roles. Idempotent; existing roles (e.g. thinkNXG ERP's Accounts User) are untouched."""
	import frappe

	for role in ROLES:
		if frappe.db.exists("Role", role):
			continue
		frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)
