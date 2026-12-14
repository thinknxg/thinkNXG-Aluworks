"""Project Revision rules (framework-free): workflow, numbering, who may post to a revision."""

EDITABLE = ("Draft", "Rejected")
ACTIVE = ("Draft", "Pending Approval")
OPEN_STATUSES = ("Approved",)
ALWAYS = ("thinkNXG Administrator", "System Manager")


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
