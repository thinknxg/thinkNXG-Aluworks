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
		l.percent_used = rules.percent_used(l.budget_amount, l.committed_amount, l.actual_amount)
	for k, v in rules.totals([l.as_dict() for l in doc.lines]).items():
		doc.set(k, v)


def snapshot(doc):
	return [(l.budget_head, l.description or "", flt(l.budget_amount), l.source) for l in doc.lines]


# ---- phase 5: committed and actual cost
MATERIALS = "Materials"
OVERRIDE_ROLES = ("Management User", "Accounts Manager", "thinkNXG Administrator", "System Manager")


def material_costs(boq):
	"""{item group: (committed, actual)} for the Materials head: open Purchase Order balance, and the value received on Purchase Receipts."""
	params = {"boq": boq, "other": rules.OTHER_MATERIALS}
	committed = frappe.db.sql(
		"""select coalesce(nullif(trim(bi.item_group), ''), %(other)s) grp, sum(greatest(poi.qty - poi.received_qty, 0) * poi.base_net_rate) amount
		   from `tabPurchase Order Item` poi join `tabPurchase Order` po on po.name = poi.parent
		   join `tabMaterial Request Item` mri on mri.name = poi.material_request_item
		   join `tabNXG BOQ Item` bi on bi.name = mri.nxg_boq_item
		   where bi.parent = %(boq)s and po.docstatus = 1 and po.status not in ('Closed', 'Cancelled') group by grp""", params, as_dict=True)
	actual = frappe.db.sql(
		"""select coalesce(nullif(trim(bi.item_group), ''), %(other)s) grp, sum(pri.base_net_amount) amount
		   from `tabPurchase Receipt Item` pri join `tabPurchase Receipt` pr on pr.name = pri.parent
		   join `tabPurchase Order Item` poi on poi.name = pri.purchase_order_item
		   join `tabMaterial Request Item` mri on mri.name = poi.material_request_item
		   join `tabNXG BOQ Item` bi on bi.name = mri.nxg_boq_item
		   where bi.parent = %(boq)s and pr.docstatus = 1 group by grp""", params, as_dict=True)
	out = {}
	for r in committed:
		out.setdefault(r.grp, [0.0, 0.0])[0] = flt(r.amount)
	for r in actual:
		out.setdefault(r.grp, [0.0, 0.0])[1] = flt(r.amount)
	return out


def head_accounts():
	"""{expense account: head}: the first head (by name) that owns an account gets all its cost."""
	out = {}
	for h in frappe.get_all("NXG Budget Head", filters={"expense_account": ["is", "set"], "name": ["!=", MATERIALS]}, fields=["name", "expense_account"], order_by="name"):
		out.setdefault(h.expense_account, h.name)
	return out


def service_costs(project, accounts):
	"""{head: (committed, actual)} for the non-stock heads.

	Committed is the unbilled value of open service Purchase Orders on the head's account. Actual is the GL cost on the project: an entry
	tagged with the Budget Head dimension goes to that head, otherwise an entry on the head's account goes to the head that owns the account.
	Materials is never taken from the ledger, because its cost is counted from receipts."""
	out = {}
	keys = list(accounts or {})
	if keys:
		committed = frappe.db.sql(
			"""select poi.expense_account account, sum(poi.base_net_amount * (1 - coalesce(least(poi.billed_amt / nullif(poi.amount, 0), 1), 0))) amount
			   from `tabPurchase Order Item` poi join `tabPurchase Order` po on po.name = poi.parent join `tabItem` it on it.name = poi.item_code
			   where poi.project = %(project)s and po.docstatus = 1 and po.status not in ('Closed', 'Cancelled') and it.is_stock_item = 0
				 and poi.expense_account in %(accounts)s group by poi.expense_account""", {"project": project, "accounts": keys}, as_dict=True)
		for r in committed:
			out.setdefault(accounts[r.account], [0.0, 0.0])[0] += flt(r.amount)
	tagged = frappe.db.has_column("GL Entry", "budget_head")
	select = "gl.account, coalesce(gl.budget_head, '') head" if tagged else "gl.account, '' head"
	group = "gl.account, head"
	rows = frappe.db.sql(
		f"""select {select}, sum(gl.debit - gl.credit) amount from `tabGL Entry` gl join `tabAccount` ac on ac.name = gl.account
			where gl.project = %(project)s and gl.is_cancelled = 0 and (gl.account in %(accounts)s or (ac.root_type = 'Expense' and coalesce(gl.budget_head, '') != ''))
			group by {group}""" if tagged else
		"""select gl.account, '' head, sum(gl.debit - gl.credit) amount from `tabGL Entry` gl
			where gl.project = %(project)s and gl.is_cancelled = 0 and gl.account in %(accounts)s group by gl.account""",
		{"project": project, "accounts": keys or [""]}, as_dict=True)
	for r in rows:
		head = r.head or accounts.get(r.account)
		if not head or head == MATERIALS:
			continue
		out.setdefault(head, [0.0, 0.0])[1] += flt(r.amount)
	return out


def compute(doc):
	"""{line name: (committed, actual)} for every line of a budget."""
	result = {l.name: (0.0, 0.0) for l in doc.lines}
	materials = material_costs(doc.boq) if doc.boq else {}
	for l in doc.lines:
		if l.budget_head == MATERIALS and l.source == "BOQ" and l.description in materials:
			c, a = materials[l.description]
			result[l.name] = (round(c, 2), round(a, 2))
	costs = service_costs(doc.project, head_accounts())
	by_head = {}
	for l in doc.lines:
		if l.budget_head != MATERIALS:
			by_head.setdefault(l.budget_head, []).append(l)
	for head, lines in by_head.items():
		if head not in costs:
			continue
		committed = rules.distribute(costs[head][0], [l.budget_amount for l in lines])
		actual = rules.distribute(costs[head][1], [l.budget_amount for l in lines])
		for l, c, a in zip(lines, committed, actual):
			result[l.name] = (c, a)
	return result


def refresh_budget(name):
	"""Recompute the committed and actual cost of an approved budget from the documents. Counted again each time, never added to."""
	if frappe.db.get_value("NXG Project Budget", name, "status") != "Approved":
		return False
	doc = frappe.get_doc("NXG Project Budget", name)
	costs = compute(doc)
	for l in doc.lines:
		c, a = costs[l.name]
		frappe.db.set_value("NXG Budget Line", l.name, {
			"committed_amount": c, "actual_amount": a, "balance_amount": rules.line_balance(l.budget_amount, c, a),
			"percent_used": rules.percent_used(l.budget_amount, c, a)}, update_modified=False)
	t = rules.totals([{"budget_amount": l.budget_amount, "committed_amount": costs[l.name][0], "actual_amount": costs[l.name][1]} for l in doc.lines])
	frappe.db.set_value("NXG Project Budget", name, dict(t, last_refreshed=frappe.utils.now_datetime()), update_modified=False)
	return True


def refresh_projects(projects):
	for project in {p for p in projects if p}:
		for name in frappe.get_all("NXG Project Budget", filters={"project": project, "status": "Approved"}, pluck="name"):
			refresh_budget(name)


def refresh_all():
	"""Scheduled: catches anything a document hook missed (a journal posted by import, a late GL entry)."""
	count = 0
	for name in frappe.get_all("NXG Project Budget", filters={"status": "Approved"}, pluck="name"):
		count += 1 if refresh_budget(name) else 0
	return count


def projects_of(doc):
	"""Projects a purchasing or accounting document touches: its own, its rows', and those of the BOQs its Material Request rows came from."""
	from thinknxg_aluworks.boq import service as boq_service

	found = {doc.get("project")}
	for row in (doc.get("items") or []) + (doc.get("accounts") or []):
		found.add(row.get("project"))
	mr_items = []
	for row in doc.get("items") or []:
		if row.get("material_request_item"):
			mr_items.append(row.material_request_item)
		elif row.get("purchase_order_item"):
			mr_items += frappe.get_all("Purchase Order Item", filters={"name": row.purchase_order_item}, pluck="material_request_item")
	for boq in boq_service.boqs_of_material_requests([m for m in mr_items if m]):
		found.add(frappe.db.get_value("NXG Project BOQ", boq, "project"))
	return {p for p in found if p}


def documents_changed(doc, method=None):
	"""doc_events hook for Purchase Order, Purchase Receipt, Purchase Invoice and Journal Entry. A budget fault must never stop purchasing."""
	try:
		refresh_projects(projects_of(doc))
	except Exception:
		frappe.log_error(title="NXG budget refresh failed", message=frappe.get_traceback())


def order_head_amounts(doc):
	"""{(project, head): amount} a Purchase Order would add: stock items that came from a BOQ row go to Materials, service items on a head's account to that head."""
	from thinknxg_aluworks.boq import service as boq_service

	accounts = head_accounts()
	out = {}
	for row in doc.get("items") or []:
		amount = flt(row.get("base_net_amount")) or flt(row.get("net_amount")) or flt(row.get("amount"))
		boqs = boq_service.boqs_of_material_requests([row.material_request_item]) if row.get("material_request_item") else []
		if boqs:
			project = frappe.db.get_value("NXG Project BOQ", boqs[0], "project")
			out[(project, MATERIALS)] = out.get((project, MATERIALS), 0.0) + amount
		elif row.get("project") and row.get("expense_account") in accounts and not frappe.db.get_value("Item", row.item_code, "is_stock_item"):
			key = (row.project, accounts[row.expense_account])
			out[key] = out.get(key, 0.0) + amount
	return out


def check_purchase_order(doc, method=None):
	"""Before a Purchase Order is submitted: compare it with the approved budget of each head it spends on. Warns or blocks as the budget says."""
	can_override = bool(set(user_roles()) & set(OVERRIDE_ROLES))
	for (project, head), amount in order_head_amounts(doc).items():
		budget = frappe.db.get_value("NXG Project Budget", {"project": project, "status": "Approved"}, ["name", "warning_percent", "over_budget_action"], as_dict=True)
		if not budget:
			continue
		refresh_budget(budget.name)
		lines = frappe.get_all("NXG Budget Line", filters={"parent": budget.name, "budget_head": head}, fields=["budget_amount", "committed_amount", "actual_amount"])
		if not lines:
			continue
		head_budget = sum(flt(l.budget_amount) for l in lines)
		used = sum(flt(l.committed_amount) + flt(l.actual_amount) for l in lines)
		outcome, percent = rules.check_purchase(head_budget, used, amount, budget.warning_percent, budget.over_budget_action, can_override)
		message = _("{0}: this order brings {1} to {2}% of its budget ({3})").format(budget.name, head, round(percent, 1), frappe.format(head_budget, {"fieldtype": "Currency"}))
		if outcome == "block":
			frappe.throw(message + " " + _("A Management User or Accounts Manager must submit it."))
		if outcome == "warn":
			frappe.msgprint(message, indicator="orange", alert=True)


def alerts(doc):
	"""Heads at or over their warning level, for the budget form."""
	out = []
	for l in doc.lines:
		state = rules.head_state(l.percent_used, doc.warning_percent)
		if state != "ok":
			out.append({"head": l.budget_head, "description": l.description, "percent": l.percent_used, "state": state})
	return out
