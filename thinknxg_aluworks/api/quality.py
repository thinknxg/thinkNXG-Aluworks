import frappe

from thinknxg_aluworks.quality import service


@frappe.whitelist()
def create_inspection(production_order, project_opening, stage):
	"""The open inspection of an opening at a stage, made from the template when there is none. Returns its name."""
	frappe.has_permission("NXG QC Inspection", "create", throw=True)
	return service.create_inspection(production_order, project_opening, stage)


@frappe.whitelist()
def complete_inspection(inspection):
	doc = frappe.get_doc("NXG QC Inspection", inspection)
	doc.check_permission("write")
	doc.save()  # keeps what the inspector typed on the form
	return {"status": service.complete_inspection(doc), "failed": doc.failed_checks}
