"""Quotation pricing and approval rules (framework-free).

A quotation starts from the approved estimate: list rate per opening = the estimate's selling price per unit.
  net rate	= list rate x (1 - line discount %)
  line amount = net rate x quantity
  net total   = sum of line amounts
  overall discount = net total x overall discount %		  (shown as Additional Discount in thinkNXG ERP)
  total before tax = net total - overall discount
Effective discount % is measured against the list total. Margin is measured against the price actually charged:
  margin % of net = (total before tax - cost) / total before tax
A quotation needs a manager's approval when the effective discount, or any single line discount, is above the limit,
when the margin is below the minimum, or when the price is below cost. Tax is not computed here; thinkNXG ERP applies the
tax template when the thinkNXG ERP Quotation is created.
"""

import contextlib
import contextvars

DP = 3  # the default; quotations use the currency of their Company, see precision()
_DP = contextvars.ContextVar("nxg_quotation_dp", default=DP)


@contextlib.contextmanager
def precision(digits):
	"""Round money to `digits` decimals inside the block (the currency precision of the quotation's Company)."""
	token = _DP.set(int(digits))
	try:
		yield
	finally:
		_DP.reset(token)


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def r3(v):
	return round(_f(v), _DP.get())


def quotation_errors(doc):
	errors = []
	if not doc.get("items"):
		errors.append("The quotation has no openings")
	for key, label in (("additional_discount_percent", "Overall discount %"),):
		if not 0 <= _f(doc.get(key)) <= 100:
			errors.append(f"{label} must be between 0 and 100")
	for i, row in enumerate(doc.get("items") or [], 1):
		if not 0 <= _f(row.get("discount_percent")) <= 100:
			errors.append(f"Row {i}: discount % must be between 0 and 100")
	return errors


def price_quotation(items, overall_percent):
	"""Return (lines, totals). `items` carry quantity, list_rate, discount_percent and unit_cost."""
	lines = []
	for it in items:
		qty, lst, d, cost = int(_f(it.get("quantity"))), _f(it.get("list_rate")), _f(it.get("discount_percent")), _f(it.get("unit_cost"))
		lst = r3(lst)  # the rate is a price in the quotation currency, rounded before it is multiplied
		net_rate = r3(lst * (1 - d / 100.0))
		amount = r3(net_rate * qty)
		margin = round((net_rate - cost) / net_rate * 100, 2) if net_rate > 0 else 0.0
		lines.append({"net_rate": net_rate, "amount": amount, "line_margin_percent": margin, "list_amount": r3(lst * qty), "cost_amount": r3(cost * qty)})
	total_list = r3(sum(l["list_amount"] for l in lines))
	net_total = r3(sum(l["amount"] for l in lines))
	overall = r3(net_total * _f(overall_percent) / 100.0)
	after = r3(net_total - overall)
	cost = r3(sum(l["cost_amount"] for l in lines))
	totals = {
		"total_list": total_list, "line_discount_total": r3(total_list - net_total), "net_total": net_total,
		"additional_discount_amount": overall, "total_after_discount": after, "total_cost": cost,
		"effective_discount_percent": round((total_list - after) / total_list * 100, 2) if total_list > 0 else 0.0,
		"margin_percent": round((after - cost) / after * 100, 2) if after > 0 else 0.0,
	}
	return lines, totals


def approval_reasons(totals, items, max_discount, min_margin):
	"""Reasons a manager must approve. Words only, no cost figures: the Sales Executive sees them."""
	reasons = []
	if totals["total_after_discount"] < totals["total_cost"]:
		reasons.append("The price is below cost")
	elif totals["total_after_discount"] > 0 and totals["margin_percent"] < _f(min_margin):
		reasons.append("The margin is below the minimum")
	if totals["effective_discount_percent"] > _f(max_discount) + 1e-9:
		reasons.append("The total discount is above the limit")
	if any(_f(i.get("discount_percent")) > _f(max_discount) + 1e-9 for i in items):
		reasons.append("A line discount is above the limit")
	return list(dict.fromkeys(reasons))


def sync_with_estimate(current_rows, estimate_rows):
	"""Rebuild the opening rows from the estimate, keeping the discount already given to each opening."""
	kept = {r.get("project_opening"): _f(r.get("discount_percent")) for r in current_rows or []}
	typed = {r.get("project_opening"): r.get("description") for r in current_rows or [] if r.get("description")}
	out = []
	for e in estimate_rows:
		out.append({
			"project_opening": e["project_opening"], "opening_ref": e.get("opening_ref"), "location": e.get("location"),
			"configuration": e.get("configuration"), "width_mm": e.get("width_mm"), "height_mm": e.get("height_mm"),
			"quantity": e.get("quantity"), "list_rate": e.get("unit_selling"), "unit_cost": e.get("unit_cost"),
			"discount_percent": kept.get(e["project_opening"], 0.0), "description": typed.get(e["project_opening"]) or e.get("description") or describe_opening(e),
		})
	return out


def describe_opening(e):
	parts = [e.get("opening_ref"), e.get("location")]
	size = f"{_f(e.get('width_mm')):.0f} x {_f(e.get('height_mm')):.0f} mm" if e.get("width_mm") else ""
	tech = e.get("technology") or ""
	return " - ".join(p for p in (" ".join(x for x in parts if x), tech, size) if p)


def quote_units(quantity):
	return int(_f(quantity))
