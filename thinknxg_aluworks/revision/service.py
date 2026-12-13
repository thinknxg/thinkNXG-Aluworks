"""Project Revision service: numbering, the single active revision, the current revision, the accounting dimension and the posting guard."""

import frappe
from frappe import _

from thinknxg_aluworks.revision import rules

# documents that post or plan cost for a project. Planning documents only need the revision to belong to the project.
POSTING = ("Material Request", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Stock Entry", "Sales Order",
		   "Sales Invoice", "Delivery Note", "Journal Entry", "Payment Entry")
PLANNING = ("NXG Project BOQ", "NXG Project Budget")
LINE_TABLES = ("items", "accounts")
FIELD = "project_revision"
REVISION_TABLES = ("NXG Project BOQ", "NXG Project Budget")


def user_roles(user=None):
	return frappe.get_roles(user or frappe.session.user)


def check_role(action):
	if not rules.may(action, user_roles()):
		frappe.throw(_("You are not allowed to do this on a Project Revision"))


def lock_project(project):
	"""Serialise revision creation per project, so two users cannot take the same number."""
	frappe.db.sql("select name from `tabProject` where name = %s for update", project)


def next_number(project):
	numbers = frappe.get_all("NXG Project Revision", filters={"project": project}, pluck="revision_no")
	return rules.next_number(numbers)


def active_revision(project, exclude=None):
	filters = {"project": project, "status": ["in", list(rules.ACTIVE)]}
	if exclude:
		filters["name"] = ["!=", exclude]
	return frappe.get_all("NXG Project Revision", filters=filters, pluck="name")


def previous_revision(project, exclude=None):
	filters = {"project": project, "status": ["not in", ["Cancelled", "Rejected"]]}
	if exclude:
		filters["name"] = ["!=", exclude]
	rows = frappe.get_all("NXG Project Revision", filters=filters, fields=["name"], order_by="revision_no desc", limit=1)
	return rows[0].name if rows else None


def refresh_current(project):
	"""Mark the highest-numbered Approved revision of the project as current; clear the mark on the others."""
	rows = frappe.get_all("NXG Project Revision", filters={"project": project}, fields=["name", "revision_no", "status", "is_current"])
	current = rules.current_revision(rows)
	for r in rows:
		want = 1 if r.name == current else 0
		if int(r.is_current or 0) != want:
			frappe.db.set_value("NXG Project Revision", r.name, "is_current", want, update_modified=False)
	return current


def records_of(name):
	"""Documents that carry the revision: BOQs, budgets and ledger entries. A revision with records cannot be cancelled or deleted."""
	found = []
	for dt in REVISION_TABLES + ("GL Entry",):
		if frappe.db.has_column(dt, FIELD):
			filters = {FIELD: name}
			if dt == "GL Entry":
				filters["is_cancelled"] = 0
			elif dt in REVISION_TABLES:
				filters["status"] = ["!=", "Cancelled"]
			count = frappe.db.count(dt, filters)
			if count:
				found.append((dt, count))
	return found


def ensure_dimension(document_type="NXG Project Revision", label="Project Revision", fieldname=FIELD):
	"""Register a doctype as an Accounting Dimension so every posting line and GL Entry can carry it. Idempotent."""
	if not frappe.db.exists("DocType", "Accounting Dimension"):
		return
	name = frappe.db.get_value("Accounting Dimension", {"document_type": document_type})
	if not name:
		name = frappe.get_doc({"doctype": "Accounting Dimension", "document_type": document_type, "label": label}).insert(ignore_permissions=True).name
	if not frappe.db.has_column("GL Entry", fieldname):
		from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import make_dimension_in_accounting_doctypes

		make_dimension_in_accounting_doctypes(frappe.get_doc("Accounting Dimension", name))


def setup():
	"""install and after_migrate hook: a failure here must never stop a migrate."""
	for args in (("NXG Project Revision", "Project Revision", FIELD), ("NXG Budget Head", "Budget Head", "budget_head")):
		try:
			ensure_dimension(*args)
		except Exception:
			frappe.log_error(title=f"{args[0]} dimension", message=frappe.get_traceback())


def apply_project_revision(doc, method=None):
	"""before_validate: copy a header revision to blank lines, and refuse a revision of another project or one that is not Approved."""
	if doc.doctype not in POSTING + PLANNING or not doc.meta.has_field(FIELD):
		return
	header = doc.get(FIELD)
	tables = [t for t in LINE_TABLES if doc.meta.has_field(t) and doc.meta.get_field(t).options and frappe.get_meta(doc.meta.get_field(t).options).has_field(FIELD)]
	cache = {}
	posting = doc.doctype in POSTING

	def check(revision, project, where):
		if revision not in cache:
			cache[revision] = frappe.db.get_value("NXG Project Revision", revision, ["project", "status"], as_dict=True)
		rev = cache[revision]
		if not rev:
			frappe.throw(_("{0}: Project Revision {1} does not exist").format(where, revision))
		problem = rules.posting_problem(rev.status if posting else "Approved", doc.doctype, rev.project, project)
		if problem == "project":
			frappe.throw(_("{0}: Project Revision {1} belongs to project {2}, not {3}").format(where, revision, rev.project, project))
		if problem == "status":
			frappe.throw(_("{0}: Project Revision {1} is {2}. It must be approved before it is used").format(where, revision, rev.status.lower()))

	doc_project = doc.get("project")
	if header:
		check(header, doc_project, _("Header"))
	for table in tables:
		for row in doc.get(table) or []:
			if header and not row.get(FIELD):
				row.set(FIELD, header)
			if row.get(FIELD):
				check(row.get(FIELD), row.get("project") or doc_project, _("Row {0}").format(row.idx))
