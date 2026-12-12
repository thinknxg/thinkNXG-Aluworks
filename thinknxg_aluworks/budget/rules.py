"""Project budget rules (framework-free): workflow, line maths, grouping of BOQ rows, merging regenerated lines."""

EPS = 1e-6
EDITABLE = ("Draft", "Pending Review")
ACTIVE = ("Draft", "Pending Review", "Pending Approval", "Approved")
PREPARE_ROLES = ("Project Manager", "Costing Manager", "Accounts User", "Management User")
REVIEW_ROLES = ("Accounts User", "Management User")
APPROVE_ROLES = ("Management User",)
ALWAYS = ("thinkNXG Administrator", "System Manager")
OTHER_MATERIALS = "Other materials"

TRANSITIONS = {
	"submit_review": (("Draft",), "Pending Review"),
	"send_approval": (("Pending Review",), "Pending Approval"),
	"approve": (("Pending Approval",), "Approved"),
	"reject": (("Pending Review", "Pending Approval"), "Rejected"),
	"reopen": (("Rejected",), "Draft"),
	"revise": (("Approved",), "Draft"),
	"close": (("Approved",), "Closed"),
	"cancel": (("Draft", "Pending Review", "Pending Approval", "Approved", "Rejected"), "Cancelled"),
}


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def next_status(status, action):
	allowed, target = TRANSITIONS.get(action, ((), None))
	return target if status in allowed else None


def may(action, roles):
	roles = set(roles)
	if roles & set(ALWAYS):
		return True
	if action in ("submit_review", "reopen", "revise", "cancel", "close"):
		return bool(roles & set(PREPARE_ROLES))
	if action == "send_approval":
		return bool(roles & set(REVIEW_ROLES))
	if action == "approve":
		return bool(roles & set(APPROVE_ROLES))
	if action == "reject":
		return bool(roles & set(REVIEW_ROLES))
	return False


def line_balance(budget, committed, actual):
	return round(_f(budget) - _f(committed) - _f(actual), 2)


def percent_used(budget, committed, actual):
	"""Share of a budget already committed or spent; 0 when the budget is 0 and nothing is used, 100+ when something is used against no budget."""
	used = _f(committed) + _f(actual)
	if _f(budget) <= EPS:
		return 0.0 if used <= EPS else 100.0
	return round(used / _f(budget) * 100.0, 2)


def totals(lines):
	budget = sum(_f(l.get("budget_amount")) for l in lines)
	committed = sum(_f(l.get("committed_amount")) for l in lines)
	actual = sum(_f(l.get("actual_amount")) for l in lines)
	return {"total_budget": round(budget, 2), "total_committed": round(committed, 2), "total_actual": round(actual, 2),
			"total_balance": line_balance(budget, committed, actual)}


ESTIMATE_HEADS = (
	# (estimate field, head, category, line description)
	("total_fabrication", "Fabrication", "Labour", "Fabrication"),
	("total_labour", "Labour", "Labour", "Labour"),
	("total_installation", "Installation", "Installation", "Installation"),
	("total_transport", "Transport", "Transport", "Transport"),
	("total_overhead", "Overheads", "Overheads", "Overhead"),
	("total_contingency", "Contingency", "Other", "Contingency"),
)


def estimate_lines(estimate):
	"""[(head, category, description, amount)] from an estimate's cost totals; zero amounts are left out. Materials come from the BOQ, not from here."""
	out = []
	for field, head, category, description in ESTIMATE_HEADS:
		amount = round(_f(estimate.get(field)), 2)
		if amount > EPS:
			out.append((head, category, description, amount))
	return out


def group_amounts(rows, key="item_group"):
	"""{group: amount} of BOQ rows, in first-seen order; rows without a group go to 'Other materials'."""
	out = {}
	for r in rows:
		g = (r.get(key) or "").strip() or OTHER_MATERIALS
		out[g] = round(out.get(g, 0.0) + _f(r.get("amount")), 2)
	return out


def merge_lines(existing, generated, source="BOQ"):
	"""Regenerated lines replace the lines of a budget that came from the same source (BOQ or Estimate); lines of any other source are never touched.

	existing: list of dicts with source, description, budget_amount, committed_amount, actual_amount.
	generated: {description: amount}. A BOQ line that vanished is dropped, or zeroed when cost is already booked on it.
	Returns (lines, changes) where changes lists (description, old, new)."""
	out, changes, seen = [], [], set()
	for line in existing:
		if line.get("source") != source:
			out.append(dict(line))
			continue
		desc = line.get("description")
		if desc in generated:
			new = round(_f(generated[desc]), 2)
			seen.add(desc)
			if abs(new - _f(line.get("budget_amount"))) > EPS:
				changes.append((desc, _f(line.get("budget_amount")), new))
			out.append({**line, "budget_amount": new})
		elif _f(line.get("committed_amount")) + _f(line.get("actual_amount")) > EPS:
			changes.append((desc, _f(line.get("budget_amount")), 0.0))
			out.append({**line, "budget_amount": 0.0})
		else:
			changes.append((desc, _f(line.get("budget_amount")), 0.0))
	for desc, amount in generated.items():
		if desc not in seen:
			changes.append((desc, 0.0, round(_f(amount), 2)))
			out.append({"source": source, "description": desc, "budget_amount": round(_f(amount), 2)})
	return out, changes


def distribute(amount, weights):
	"""Split an amount over lines in proportion to their weights (their budgets). All-zero weights put everything on the first line. The parts add up to the amount."""
	n = len(weights)
	if n == 0:
		return []
	total = sum(max(_f(w), 0.0) for w in weights)
	if total <= EPS:
		return [round(_f(amount), 2)] + [0.0] * (n - 1)
	parts = [round(_f(amount) * max(_f(w), 0.0) / total, 2) for w in weights]
	parts[-1] = round(_f(amount) - sum(parts[:-1]), 2)
	return parts


def head_state(percent, warn_percent):
	if _f(percent) > 100.0 + EPS:
		return "over"
	if _f(percent) >= _f(warn_percent) - EPS and _f(warn_percent) > 0:
		return "warning"
	return "ok"


def check_purchase(head_budget, head_used, new_amount, warn_percent, action, can_override):
	"""What a Purchase Order of new_amount does to a head. Returns (outcome, percent_after) with outcome ok, warn or block."""
	after = _f(head_used) + _f(new_amount)
	percent = percent_used(head_budget, after, 0)
	if _f(new_amount) <= EPS:
		return "ok", percent
	state = "over" if (_f(head_budget) <= EPS and after > EPS) else head_state(percent, warn_percent)
	if state == "over":
		return ("warn" if (action != "Block" or can_override) else "block"), percent
	return ("warn" if state == "warning" else "ok"), percent
