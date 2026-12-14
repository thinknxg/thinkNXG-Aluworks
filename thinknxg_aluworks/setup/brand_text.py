"""The one list of product names shown to people (never used for package names, DocTypes or identifiers)."""

# longest first, so "Frappe Framework" is not turned into "thinkNXG Framework" by the shorter rule and then again
REPLACEMENTS = (
	("Frappe Framework", "thinkNXG Framework"),
	("Frappe Cloud", "thinkNXG Cloud"),
	("Frappe HR", "thinkNXG HR"),
	("ERPNext", "thinkNXG ERP"),
	("Frappe", "thinkNXG"),
)

# links in stock help text and e-mail footers -> thinkNXG
LINKS = (
	("https://frappe.io/erpnext", "https://thinknxg.com"),
	("https://frappe.io/support", "https://thinknxg.com/thinkdesk"),
	("https://discuss.frappe.io", "https://discuss.thinknxg.com"),
	("https://docs.frappe.io/erpnext", "https://docs.thinknxg.com/thinknxgerp"),
	("https://docs.frappe.io/framework", "https://docs.thinknxg.com/thinknxgframework"),
	("https://frappe.io", "https://thinknxg.com"),
)


def rebrand(text):
	"""`text` with the stock product names and links replaced."""
	if not text:
		return text
	for old, new in LINKS:
		text = text.replace(old, new)
	for old, new in REPLACEMENTS:
		text = text.replace(old, new)
	return text
