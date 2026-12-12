"""Bill of quantities rules (framework-free): what may be fetched, row quantities, rate choice, refresh differences."""

import math

EPS = 1e-6
RATE_ORDER = ("Last Purchase Rate", "Valuation Rate", "Item Price", "Cost Sheet")
OPEN_STATES = ("Draft", "Pending Review", "Pending Approval", "Approved", "Material Request Created", "Partially Procured", "Completed")
EDITABLE = ("Draft", "Pending Review")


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
