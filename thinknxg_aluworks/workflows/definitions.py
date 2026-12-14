"""Approval workflows as plain data (framework-free): states, transitions, roles and conditions.

Each document type has one Workflow on its `status` field. Document status stays 0 (none of these documents is submittable), so a state
is only a label with roles around it. `build()` turns a definition into the exact rows the Workflow record holds.
"""

import hashlib
import json

ADMINS = ("thinkNXG Administrator", "System Manager")

SUCCESS, DANGER, WARNING, INFO, PRIMARY, INVERSE = "Success", "Danger", "Warning", "Info", "Primary", "Inverse"

# A Purchase Manager may approve a BOQ only up to the limit set in NXG Aluworks Settings (0 or empty means no limit is set).
PURCHASE_LIMIT_CONDITION = (
	'frappe.db.get_value("NXG Aluworks Settings", None, "boq_purchase_approval_limit") and '
	'doc.total_amount <= frappe.db.get_value("NXG Aluworks Settings", None, "boq_purchase_approval_limit")'
)


def _move(sources, action, target, roles, condition=""):
	return [(s, action, target, tuple(roles), condition) for s in sources]


# ---------------------------------------------------------------------------------------------- the workflows
WORKFLOWS = {
	"NXG Product Configuration": {
		"name": "NXG Product Configuration Approval",
		"confirm": True,
		"states": [
			("Draft", WARNING, ("Design Engineer", "Estimation Engineer")),
			("Configured", INFO, ("Design Engineer", "Estimation Engineer")),
			("Approved", SUCCESS, ()),
			("Superseded", INVERSE, ()),
		],
		"transitions": _move(("Configured",), "Approve", "Approved", ("Design Engineer", "Estimation Engineer")),
	},
	"NXG Estimate": {
		"name": "NXG Estimate Approval",
		"confirm": True,
		"states": [
			("Draft", WARNING, ("Costing Manager", "Estimation Engineer")),
			("Costed", INFO, ("Costing Manager", "Estimation Engineer")),
			("Submitted", PRIMARY, ()),
			("Approved", SUCCESS, ()),
			("Rejected", DANGER, ()),
			("Superseded", INVERSE, ()),
		],
		"transitions": (
			_move(("Costed",), "Submit for Approval", "Submitted", ("Costing Manager", "Estimation Engineer"))
			+ _move(("Costed", "Submitted"), "Approve", "Approved", ("Costing Manager",))
			+ _move(("Costed", "Submitted"), "Reject", "Rejected", ("Costing Manager",))
		),
	},
	"NXG Quotation": {
		"name": "NXG Quotation Approval",
		"states": [
			("Draft", WARNING, ("Sales Executive", "Sales Manager")),
			("Pending Approval", PRIMARY, ()),
			("Approved", SUCCESS, ()),
			("Issued", INFO, ()),
			("Accepted", SUCCESS, ()),
			("Rejected", DANGER, ()),
			("Expired", INVERSE, ()),
			("Superseded", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Request Approval", "Pending Approval", ("Sales Executive", "Sales Manager"), "doc.approval_required")
			+ _move(("Pending Approval",), "Approve", "Approved", ("Sales Manager",))
			+ _move(("Pending Approval",), "Send Back", "Draft", ("Sales Manager",))
		),
	},
	"NXG Project BOQ": {
		"name": "NXG Project BOQ Approval",
		"states": [
			("Draft", WARNING, ("Design Engineer", "Project Manager", "Purchase Manager", "Management User")),
			("Pending Review", PRIMARY, ()),
			("Pending Approval", PRIMARY, ()),
			("Approved", SUCCESS, ()),
			("Rejected", DANGER, ()),
			("Material Request Created", INFO, ()),
			("Partially Procured", INFO, ()),
			("Completed", SUCCESS, ()),
			("Cancelled", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Send for Review", "Pending Review", ("Design Engineer", "Project Manager", "Purchase Manager", "Management User"))
			+ _move(("Pending Review",), "Send for Approval", "Pending Approval", ("Project Manager", "Management User"))
			+ _move(("Pending Approval",), "Approve", "Approved", ("Management User",))
			+ _move(("Pending Approval",), "Approve", "Approved", ("Purchase Manager",), PURCHASE_LIMIT_CONDITION)
			+ _move(("Pending Review", "Pending Approval"), "Reject", "Rejected", ("Project Manager", "Management User"))
			+ _move(("Rejected",), "Reopen", "Draft", ("Design Engineer", "Project Manager", "Purchase Manager", "Management User"))
			+ _move(("Approved",), "Revise", "Draft", ("Design Engineer", "Project Manager", "Purchase Manager", "Management User"))
			+ _move(("Draft", "Pending Review", "Pending Approval", "Approved", "Rejected"), "Cancel", "Cancelled",
					("Design Engineer", "Project Manager", "Purchase Manager", "Management User"))
		),
	},
	"NXG Project Budget": {
		"name": "NXG Project Budget Approval",
		"states": [
			("Draft", WARNING, ("Project Manager", "Costing Manager", "Accounts User", "Management User")),
			("Pending Review", PRIMARY, ()),
			("Pending Approval", PRIMARY, ()),
			("Approved", SUCCESS, ()),
			("Rejected", DANGER, ()),
			("Closed", INVERSE, ()),
			("Cancelled", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Send for Review", "Pending Review", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Pending Review",), "Send for Approval", "Pending Approval", ("Accounts User", "Management User"))
			+ _move(("Pending Approval",), "Approve", "Approved", ("Management User",))
			+ _move(("Pending Review", "Pending Approval"), "Reject", "Rejected", ("Accounts User", "Management User"))
			+ _move(("Rejected",), "Reopen", "Draft", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Approved",), "Revise", "Draft", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Approved",), "Close", "Closed", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Draft", "Pending Review", "Pending Approval", "Approved", "Rejected"), "Cancel", "Cancelled",
					("Project Manager", "Costing Manager", "Accounts User", "Management User"))
		),
	},
	"NXG Project Revision": {
		"name": "NXG Project Revision Approval",
		"states": [
			("Draft", WARNING, ("Project Manager", "Costing Manager", "Accounts User", "Management User")),
			("Pending Approval", PRIMARY, ()),
			("Approved", SUCCESS, ()),
			("Rejected", DANGER, ("Project Manager", "Costing Manager", "Accounts User", "Management User")),
			("Closed", INVERSE, ()),
			("Cancelled", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Send for Approval", "Pending Approval", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Pending Approval",), "Approve", "Approved", ("Management User",))
			+ _move(("Pending Approval",), "Reject", "Rejected", ("Management User",))
			+ _move(("Rejected",), "Reopen", "Draft", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Approved",), "Close", "Closed", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Draft", "Pending Approval", "Rejected", "Approved"), "Cancel", "Cancelled",
					("Project Manager", "Costing Manager", "Accounts User", "Management User"))
		),
	},
	"NXG BOQ Revision Request": {
		"name": "NXG BOQ Revision Request Approval",
		"states": [
			("Draft", WARNING, ("Project Manager", "Purchase Manager", "Design Engineer", "Management User")),
			("Pending Approval", PRIMARY, ()),
			("Applied", SUCCESS, ()),
			("Rejected", DANGER, ("Project Manager", "Purchase Manager", "Design Engineer", "Management User")),
			("Cancelled", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Send for Approval", "Pending Approval", ("Project Manager", "Purchase Manager", "Design Engineer", "Management User"))
			+ _move(("Pending Approval",), "Approve", "Applied", ("Management User", "Purchase Manager"))
			+ _move(("Pending Approval",), "Reject", "Rejected", ("Management User", "Purchase Manager"))
			+ _move(("Rejected",), "Reopen", "Draft", ("Project Manager", "Purchase Manager", "Design Engineer", "Management User"))
			+ _move(("Draft", "Pending Approval", "Rejected"), "Cancel", "Cancelled",
					("Project Manager", "Purchase Manager", "Design Engineer", "Management User"))
		),
	},
	"NXG Budget Revision Request": {
		"name": "NXG Budget Revision Request Approval",
		"states": [
			("Draft", WARNING, ("Project Manager", "Costing Manager", "Accounts User", "Management User")),
			("Pending Approval", PRIMARY, ()),
			("Applied", SUCCESS, ()),
			("Rejected", DANGER, ("Project Manager", "Costing Manager", "Accounts User", "Management User")),
			("Cancelled", INVERSE, ()),
		],
		"transitions": (
			_move(("Draft",), "Send for Approval", "Pending Approval", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Pending Approval",), "Approve", "Applied", ("Management User",))
			+ _move(("Pending Approval",), "Reject", "Rejected", ("Management User",))
			+ _move(("Rejected",), "Reopen", "Draft", ("Project Manager", "Costing Manager", "Accounts User", "Management User"))
			+ _move(("Draft", "Pending Approval", "Rejected"), "Cancel", "Cancelled",
					("Project Manager", "Costing Manager", "Accounts User", "Management User"))
		),
	},
}

STATE_FIELD = "status"


def build(doctype):
	"""The rows of the Workflow record of a document type.

	A transition is written once per allowed role (the Administrators are always included). A state can be edited by the roles named for it
	and by the roles that have a transition out of it, so an approver can fill in a reason before acting."""
	spec = WORKFLOWS[doctype]
	states = {}
	for state, style, editors in spec["states"]:
		states[state] = {"state": state, "style": style, "allow_edit": list(editors)}
	transitions = []
	for state, action, target, roles, condition in spec["transitions"]:
		for role in list(roles) + [r for r in ADMINS if r not in roles]:
			transitions.append({"state": state, "action": action, "next_state": target, "allowed": role, "condition": condition or ""})
			if role not in states[state]["allow_edit"]:
				states[state]["allow_edit"].append(role)
	for row in states.values():
		row["allow_edit"] = sorted(set(row["allow_edit"]) | set(ADMINS))
	return {
		"workflow_name": spec["name"], "document_type": doctype, "workflow_state_field": STATE_FIELD, "confirm": bool(spec.get("confirm", True)),
		"states": [states[s[0]] for s in spec["states"]], "transitions": transitions,
	}


def normal(defn):
	"""The definition as order-free data, the same whether it comes from `build` or from a Workflow record."""
	states = sorted((row["state"], tuple(sorted(row["allow_edit"]))) for row in defn["states"])
	transitions = sorted((t["state"], t["action"], t["next_state"], t["allowed"], t.get("condition") or "") for t in defn["transitions"])
	return {"field": defn["workflow_state_field"], "confirm": bool(defn.get("confirm")), "states": states, "transitions": transitions}


def digest(defn):
	return hashlib.sha1(json.dumps(normal(defn), sort_keys=True).encode()).hexdigest()


def problems(doctype):
	"""Mistakes in a definition, as plain sentences: an empty list means it is sound."""
	out = []
	spec = WORKFLOWS[doctype]
	names = [s[0] for s in spec["states"]]
	if len(set(names)) != len(names):
		out.append("a state is listed twice")
	seen = set()
	for state, action, target, roles, _condition in spec["transitions"]:
		if state not in names:
			out.append(f"{action}: unknown state {state}")
		if target not in names:
			out.append(f"{action}: unknown next state {target}")
		if not roles:
			out.append(f"{action} from {state} has no role")
		if state == target:
			out.append(f"{action} from {state} leads nowhere")
		for role in roles:
			key = (state, action, role, _condition)
			if key in seen:
				out.append(f"{action} from {state} is listed twice for {role}")
			seen.add(key)
	first = names[0] if names else None
	if first != "Draft":
		out.append("the first state must be Draft, the state a new document starts in")
	return out


def roles_for(doctype, state, action):
	"""The roles that may take an action from a state (the Administrators included)."""
	return sorted({t["allowed"] for t in build(doctype)["transitions"] if t["state"] == state and t["action"] == action})


def next_state(doctype, state, action):
	for t in build(doctype)["transitions"]:
		if t["state"] == state and t["action"] == action:
			return t["next_state"]
	return None
