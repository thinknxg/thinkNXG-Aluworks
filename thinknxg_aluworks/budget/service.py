"""Database-backed project budgets: heads, generation from the BOQ, totals, workflow checks."""

import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.boq import rules as boq_rules
from thinknxg_aluworks.budget import rules


def user_roles(user=None):
	return frappe.get_roles(user or frappe.session.user)


def check_role(action):
	if not rules.may(action, user_roles()):
		frappe.throw(_("You are not allowed to do this on a budget"))


def ensure_head(name, category="Other"):
	if not frappe.db.exists("NXG Budget Head", name):
		frappe.get_doc({"doctype": "NXG Budget Head", "head_name": name, "category": category}).insert(ignore_permissions=True)
	return name


def active_budget(project, exclude=None):
	names = frappe.get_all("NXG Project Budget", filters={"project": project, "status": ["in", list(rules.ACTIVE)]}, pluck="name")
	return [n for n in names if n != exclude]


def generated_lines(boq):
	rows = frappe.get_all("NXG BOQ Item", filters={"parent": boq, "parenttype": "NXG Project BOQ"}, fields=["item_group", "amount"], order_by="idx")
	return rules.group_amounts(rows)


def estimate_of(boq):
	return frappe.db.get_value("NXG Project BOQ", boq, "estimate")


def generated_estimate_lines(boq):
	"""{description: amount} and {description: head} from the cost totals of the BOQ's estimate (empty when it has none)."""
	estimate = estimate_of(boq)
	if not estimate:
		return {}, {}, {}
	totals = frappe.db.get_value("NXG Estimate", estimate, [f for f, *_ in rules.ESTIMATE_HEADS], as_dict=True) or {}
	amounts, heads, categories = {}, {}, {}
	for head, category, description, amount in rules.estimate_lines(totals):
		amounts[description] = amount
		heads[description] = head
		categories[description] = category
	return amounts, heads, categories


def _estimate_rows(boq):
	amounts, heads, categories = generated_estimate_lines(boq)
	rows = []
	for description, amount in amounts.items():
		rows.append({"budget_head": ensure_head(heads[description], categories[description]), "description": description, "source": "Estimate", "budget_amount": amount})
	return rows


def create_from_boq(boq):
	"""A Draft budget for the project of an approved BOQ, one Materials line per item group."""
	check_role("submit_review")
	doc = frappe.get_doc("NXG Project BOQ", boq)
	if doc.status not in boq_rules.MR_STATES:
		frappe.throw(_("{0} is {1}. A budget is built from an approved BOQ.").format(boq, doc.status.lower()))
	if not doc.project:
		frappe.throw(_("{0} has no Project").format(boq))
	clash = active_budget(doc.project)
	if clash:
		frappe.throw(_("{0} already budgets this project. Update it from the BOQ instead.").format(", ".join(clash)))
	head = ensure_head("Materials", "Materials")
	budget = frappe.get_doc({
		"doctype": "NXG Project Budget", "project": doc.project, "sales_order": doc.sales_order, "company": doc.company, "boq": doc.name,
		"lines": [{"budget_head": head, "description": desc, "source": "BOQ", "budget_amount": amount} for desc, amount in generated_lines(doc.name).items()] + _estimate_rows(doc.name),
	})
	budget.flags.ignore_permissions = True
	budget.insert()
	return budget.name


def update_from_boq(doc):
	"""Refresh the BOQ-sourced lines of an editable budget from its BOQ; manual lines are kept. Returns the changes."""
	if doc.status not in rules.EDITABLE:
		frappe.throw(_("A budget can only be updated while it is Draft or Pending Review"))
	if not doc.boq:
		frappe.throw(_("This budget was not built from a BOQ"))
	if frappe.db.get_value("NXG Project BOQ", doc.boq, "status") not in boq_rules.MR_STATES:
		frappe.throw(_("{0} is not approved").format(doc.boq))
	head = ensure_head("Materials", "Materials")
	existing = [{"source": l.source, "description": l.description, "budget_amount": l.budget_amount, "committed_amount": l.committed_amount,
				 "actual_amount": l.actual_amount, "budget_head": l.budget_head, "remarks": l.remarks} for l in doc.lines]
	lines, changes = rules.merge_lines(existing, generated_lines(doc.boq))
	amounts, heads, categories = generated_estimate_lines(doc.boq)
	lines, more = rules.merge_lines(lines, amounts, source="Estimate")
	doc.set("lines", [])
	for l in lines:
		if not l.get("budget_head"):
			l["budget_head"] = ensure_head(heads[l["description"]], categories[l["description"]]) if l.get("source") == "Estimate" else head
		doc.append("lines", l)
	return changes + more


def recalculate(doc):
	for l in doc.lines:
		l.balance_amount = rules.line_balance(l.budget_amount, l.committed_amount, l.actual_amount)
	for k, v in rules.totals([l.as_dict() for l in doc.lines]).items():
		doc.set(k, v)


def snapshot(doc):
	return [(l.budget_head, l.description or "", flt(l.budget_amount), l.source) for l in doc.lines]
