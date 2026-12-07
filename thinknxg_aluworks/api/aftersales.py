import frappe

from thinknxg_aluworks.aftersales import service


def _doc(doctype, name, ptype="write"):
	doc = frappe.get_doc(doctype, name)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def issue_warranties(job):
	"""Issue the warranties of a handed-over installation job. Returns the names made."""
	doc = _doc("NXG Installation Job", job, "read")
	frappe.has_permission("NXG Warranty", "create", throw=True)
	if doc.status != "Completed":
		frappe.throw(frappe._("Hand the job over before issuing warranties"))
	return service.issue_for_job(doc)


@frappe.whitelist()
def void_warranty(warranty, reason):
	service.void_warranty(_doc("NXG Warranty", warranty), reason)
	return "Void"


@frappe.whitelist()
def create_service_request(warranty, component, description, priority="Medium"):
	frappe.has_permission("NXG Service Request", "create", throw=True)
	doc = frappe.get_doc({"doctype": "NXG Service Request", "warranty": warranty, "component": component, "description": description, "priority": priority})
	doc.insert()
	return doc.name


@frappe.whitelist()
def set_service_status(request, status, resolution=None):
	doc = _doc("NXG Service Request", request)
	service.set_status(doc, status, resolution)
	return doc.status


@frappe.whitelist()
def schedule_visit(request, visit_date, technician=None):
	doc = _doc("NXG Service Request", request)
	service.schedule_visit(doc, visit_date, technician)
	return doc.status


@frappe.whitelist()
def create_service_invoice(request):
	doc = _doc("NXG Service Request", request)
	frappe.has_permission("Sales Invoice", "create", throw=True)
	return service.invoice(doc)
