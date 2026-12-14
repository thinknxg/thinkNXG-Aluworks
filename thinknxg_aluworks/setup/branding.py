"""Show thinkNXG instead of the stock Frappe / ERPNext names, logos and links.

Only values that are still the stock defaults (empty, or naming Frappe or ERPNext) are replaced, so a name or logo
the site chose for itself is never overwritten. Internal identifiers (app names, DocTypes, module paths) are untouched.
"""

import frappe

from thinknxg_aluworks.setup.brand_text import rebrand

LOGO = "/assets/thinknxg_aluworks/images/thinknxg-aluworks-logo.svg"
FOOTER = '<a href="https://thinknxg.com" target="_blank" rel="noopener">Powered by thinkNXG</a>'
SUPPORT_URL = "https://thinknxg.com/thinkdesk"
MARK = "/assets/thinknxg_aluworks/images/thinknxg-aluworks-mark.svg"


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
	("Website Settings", "favicon", MARK),
	("Website Settings", "footer_logo", LOGO),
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
	changed += rebrand_help_menu()
	if changed:
		frappe.clear_cache()
	return changed


HELP_LINKS = (  # (text found in the stock item, route, label)
	("documentation", "https://docs.thinknxg.com/thinknxgerp", None),
	("forum", "https://discuss.thinknxg.com", None),
	("report an issue", SUPPORT_URL, None),
	("support", SUPPORT_URL, None),
)


def rebrand_help_menu():
	"""The Help menu of the desk: stock Frappe entries show thinkNXG names and point at thinkNXG. Entries the site changed itself are left alone."""
	changed = []
	if not frappe.db.exists("DocType", "Navbar Item"):
		return changed
	for row in frappe.get_all("Navbar Item", filters={"parentfield": "help_dropdown"}, fields=["name", "item_label", "route", "hidden"]):
		label, route = row.item_label or "", row.route or ""
		if "frappe" not in (label + route).lower() and "erpnext" not in (label + route).lower():
			continue
		values = {"item_label": rebrand(label)}
		for key, target, _label in HELP_LINKS:
			if key in label.lower():
				values["route"] = target
				break
		else:
			if "school" in label.lower():  # Frappe's training site has no thinkNXG counterpart
				values["hidden"] = 1
			else:
				values["route"] = rebrand(route)
		frappe.db.set_value("Navbar Item", row.name, values)
		changed.append(f"Navbar Item {row.name}")
	return changed


def boot_session(bootinfo):
	"""Names shown by the desk, and the thinkNXG ERP documents each Aluworks module owns (used by public/js/thinknxg_brand.js)."""
	from thinknxg_aluworks.config.native_navigation import hidden_targets

	bootinfo.nxg_owned = {target: module for module, (_label, _kind, target) in hidden_targets()}
	bootinfo.nxg_brand = {"app": "thinkNXG ERP"}


def rebrand_email_footer(doc, method=None):
	"""before_insert of an Email Queue: the stock 'Sent via ERPNext' footer says thinkNXG ERP."""
	if doc.get("message") and "frappe.io/erpnext" in doc.message:
		doc.message = rebrand(doc.message)
