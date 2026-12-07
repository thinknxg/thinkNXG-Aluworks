"""GCC VAT set-up rules (framework-free).

The rates below are the standard rates as this release was written. They are defaults you can change on the Tax Profile;
confirm them with your accountant before you rely on them.
"""

COUNTRIES = {
	"Oman": {"rate": 5.0, "scheme": "Oman Fawtara", "short": "OM"},
	"United Arab Emirates": {"rate": 5.0, "scheme": "UAE PINT AE", "short": "UAE"},
	"Saudi Arabia": {"rate": 15.0, "scheme": "KSA ZATCA", "short": "KSA"},
	"Bahrain": {"rate": 10.0, "scheme": "Bahrain", "short": "BH"},
}


def defaults(country):
	"""The default rate and e-invoice scheme of a supported country, or None."""
	return COUNTRIES.get(country)


def pct(rate):
	return f"{float(rate):g}%"


def template_plan(rate):
	"""The templates a company needs: key, title, tax rate, description of the tax row."""
	return [
		{"key": "standard", "title": f"VAT {pct(rate)}", "rate": float(rate), "description": f"VAT {pct(rate)}"},
		{"key": "zero", "title": "VAT 0% Zero-rated", "rate": 0.0, "description": "VAT 0% (zero-rated)"},
		{"key": "exempt", "title": "VAT Exempt", "rate": 0.0, "description": "VAT exempt"},
	]


def purchase_plan(rate):
	return [{"key": "purchase", "title": f"Input VAT {pct(rate)}", "rate": float(rate), "description": f"Input VAT {pct(rate)}"}]


def rate_problem(rate):
	try:
		r = float(rate)
	except (TypeError, ValueError):
		return "The VAT rate must be a number"
	if r < 0 or r > 100:
		return "The VAT rate must be between 0 and 100"
	return None
