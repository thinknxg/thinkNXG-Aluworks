"""Budget Revision Request service: loading lines, checking the spend floor, proposing from a BOQ revision, applying to the budget."""

import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.budget import revision_rules as rules
from thinknxg_aluworks.budget import rules as budget_rules
from thinknxg_aluworks.budget import service as budget_service


def user_roles(user=None):
	return frappe.get_roles(user or frappe.session.user)


def check_role(action):
	if not rules.may(action, user_roles()):
		frappe.throw(_("You are not allowed to do this on a Budget Revision Request"))


def lock_budget(budget):
	frappe.db.sql("select name from `tabNXG Project Budget` where name = %s for update", budget)


def open_requests(budget, exclude=None):
	filters = {"budget": budget, "status": ["in", list(rules.OPEN)]}
	if exclude:
		filters["name"] = ["!=", exclude]
	return frappe.get_all("NXG Budget Revision Request", filters=filters, pluck="name")


def live_values(line):
	return {"budget_line": line.name, "budget_head": line.budget_head, "description": line.description, "category": line.category,
			"current_amount": flt(line.budget_amount), "committed_amount": flt(line.committed_amount), "actual_amount": flt(line.actual_amount)}


def load_lines(doc, budget):
	doc.set("lines", [])
	for line in budget.lines:
		v = live_values(line)
		doc.append("lines", dict(v, revised_amount=v["current_amount"], change_type="Unchanged"))


def refresh_current(doc, budget):
	"""While editable the 'current' side follows the live budget; lines the budget gained meanwhile are added unchanged."""
	live = {l.name: l for l in budget.lines}
	seen = set()
	for row in doc.lines:
		if not row.budget_line:
			continue
		if row.budget_line not in live:
			frappe.throw(_("Row {0}: {1} is no longer on the budget. Load the budget lines again.").format(row.idx, row.budget_head))
		seen.add(row.budget_line)
		for k, v in live_values(live[row.budget_line]).items():
			row.set(k, v)
	for name, l in live.items():
		if name not in seen:
			v = live_values(l)
			doc.append("lines", dict(v, revised_amount=v["current_amount"], change_type="Unchanged"))


def evaluate(doc, budget):
	"""Figures, the spend floor and the totals, worked out on the server."""
	seen = set()
	for row in doc.lines:
		if not row.budget_line:
			if not row.budget_head:
				frappe.throw(_("Row {0}: choose the budget head").format(row.idx))
			if frappe.db.get_value("NXG Budget Head", row.budget_head, "disabled"):
				frappe.throw(_("Row {0}: budget head {1} is disabled").format(row.idx, row.budget_head))
			row.category = frappe.db.get_value("NXG Budget Head", row.budget_head, "category")
			row.current_amount = row.committed_amount = row.actual_amount = 0
		key = (row.budget_head, row.description or "")
		if key in seen:
			frappe.throw(_("Row {0}: {1} appears twice").format(row.idx, row.budget_head))
		seen.add(key)
		for k, v in rules.line_figures(row.current_amount, row.revised_amount, is_new=not row.budget_line).items():
			row.set(k, v)
		problem = rules.line_problem(row.revised_amount, row.committed_amount, row.actual_amount, row.current_amount)
		if problem == "negative":
			frappe.throw(_("Row {0}: the revised amount cannot be negative").format(row.idx))
		if problem == "below_spend":
			frappe.throw(_("Row {0}: {1} already has {2} committed or spent, so its budget cannot be lower").format(
				row.idx, row.budget_head, frappe.format_value(flt(row.committed_amount) + flt(row.actual_amount), {"fieldtype": "Currency"})))
	for k, v in rules.summarise([r.as_dict() for r in doc.lines]).items():
		doc.set(k, v)
	if rules.reason_problem(doc.reason_category, doc.revision_type):
		frappe.throw(_("A reallocation must net to zero: increases {0}, decreases {1}").format(
			frappe.format_value(doc.total_increase, {"fieldtype": "Currency"}), frappe.format_value(doc.total_decrease, {"fieldtype": "Currency"})))


def pending_boq_revisions(budget):
	"""Applied BOQ Revision Requests of the budget's BOQ that no applied budget revision has taken yet."""
	if not budget.boq:
		return []
	return frappe.get_all("NXG BOQ Revision Request", filters={"boq": budget.boq, "status": "Applied", "budget_revision": ["is", "not set"]},
						  pluck="name", order_by="approved_on asc")


def propose_from_boq(doc, budget):
	"""Fill the revision with the BOQ-sourced lines the BOQ now justifies. Nothing is applied: the revision is reviewed and approved on its own."""
	pending = pending_boq_revisions(budget)
	if not pending:
		frappe.throw(_("No applied BOQ revision is waiting for this budget"))
	load_lines(doc, budget)
	existing = [{"source": l.source, "description": l.description, "budget_amount": l.budget_amount, "committed_amount": l.committed_amount,
				 "actual_amount": l.actual_amount, "budget_head": l.budget_head} for l in budget.lines]
	_lines, changes = budget_rules.merge_lines(existing, budget_service.generated_lines(budget.boq))
	by_desc = {r.description: r for r in doc.lines if r.budget_line and next((l for l in budget.lines if l.name == r.budget_line and l.source == "BOQ"), None)}
	held = []
	for desc, _old, new in changes:
		row = by_desc.get(desc)
		if row:
			floor = flt(row.committed_amount) + flt(row.actual_amount)
			row.revised_amount = max(new, floor)
			if new + rules.EPS < floor:
				held.append(desc)
				row.remarks = _("The BOQ asks for {0}; held at what is already committed or spent.").format(new)
		else:
			head = budget_service.ensure_head("Materials", "Materials")
			doc.append("lines", {"budget_head": head, "description": desc, "revised_amount": new, "remarks": _("From BOQ revision")})
	doc.boq_revision_request = pending[-1]
	if not doc.reason_category:
		doc.reason_category = "Design Change"
	return pending, held


def apply(doc):
	"""Write an approved revision into the budget under a lock. The budget stays Approved; its history keeps every earlier figure."""
	lock_budget(doc.budget)
	budget = frappe.get_doc("NXG Project Budget", doc.budget)
	if budget.status != "Approved":
		frappe.throw(_("Budget {0} is {1}. Only an approved budget can be revised.").format(budget.name, budget.status.lower()))
	live = {l.name: l for l in budget.lines}
	for row in doc.lines:
		if row.budget_line:
			line = live.get(row.budget_line)
			if not line:
				frappe.throw(_("Row {0}: {1} is no longer on the budget. Reject this revision and prepare it again.").format(row.idx, row.budget_head))
			if abs(flt(line.budget_amount) - flt(row.current_amount)) > rules.EPS:
				frappe.throw(_("Row {0}: the budget changed after this revision was prepared. Reject it, reopen it and save to reload the budget.").format(row.idx))
	budget_service.refresh_budget(budget.name)
	budget.reload()
	live = {l.name: l for l in budget.lines}
	total_before = budget.total_budget
	for row in doc.lines:
		if row.change_type == "Unchanged":
			continue
		if row.budget_line:
			line = live[row.budget_line]
			problem = rules.line_problem(row.revised_amount, line.committed_amount, line.actual_amount, line.budget_amount)
			if problem:
				frappe.throw(_("Row {0}: {1} now has {2} committed or spent, so its budget cannot be lower").format(
					row.idx, row.budget_head, frappe.format_value(flt(line.committed_amount) + flt(line.actual_amount), {"fieldtype": "Currency"})))
			line.budget_amount = row.revised_amount
			if row.remarks:
				line.remarks = row.remarks
		else:
			budget.append("lines", {"budget_head": row.budget_head, "description": row.description, "source": "Manual", "budget_amount": row.revised_amount, "remarks": row.remarks})
	budget.revision_no = flt(budget.revision_no) + 1
	budget.append("revisions", {"revision_no": budget.revision_no, "revised_by": frappe.session.user, "revised_on": frappe.utils.now_datetime(),
								"reason": doc.reason, "total_before": total_before, "revision_request": doc.name})
	budget.flags.system_update = True
	budget.flags.ignore_permissions = True
	budget.save()
	budget_service.refresh_budget(budget.name)
	doc.db_set("revision_no", budget.revision_no, update_modified=False)
	for name in pending_boq_revisions(budget) if doc.boq_revision_request else []:
		frappe.db.set_value("NXG BOQ Revision Request", name, "budget_revision", doc.name, update_modified=False)
	budget.reload()
	return budget


def original_by_line(budget_name):
	"""{budget line: original amount} from the applied revisions of the budget."""
	budget = frappe.get_doc("NXG Project Budget", budget_name)
	applied = []
	for r in frappe.get_all("NXG Budget Revision Request", filters={"budget": budget_name, "status": "Applied"}, fields=["name", "revision_no"]):
		rows = frappe.get_all("NXG Budget Revision Line", filters={"parent": r.name}, fields=["budget_line", "current_amount", "change_type"])
		applied.append({"order": r.revision_no, "rows": [{"budget_line": x.budget_line, "current_amount": x.current_amount, "is_new": x.change_type == "Added"} for x in rows]})
	return rules.original_amounts([{"name": l.name, "budget_amount": l.budget_amount} for l in budget.lines], applied)
