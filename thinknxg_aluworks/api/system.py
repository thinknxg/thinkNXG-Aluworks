import frappe
from frappe import _

import thinknxg_aluworks
from thinknxg_aluworks.utils import units


@frappe.whitelist()
def get_app_info():
	"""Versions of thinkNXG Aluworks and its platform (any logged-in user)."""
	info = {"app": "thinkNXG Aluworks", "version": thinknxg_aluworks.__version__, "frappe": frappe.__version__}
	try:
		import erpnext

		info["erpnext"] = erpnext.__version__
	except ImportError:
		info["erpnext"] = None
	return info


@frappe.whitelist()
def convert_length(value, from_unit, to_unit="mm"):
	"""Convert a length between mm, cm, m, in and ft. The server is authoritative; the JS mirror is for UX only."""
	try:
		return units.convert(value, from_unit, to_unit)
	except units.UnitError as exc:
		frappe.throw(_(str(exc)), title=_("Invalid length"))
