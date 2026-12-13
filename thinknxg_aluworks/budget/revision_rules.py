"""Budget revision rules (framework-free): line figures, spend floor, revision type, workflow, original budget per line."""

EPS = 0.005
EDITABLE = ("Draft", "Rejected")
OPEN = ("Draft", "Pending Approval")
PREPARE_ROLES = ("Project Manager", "Costing Manager", "Accounts User", "Management User")
APPROVE_ROLES = ("Management User",)
ALWAYS = ("thinkNXG Administrator", "System Manager")
REASONS = ("Client Variation", "Design Change", "Scope Addition", "Scope Omission", "Price Escalation", "Reallocation", "Contingency Release", "Other")

TRANSITIONS = {
	"submit_approval": (("Draft",), "Pending Approval"),
	"approve": (("Pending Approval",), "Applied"),
	"reject": (("Pending Approval",), "Rejected"),
	"reopen": (("Rejected",), "Draft"),
	"cancel": (("Draft", "Pending Approval", "Rejected"), "Cancelled"),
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
	if action in ("approve", "reject"):
		return bool(roles & set(APPROVE_ROLES))
	return bool(roles & set(PREPARE_ROLES))


def line_figures(current, revised, is_new=False):
	"""Change amount, change percent and change type of one line."""
	current, revised = _f(current), _f(revised)
	change = round(revised - current, 2)
	percent = round(change / current * 100, 2) if abs(current) > EPS else (100.0 if abs(change) > EPS else 0.0)
	if is_new:
		kind = "Added"
	elif abs(change) <= EPS:
		kind = "Unchanged"
	else:
		kind = "Increased" if change > 0 else "Decreased"
	return {"change_amount": change, "change_percent": percent, "change_type": kind}


def line_problem(revised, committed, actual, current=None):
	"""negative, below_spend or "": a target may not be cut below what is already committed or spent on the line.

	A line that is already overspent may stay as it is, or be raised: only lowering it below its spend is refused."""
	revised = _f(revised)
	if revised < 0:
		return "negative"
	if current is not None and revised + EPS >= _f(current):
		return ""
	if revised + EPS < _f(committed) + _f(actual):
		return "below_spend"
	return ""


def summarise(rows):
	"""current and revised total, net change, increase, decrease, percent and the type of the revision."""
	current = round(sum(_f(r.get("current_amount")) for r in rows), 2)
	revised = round(sum(_f(r.get("revised_amount")) for r in rows), 2)
	changes = [round(_f(r.get("revised_amount")) - _f(r.get("current_amount")), 2) for r in rows]
	up, down = round(sum(c for c in changes if c > 0), 2), round(-sum(c for c in changes if c < 0), 2)
	net = round(revised - current, 2)
	if up <= EPS and down <= EPS:
		kind = "No Change"
	elif abs(net) <= EPS:
		kind = "Reallocation"
	else:
		kind = "Increase" if net > 0 else "Decrease"
	return {"current_total": current, "revised_total": revised, "net_change": net, "total_increase": up, "total_decrease": down,
			"net_change_percent": round(net / current * 100, 2) if abs(current) > EPS else 0.0, "revision_type": kind}


def reason_problem(reason_category, revision_type):
	if reason_category == "Reallocation" and revision_type not in ("Reallocation", "No Change"):
		return "reallocation_not_zero"
	return ""


def original_amounts(lines, applied):
	"""{line name: the amount the line had when the budget was first approved}.

	lines: [{name, budget_amount}]; applied: [{"order": n, "rows": [{"budget_line", "current_amount", "is_new"}]}] of applied revisions.
	A line takes its amount from the first revision that changed it, else it still holds its original; an added line had none."""
	first = {}
	added = set()
	for rev in sorted(applied, key=lambda r: r["order"]):
		for r in rev["rows"]:
			name = r.get("budget_line")
			if r.get("is_new"):
				added.add(name)
			elif name and name not in first:
				first[name] = _f(r.get("current_amount"))
	return {l["name"]: (0.0 if l["name"] in added else first.get(l["name"], _f(l.get("budget_amount")))) for l in lines}
