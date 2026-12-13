"""Budget variance rules (framework-free): original and revised budget, variance, forecast, alert level."""

EPS = 0.011  # a cent of rounding when line amounts are added up
ON_TRACK, NEAR, FORECAST, OVER = "On track", "Near limit", "Forecast overrun", "Over budget"
ALERTS = (ON_TRACK, NEAR, FORECAST, OVER)


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def original_budget(total_budget, revisions):
	"""The total the budget had when it was first approved: the "total before" of its first revision, else its current total."""
	rows = sorted((r for r in (revisions or []) if r.get("revision_no") is not None), key=lambda r: r.get("revision_no") or 0)
	return _f(rows[0].get("total_before")) if rows else _f(total_budget)


def variance(revised, actual):
	"""Revised budget minus actual expenditure. Negative means the project has spent more than its budget."""
	return round(_f(revised) - _f(actual), 2)


def variance_percent(revised, actual):
	"""Variance as a share of the revised budget; 0 when there is no budget."""
	return round(variance(revised, actual) / _f(revised) * 100, 2) if abs(_f(revised)) > EPS else 0.0


def _etc(budget, committed, actual, percent_complete):
	remaining = max(_f(budget) - _f(actual) - _f(committed), 0.0)
	left = min(max(100.0 - _f(percent_complete), 0.0), 100.0) / 100.0
	return _f(committed) + remaining * left


def estimate_to_complete(budget, committed, actual, percent_complete=0):
	"""Cost still to come: what is committed on open orders, plus the uncommitted rest of the budget scaled by the work still to do.

	The rest of the budget is budget - actual - committed (never below zero); the work still to do is 100 - percent complete.
	"""
	return round(_etc(budget, committed, actual, percent_complete), 2)


def forecast_at_completion(actual, etc):
	return round(_f(actual) + _f(etc), 2)


def alert(revised, actual, committed, forecast, warning_percent=80):
	"""The attention level of a project, head or category, from the worst condition that applies."""
	revised = _f(revised)
	if _f(actual) > revised + EPS:
		return OVER
	if _f(forecast) > revised + EPS:
		return FORECAST
	if revised > EPS and (_f(actual) + _f(committed)) / revised * 100 >= _f(warning_percent or 80) - EPS:
		return NEAR
	return ON_TRACK


def needs_attention(level):
	return level != ON_TRACK


def line_metrics(line, percent_complete):
	budget, committed, actual = _f(line.get("budget_amount")), _f(line.get("committed_amount")), _f(line.get("actual_amount"))
	return {"budget": budget, "committed": committed, "actual": actual, "etc": _etc(budget, committed, actual, percent_complete)}


def summarise(parts, warning_percent=80):
	"""One result row from a list of line_metrics dicts (and their original budget, when known)."""
	revised = round(sum(p["budget"] for p in parts), 2)
	committed = round(sum(p["committed"] for p in parts), 2)
	actual = round(sum(p["actual"] for p in parts), 2)
	etc = round(sum(p["etc"] for p in parts), 2)
	forecast = forecast_at_completion(actual, etc)
	level = alert(revised, actual, committed, forecast, warning_percent)
	return {
		"revised_budget": revised, "committed": committed, "actual": actual, "variance": variance(revised, actual),
		"variance_percent": variance_percent(revised, actual), "estimate_to_complete": etc, "forecast": forecast,
		"forecast_variance": variance(revised, forecast), "alert": level, "over_budget": 1 if level == OVER else 0,
		"overrun": round(max(actual - revised, 0.0), 2), "needs_attention": 1 if needs_attention(level) else 0,
	}


def month_key(date_value):
	"""YYYY-MM of a date, or of an ISO date string."""
	return str(date_value)[:7]


def cumulative(rows, key="actual"):
	"""Adds a running total of `key`, in the order given."""
	total = 0.0
	out = []
	for r in rows:
		total = round(total + _f(r.get(key)), 2)
		out.append({**r, "cumulative_" + key: total})
	return out
