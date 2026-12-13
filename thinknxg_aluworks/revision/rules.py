"""Project Revision rules (framework-free): workflow, numbering, who may post to a revision."""

EDITABLE = ("Draft", "Rejected")
ACTIVE = ("Draft", "Pending Approval")
OPEN_STATUSES = ("Approved",)
PREPARE_ROLES = ("Project Manager", "Costing Manager", "Accounts User", "Management User")
APPROVE_ROLES = ("Management User",)
ALWAYS = ("thinkNXG Administrator", "System Manager")

TRANSITIONS = {
	"submit_approval": (("Draft",), "Pending Approval"),
	"approve": (("Pending Approval",), "Approved"),
	"reject": (("Pending Approval",), "Rejected"),
	"reopen": (("Rejected",), "Draft"),
	"close": (("Approved",), "Closed"),
	"cancel": (("Draft", "Pending Approval", "Rejected", "Approved"), "Cancelled"),
}


def next_status(status, action):
	allowed, target = TRANSITIONS.get(action, ((), None))
	return target if status in allowed else None


def may(action, roles):
	roles = set(roles)
	if roles & set(ALWAYS):
		return True
	if action in ("approve", "reject"):
		return bool(roles & set(APPROVE_ROLES))
	return bool(roles & set(PREPARE_ROLES))


def next_number(existing):
	"""The next revision number of a project: one more than the highest used, 1 for the first."""
	numbers = [int(n) for n in existing if n]
	return (max(numbers) if numbers else 0) + 1


def current_revision(revisions):
	"""The current approved revision: the highest-numbered Approved one, else None. revisions: [{name, revision_no, status}]"""
	approved = [r for r in revisions if r.get("status") == "Approved"]
	return max(approved, key=lambda r: int(r.get("revision_no") or 0))["name"] if approved else None


def posting_problem(status, doctype, revision_project, document_project):
	"""Why a transaction may not use a revision, or "" when it may."""
	if document_project and revision_project and document_project != revision_project:
		return "project"
	if status in OPEN_STATUSES:
		return ""
	if status == "Closed" and doctype == "Journal Entry":
		return ""
	return "status"
