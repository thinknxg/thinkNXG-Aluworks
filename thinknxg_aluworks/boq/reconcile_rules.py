"""Material reconciliation rules (framework-free): what a revised quantity means for procurement and stock."""

EPS = 1e-6
TOL = 0.01  # a Purchase Order rounds quantities to its own precision

COVERED = "Covered"
ADDITIONAL = "Additional to Request"
OVER_REQUESTED = "Over Requested"
OVER_ORDERED = "Over Ordered"
SURPLUS = "Surplus Received"
REMOVED = "Removed"
ORDER = (SURPLUS, OVER_ORDERED, OVER_REQUESTED, ADDITIONAL, COVERED, REMOVED)
EXCEPTIONS = (SURPLUS, OVER_ORDERED, OVER_REQUESTED, ADDITIONAL)


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def reconcile(boq_qty, requested, ordered, received, consumed, rate=0.0):
	"""What a BOQ row needs against what procurement and stock already did.

	The history is never changed. A reduction below what is requested, ordered or received is reported with its value so someone decides
	what to do: cancel the open part of a request, close an order, or keep the stock for another job."""
	need, requested, ordered, received, consumed, rate = _f(boq_qty), _f(requested), _f(ordered), _f(received), _f(consumed), _f(rate)
	to_request = max(need - requested, 0.0)
	over_requested = max(requested - need, 0.0)
	over_ordered = max(ordered - need, 0.0)
	surplus = max(received - need, 0.0)
	out = {
		"to_request": round(to_request, 3), "over_requested": round(over_requested, 3), "over_ordered": round(over_ordered, 3),
		"surplus_received": round(surplus, 3), "open_order": round(max(ordered - received, 0.0), 3),
		"remaining_to_receive": round(max(need - received, 0.0), 3), "remaining_to_consume": round(max(need - consumed, 0.0), 3),
		"in_stock_unused": round(max(received - consumed, 0.0), 3),
	}
	out["value_at_risk"] = round(max(over_requested, over_ordered, surplus) * rate, 2)
	out["status"] = status(out, need)
	return out


def status(figures, need=1.0):
	if _f(need) <= EPS and not (figures["over_requested"] > TOL or figures["over_ordered"] > TOL or figures["surplus_received"] > TOL):
		return REMOVED
	if figures["surplus_received"] > TOL:
		return SURPLUS
	if figures["over_ordered"] > TOL:
		return OVER_ORDERED
	if figures["over_requested"] > TOL:
		return OVER_REQUESTED
	if figures["to_request"] > TOL:
		return ADDITIONAL
	return COVERED


def revision_change(rows):
	"""Net quantity change of a BOQ row across its applied revisions: [qty_variance, ...] -> float."""
	return round(sum(_f(r) for r in rows), 3)


def totals(rows):
	"""Value at risk and counts of the rows needing attention."""
	return {"value_at_risk": round(sum(_f(r.get("value_at_risk")) for r in rows), 2),
			"exceptions": sum(1 for r in rows if r.get("status") in EXCEPTIONS)}
