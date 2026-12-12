import frappe
from frappe import _


@frappe.whitelist()
def revise_survey(survey):
	"""Revise a submitted Site Survey: cancel it and open an amended draft in one step. The openings stay Superseded until the revision is submitted."""
	doc = frappe.get_doc("NXG Site Survey", survey)
	doc.check_permission("cancel")
	frappe.has_permission("NXG Site Survey", "create", throw=True)
	if doc.docstatus != 1:
		frappe.throw(_("Only a submitted site survey can be revised"))
	doc.cancel()
	revised = frappe.copy_doc(doc)
	revised.docstatus = 0
	revised.amended_from = doc.name
	revised.insert()
	frappe.msgprint(_("{0} was cancelled. Change the measurements in {1} and submit it to update the project openings.").format(doc.name, revised.name), alert=True)
	return revised.name
