import frappe

from thinknxg_aluworks.golive import service as golive
from thinknxg_aluworks.traceability import service


@frappe.whitelist()
def opening_trace(opening):
	"""The steps of one opening from enquiry to warranty, each with its state and document."""
	frappe.has_permission("NXG Project Opening", "read", doc=opening, throw=True)
	return service.trace(opening)


@frappe.whitelist()
def go_live_check():
	"""Run the go-live checks. Returns the results and a summary."""
	frappe.only_for(("System Manager", "Management User", "thinkNXG Administrator"))
	return golive.run()
