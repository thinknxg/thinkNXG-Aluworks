"""BOQ revision rules (framework-free): row classification, quantity split, variation maths, workflow."""

EPS = 1e-6
EDITABLE = ("Draft", "Rejected")
OPEN = ("Draft", "Pending Approval")
PREPARE_ROLES = ("Project Manager", "Purchase Manager", "Design Engineer", "Management User")
APPROVE_ROLES = ("Management User", "Purchase Manager")
ALWAYS = ("thinkNXG Administrator", "System Manager")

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


def amount(qty, rate):
	return round(_f(qty) * _f(rate), 2)


def split_quantity(shortage, new_qty, whole_uom=False):
	"""(shortage, additional, quantity) a row holds for a wanted quantity.

	The shortage comes from the Material Requirements and is kept while the wanted quantity covers it; a smaller wanted quantity
	lowers the shortage part, so the BOQ never asks for more than was wanted. A whole-number unit rounds the extra part up."""
	import math

	shortage, new_qty = _f(shortage), _f(new_qty)
	if new_qty + EPS < shortage:
		return round(new_qty, 3), 0.0, round(new_qty, 3)
	extra = new_qty - shortage
	extra = float(math.ceil(extra - EPS)) if whole_uom else round(extra, 3)
	return round(shortage, 3), max(extra, 0.0), round(shortage + max(extra, 0.0), 3)


def classify(row):
	"""Added, Modified, Removed or Unchanged. row: {boq_row, remove, old_qty, new_qty, old_rate, new_rate}."""
	if not row.get("boq_row"):
		return "Added"
	if row.get("remove"):
		return "Removed"
	if abs(_f(row.get("new_qty")) - _f(row.get("old_qty"))) > EPS or abs(_f(row.get("new_rate")) - _f(row.get("old_rate"))) > EPS:
		return "Modified"
	return "Unchanged"


def row_figures(row):
	"""The new amount and the three variations of a row; a removed row has nothing new."""
	kind = row.get("change_type") or classify(row)
	new_qty = 0.0 if kind == "Removed" else _f(row.get("new_qty"))
	new_rate = _f(row.get("new_rate"))
	new_amount = 0.0 if kind == "Removed" else amount(new_qty, new_rate)
	return {"new_amount": new_amount, "qty_variance": round(new_qty - _f(row.get("old_qty")), 3),
			"rate_variance": round(new_rate - _f(row.get("old_rate")), 4), "amount_variance": round(new_amount - _f(row.get("old_amount")), 2)}


def summarise(rows):
	"""Totals of a revision: previous and revised total, net, positive and negative variation, percentage and counts by change type."""
	previous = round(sum(_f(r.get("old_amount")) for r in rows), 2)
	revised = round(sum(_f(r.get("new_amount")) for r in rows), 2)
	variances = [round(_f(r.get("new_amount")) - _f(r.get("old_amount")), 2) for r in rows]
	net = round(revised - previous, 2)
	counts = {k: sum(1 for r in rows if r.get("change_type") == k) for k in ("Added", "Modified", "Removed", "Unchanged")}
	return {"previous_total": previous, "revised_total": revised, "net_variation": net,
			"positive_variation": round(sum(v for v in variances if v > 0), 2), "negative_variation": round(-sum(v for v in variances if v < 0), 2),
			"variation_percent": round(net / previous * 100, 2) if abs(previous) > EPS else 0.0,
			"added_count": counts["Added"], "modified_count": counts["Modified"], "removed_count": counts["Removed"], "unchanged_count": counts["Unchanged"]}


def removal_problem(requested_qty):
	"""A row that already has Material Requests cannot be removed: reduce its quantity instead and let the reconciliation deal with the rest."""
	return _f(requested_qty) > EPS
