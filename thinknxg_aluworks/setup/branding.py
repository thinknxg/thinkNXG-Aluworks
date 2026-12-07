"""Show thinkNXG instead of the stock Frappe / ERPNext names, logos and links.

Only values that are still the stock defaults (empty, or naming Frappe or ERPNext) are replaced, so a name or logo
the site chose for itself is never overwritten. Internal identifiers (app names, DocTypes, module paths) are untouched.
"""

import frappe

LOGO = "/assets/thinknxg_aluworks/images/thinknxg-aluworks-logo.svg"
FOOTER = '<a href="https://thinknxg.com" target="_blank" rel="noopener">Powered by thinkNXG</a>'
SUPPORT_URL = "https://thinknxg.com/thinkdesk"


def is_stock(value):
	"""True when `value` is empty or still names Frappe or ERPNext."""
	text = (value or "").strip().lower()
	return not text or "frappe" in text or "erpnext" in text


# (DocType, field, new value)
SINGLE_VALUES = (
	("Website Settings", "app_name", "thinkNXG"),
	("Website Settings", "app_logo", LOGO),
	("Website Settings", "splash_image", LOGO),
	("Website Settings", "footer_powered", FOOTER),
	("System Settings", "app_name", "thinkNXG ERP"),
	("Navbar Settings", "app_logo", LOGO),
)


def apply():
	"""Idempotent. Returns the list of values it changed."""
	changed = []
	for doctype, fieldname, value in SINGLE_VALUES:
		if not frappe.get_meta(doctype).has_field(fieldname):
			continue
		current = frappe.db.get_single_value(doctype, fieldname)
		if is_stock(current) and current != value:
			frappe.db.set_single_value(doctype, fieldname, value)
			changed.append(f"{doctype}.{fieldname}")
	for name in frappe.get_all("Navbar Item", filters={"item_label": ["like", "%Frappe%"]}, pluck="name"):
		label, route = frappe.db.get_value("Navbar Item", name, ["item_label", "route"])
		frappe.db.set_value("Navbar Item", name, {"item_label": label.replace("Frappe", "thinkNXG"), "route": SUPPORT_URL if "frappe" in (route or "").lower() else route})
		changed.append(f"Navbar Item {name}")
	if changed:
		frappe.clear_cache()
	return changed
