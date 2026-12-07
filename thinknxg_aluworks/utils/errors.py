def throw_if_errors(errors, title="Validation Error"):
	"""Raise a single frappe.ValidationError listing every message in `errors`."""
	if not errors:
		return
	import frappe
	from frappe import _

	frappe.throw("<br>".join(_(e) for e in errors), title=_(title))
