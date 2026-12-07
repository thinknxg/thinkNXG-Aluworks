"""VAT on a quotation, from a Sales Taxes and Charges Template (framework-free).

thinkNXG ERP applies the template to the net total after the overall discount. The rows are worked out in order:
  On Net Total			 rate % of the amount before tax
  On Previous Row Amount   rate % of the tax amount of the row named in row_id
  On Previous Row Total	rate % of the running total up to the row named in row_id
  On Item Quantity		 rate per unit
  Actual				   a fixed amount (shared in proportion over the lines)
A template with "included in print rate" rows is refused: the estimate prices are net, so tax must be added on top.
Money is rounded to the currency precision of the Company (3 for OMR, 2 for AED and SAR); every line's VAT is rounded so the lines add up to the total VAT exactly.
"""

from thinknxg_aluworks.quotation.pricing import _DP

DP = 3
CHARGE_TYPES = ("On Net Total", "On Previous Row Amount", "On Previous Row Total", "On Item Quantity", "Actual")


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def r3(v):
	return round(_f(v), _DP.get())


def template_errors(rows):
	errors = []
	for i, row in enumerate(rows or [], 1):
		ct = row.get("charge_type")
		if ct not in CHARGE_TYPES:
			errors.append(f"Tax row {i}: charge type '{ct}' is not supported")
		if row.get("included_in_print_rate"):
			errors.append(f"Tax row {i}: 'Included in Print Rate' is not supported on a quotation; use a template that adds tax on top")
		if ct in ("On Previous Row Amount", "On Previous Row Total"):
			ref = int(_f(row.get("row_id")))
			if not 1 <= ref < i:
				errors.append(f"Tax row {i}: the row it refers to must be an earlier row")
	return errors


def compute_taxes(rows, net_amount, total_qty=0):
	"""Return (tax_rows, total_tax). Each tax row: description, rate, amount, total (running total with tax)."""
	out = []
	for i, row in enumerate(rows or [], 1):
		ct = row.get("charge_type")
		rate = _f(row.get("rate"))
		if ct == "On Net Total":
			amount = net_amount * rate / 100.0
		elif ct == "On Previous Row Amount":
			amount = out[int(_f(row.get("row_id"))) - 1]["amount"] * rate / 100.0
		elif ct == "On Previous Row Total":
			amount = out[int(_f(row.get("row_id"))) - 1]["total"] * rate / 100.0
		elif ct == "On Item Quantity":
			amount = _f(total_qty) * rate
		else:
			amount = _f(row.get("tax_amount"))
		amount = r3(amount)
		running = r3((out[-1]["total"] if out else net_amount) + amount)
		out.append({"description": row.get("description") or row.get("account_head") or f"Tax {i}", "rate": rate if ct != "Actual" else 0.0,
					"charge_type": ct, "amount": amount, "total": running})
	return out, r3(sum(t["amount"] for t in out))


def share_over_lines(total, weights):
	"""Split `total` over lines in proportion to `weights`; the parts add up to `total` exactly."""
	weights = [max(_f(w), 0.0) for w in weights]
	base = sum(weights)
	if not weights:
		return []
	if base <= 0:
		return [r3(total)] + [0.0] * (len(weights) - 1) if total else [0.0] * len(weights)
	raw = [total * w / base for w in weights]
	parts = [r3(x) for x in raw]
	gap = r3(total - sum(parts))
	if gap:
		biggest = max(range(len(parts)), key=lambda i: weights[i])
		parts[biggest] = r3(parts[biggest] + gap)
	return parts


def vat_quotation(lines, totals, template_rows):
	"""VAT for a priced quotation.

	`lines` are the priced lines (amount, quantity), `totals` the pricing totals (total_after_discount), `template_rows`
	the rows of the Sales Taxes and Charges Template. Returns (line_extras, tax_rows, summary):
	  line_extras[i] = {"amount_after_discount", "vat_amount", "amount_with_vat", "rate_with_vat"}
	  summary = {"tax_total", "grand_total"}.
	"""
	net_after = totals["total_after_discount"]
	qty = sum(int(_f(l.get("quantity"))) for l in lines)
	tax_rows, tax_total = compute_taxes(template_rows, net_after, qty)
	# each line carries its share of the overall discount, then its share of the VAT
	amounts = [_f(l.get("amount")) for l in lines]
	net_sum = sum(amounts)
	ratio = net_after / net_sum if net_sum > 0 else 1.0
	after = [r3(a * ratio) for a in amounts]
	gap = r3(net_after - sum(after))
	if after and gap:
		after[max(range(len(after)), key=lambda i: amounts[i])] += gap
		after = [r3(a) for a in after]
	vat = share_over_lines(tax_total, after)
	extras = []
	for line, a, v in zip(lines, after, vat):
		qty_i = int(_f(line.get("quantity")))
		with_vat = r3(a + v)
		extras.append({"amount_after_discount": a, "vat_amount": v, "amount_with_vat": with_vat, "rate_with_vat": r3(with_vat / qty_i) if qty_i else 0.0})
	return extras, tax_rows, {"tax_total": tax_total, "grand_total": r3(net_after + tax_total)}


def vat_matches(ours, erp, tolerance=0.01):
	return abs(_f(ours) - _f(erp)) <= tolerance
