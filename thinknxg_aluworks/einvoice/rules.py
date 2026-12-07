"""E-invoice readiness checks and a neutral invoice payload (framework-free).

This does not sign, encode or send anything. It checks that the data a country's scheme asks for is present and
consistent, and lays it out in one plain structure that your e-invoicing app can map to its own format.
The checks are deliberately limited to what can be checked without the scheme's own validator; passing them does not
mean the scheme will accept the invoice.
"""

TOLERANCE = 0.05
UBL_TYPE = {"invoice": "380", "credit_note": "381"}


def _f(v):
	try:
		return float(v or 0)
	except (TypeError, ValueError):
		return 0.0


def digits(value):
	return "".join(ch for ch in str(value or "") if ch.isdigit())


def tax_id_problem(scheme, value, who):
	raw = str(value or "").strip()
	if not raw:
		return f"{who} tax registration number is missing"
	if scheme == "UAE PINT AE" and (len(digits(raw)) != 15 or digits(raw) != raw.replace(" ", "")):
		return f"{who} tax registration number must be 15 digits"
	if scheme == "KSA ZATCA":
		d = digits(raw)
		if len(d) != 15 or d != raw.replace(" ", "") or d[0] != "3" or d[-1] != "3":
			return f"{who} VAT number must be 15 digits starting and ending with 3"
	return None


def line_tax_rate(tax_rows, item_tax_rate=None):
	"""The VAT rate that applies to a line. tax_rows: [{account_head, rate, charge_type}]; item_tax_rate: {account_head: rate}."""
	rate = 0.0
	override = item_tax_rate or {}
	for t in tax_rows:
		if t.get("charge_type") != "On Net Total":
			continue
		head = t.get("account_head")
		rate += _f(override[head]) if head in override else _f(t.get("rate"))
	return rate


def unsupported_taxes(tax_rows):
	"""Tax rows that cannot be shown per line (anything but On Net Total)."""
	return [t.get("description") or t.get("account_head") or "tax" for t in tax_rows if t.get("charge_type") != "On Net Total"]


def tax_summary(lines):
	"""VAT by rate: [{rate, taxable, tax}] in rate order."""
	groups = {}
	for l in lines:
		g = groups.setdefault(round(_f(l.get("tax_rate")), 4), {"taxable": 0.0, "tax": 0.0})
		g["taxable"] += _f(l.get("net"))
		g["tax"] += _f(l.get("tax_amount"))
	return [{"rate": r, "taxable": round(g["taxable"], 2), "tax": round(g["tax"], 2)} for r, g in sorted(groups.items())]


def readiness(scheme, inv):
	"""Problems that stop this invoice being handed over. An empty list means ready."""
	p = []
	if not inv.get("invoice_no"):
		p.append("The invoice has no number")
	if not inv.get("posting_date"):
		p.append("The invoice has no date")
	if not inv.get("currency"):
		p.append("The invoice has no currency")
	if scheme in (None, "", "None"):
		p.append("This company has no e-invoice scheme. Set one on its Tax Profile.")
	seller = tax_id_problem(scheme, inv.get("seller_tax_id"), "The company's")
	if seller:
		p.append(seller)
	if not inv.get("buyer_name"):
		p.append("The customer has no name")
	if scheme in ("UAE PINT AE", "KSA ZATCA") and not inv.get("seller_address"):
		p.append("The company has no address on the invoice")
	if scheme == "KSA ZATCA" and not inv.get("buyer_address") and inv.get("buyer_is_business"):
		p.append("A business customer needs an address on the invoice")
	if inv.get("buyer_is_business") and scheme in ("UAE PINT AE", "KSA ZATCA"):
		buyer = tax_id_problem(scheme, inv.get("buyer_tax_id"), "The customer's")
		if buyer:
			p.append(buyer)
	lines = inv.get("lines") or []
	if not lines:
		p.append("The invoice has no lines")
	for i, l in enumerate(lines, 1):
		if not (l.get("description") or "").strip():
			p.append(f"Line {i} has no description")
		if l.get("tax_rate") is None:
			p.append(f"Line {i} has no VAT rate")
	for name in inv.get("unsupported_taxes") or []:
		p.append(f"Tax row '{name}' is not charged on the net total, so VAT cannot be shown per line")
	net = sum(_f(l.get("net")) for l in lines)
	tax = sum(_f(l.get("tax_amount")) for l in lines)
	if abs(net - _f(inv.get("net_total"))) > TOLERANCE:
		p.append(f"Line totals ({net:.2f}) differ from the invoice net total ({_f(inv.get('net_total')):.2f})")
	if abs(tax - _f(inv.get("tax_total"))) > TOLERANCE:
		p.append(f"VAT on the lines ({tax:.2f}) differs from the invoice VAT ({_f(inv.get('tax_total')):.2f})")
	if abs(_f(inv.get("net_total")) + _f(inv.get("tax_total")) - _f(inv.get("grand_total"))) > TOLERANCE:
		p.append("Net total plus VAT does not equal the grand total")
	return p


def build_payload(scheme, inv):
	"""One neutral structure for the invoice, to be mapped by the e-invoicing app."""
	lines = inv.get("lines") or []
	return {
		"scheme": scheme,
		"invoice": {
			"number": inv.get("invoice_no"), "issue_date": str(inv.get("posting_date") or ""),
			"due_date": str(inv.get("due_date") or ""), "currency": inv.get("currency"),
			"type_code": UBL_TYPE["credit_note" if inv.get("is_return") else "invoice"],
		},
		"seller": {"name": inv.get("seller_name"), "tax_id": inv.get("seller_tax_id"), "address": inv.get("seller_address"), "country": inv.get("seller_country")},
		"buyer": {"name": inv.get("buyer_name"), "tax_id": inv.get("buyer_tax_id"), "address": inv.get("buyer_address"), "is_business": bool(inv.get("buyer_is_business"))},
		"lines": [
			{"position": i, "description": l.get("description"), "quantity": _f(l.get("qty")), "unit_price": _f(l.get("rate")),
			 "net": round(_f(l.get("net")), 2), "tax_rate": _f(l.get("tax_rate")), "tax_amount": round(_f(l.get("tax_amount")), 2)}
			for i, l in enumerate(lines, 1)
		],
		"tax_summary": tax_summary(lines),
		"totals": {"net": round(_f(inv.get("net_total")), 2), "tax": round(_f(inv.get("tax_total")), 2), "grand": round(_f(inv.get("grand_total")), 2)},
	}
