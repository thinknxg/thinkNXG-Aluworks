"""Bill of quantities rules (framework-free): what may be fetched, row quantities, rate choice, refresh differences."""

import math

EPS = 1e-6
RATE_ORDER = ("Last Purchase Rate", "Valuation Rate", "Item Price", "Cost Sheet")
OPEN_STATES = ("Draft", "Pending Review", "Pending Approval", "Approved", "Material Request Created", "Partially Procured", "Completed")
EDITABLE = ("Draft", "Pending Review")
RECEIPT_TOL = 0.01  # a Purchase Order rounds quantities to its own precision, so 3.625 can become 3.62


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def fetchable(shortage, requested):
	"""Quantity a requirement still needs purchased: its shortage less what was already requested."""
	return round(max(_f(shortage) - _f(requested), 0.0), 3)


def whole(qty, whole_uom):
	qty = round(_f(qty), 6)
	return float(math.ceil(qty - EPS)) if whole_uom else round(qty, 3)


def row_qty(shortage, additional):
	return round(_f(shortage) + _f(additional), 3)


def row_amount(qty, rate):
	return round(_f(qty) * _f(rate), 2)


def source_type(shortage, additional, has_sources):
	"""Requirement when the row is only the shortage, Mixed when extra quantity sits on it, Manual Addition when no requirement feeds it."""
	if not has_sources or _f(shortage) <= EPS:
		return "Manual Addition"
	return "Mixed" if _f(additional) > EPS else "Material Requirement"


def pick_rate(candidates):
	"""candidates: {source: rate}. The first source in RATE_ORDER with a positive rate wins; (0, "") when none has one."""
	for src in RATE_ORDER:
		if _f(candidates.get(src)) > 0:
			return round(_f(candidates[src]), 4), src
	return 0.0, ""


def row_rate(rate, rate_source, previous_rate, previous_source, looked_up):
	"""Keep a typed rate (marked Manual); keep an automatic rate that was not touched; otherwise take the looked-up one.

	looked_up is (rate, source). A rate the user changed away from the automatic one becomes Manual and is never overwritten."""
	rate = _f(rate)
	if rate > 0 and rate_source == "Manual":
		return rate, "Manual"
	if rate > 0 and previous_source and abs(rate - _f(previous_rate)) > 1e-9:
		return rate, "Manual"
	if rate > 0 and not previous_source and not rate_source:
		return rate, "Manual"
	if rate > 0 and rate_source:
		return rate, rate_source
	return looked_up


def totals(rows):
	qty = sum(_f(r.get("boq_qty")) for r in rows)
	amount = sum(_f(r.get("amount")) for r in rows)
	unpriced = sum(1 for r in rows if _f(r.get("boq_qty")) > EPS and _f(r.get("rate")) <= 0)
	return {"total_items": len(rows), "total_qty": round(qty, 3), "total_amount": round(amount, 2), "unpriced_items": unpriced}


PREPARE_ROLES = ("Design Engineer", "Project Manager", "Purchase Manager", "Management User")
REVIEW_ROLES = ("Project Manager", "Management User")
APPROVE_ROLES = ("Management User",)
LIMITED_APPROVE_ROLES = ("Purchase Manager",)
MR_ROLES = ("Purchase Manager", "Management User")
ALWAYS = ("thinkNXG Administrator", "System Manager")

TRANSITIONS = {
	"submit_review": (("Draft",), "Pending Review"),
	"send_approval": (("Pending Review",), "Pending Approval"),
	"approve": (("Pending Approval",), "Approved"),
	"reject": (("Pending Review", "Pending Approval"), "Rejected"),
	"reopen": (("Rejected",), "Draft"),
	"revise": (("Approved",), "Draft"),
	"cancel": (("Draft", "Pending Review", "Pending Approval", "Approved", "Rejected"), "Cancelled"),
}
MR_STATES = ("Approved", "Material Request Created", "Partially Procured", "Completed")


def next_status(status, action):
	"""The status an action leads to, or None when the action is not allowed from here."""
	allowed, target = TRANSITIONS.get(action, ((), None))
	return target if status in allowed else None


def may(action, roles, total=0.0, limit=0.0):
	"""Whether a user holding `roles` may take the action. The Purchase Manager approves only up to the limit (0 means no limit is set)."""
	roles = set(roles)
	if roles & set(ALWAYS):
		return True
	if action in ("submit_review", "reopen", "revise", "cancel"):
		return bool(roles & set(PREPARE_ROLES))
	if action == "send_approval":
		return bool(roles & set(REVIEW_ROLES))
	if action in ("approve", "reject"):
		if roles & set(APPROVE_ROLES):
			return True
		if action == "reject":
			return bool(roles & set(REVIEW_ROLES))
		return bool(roles & set(LIMITED_APPROVE_ROLES)) and _f(limit) > 0 and _f(total) <= _f(limit) + EPS
	if action == "create_mr":
		return bool(roles & set(MR_ROLES))
	return False


def to_request(boq_qty, live_requested):
	"""Quantity a row may still put on a Material Request; cancelled requests no longer count."""
	return round(max(_f(boq_qty) - _f(live_requested), 0.0), 3)


def procurement_status(boq_qty, requested, ordered, received):
	if _f(received) >= _f(boq_qty) - RECEIPT_TOL and _f(boq_qty) > 0:
		return "Received"
	if _f(received) > EPS:
		return "Partially Received"
	if _f(ordered) > EPS:
		return "Ordered"
	if _f(requested) > EPS:
		return "Requested"
	return "Not Requested"


def boq_status(current, rows):
	"""Status of an approved BOQ from its rows' procurement; other statuses are set by the workflow, not by procurement."""
	if current not in MR_STATES:
		return current
	live = [r for r in rows if _f(r.get("boq_qty")) > EPS]
	if not live:
		return current
	if all(_f(r.get("received_qty")) >= _f(r.get("boq_qty")) - RECEIPT_TOL for r in live):
		return "Completed"
	if any(_f(r.get("received_qty")) > EPS for r in live):
		return "Partially Procured"
	if any(_f(r.get("requested_qty")) > EPS for r in live):
		return "Material Request Created"
	return "Approved"


def refresh_diff(sources, latest):
	"""What a re-fetch would change.

	sources: {key: fetched_qty} already in the BOQ; latest: {key: fetchable_now}. A key is (requirement, requirement_item).
	Returns [{"key", "status", "old", "new"}] with status new, changed or removed; unchanged keys are left out."""
	out = []
	for key, new in latest.items():
		old = _f(sources.get(key))
		if key not in sources:
			if _f(new) > EPS:
				out.append({"key": key, "status": "new", "old": 0.0, "new": round(_f(new), 3)})
		elif abs(_f(new) - old) > 1e-6:
			out.append({"key": key, "status": "removed" if _f(new) <= EPS else "changed", "old": round(old, 3), "new": round(_f(new), 3)})
	for key, old in sources.items():
		if key not in latest and _f(old) > EPS:
			out.append({"key": key, "status": "removed", "old": round(_f(old), 3), "new": 0.0})
	return out
