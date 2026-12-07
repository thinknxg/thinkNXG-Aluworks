import frappe

from thinknxg_aluworks.delivery import service


def _doc(doctype, name, ptype="write"):
	doc = frappe.get_doc(doctype, name)
	doc.check_permission(ptype)
	return doc


# ---- dispatch
@frappe.whitelist()
def create_dispatch_note(sales_order):
	"""A draft dispatch note loading every Ready opening still to be sent. Returns its name."""
	frappe.has_permission("NXG Dispatch Note", "create", throw=True)
	doc = frappe.new_doc("NXG Dispatch Note")
	doc.sales_order = sales_order
	service.fill_lines(doc)
	doc.insert()
	return doc.name


@frappe.whitelist()
def dispatch(note):
	doc = _doc("NXG Dispatch Note", note)
	service.dispatch(doc)
	return {"status": doc.status, "delivery_note": doc.delivery_note}


@frappe.whitelist()
def deliver(note, received_by):
	doc = _doc("NXG Dispatch Note", note)
	service.deliver(doc, received_by)
	return doc.status


@frappe.whitelist()
def cancel_dispatch(note):
	doc = _doc("NXG Dispatch Note", note)
	service.cancel_note(doc)
	return doc.status


# ---- installation
@frappe.whitelist()
def create_installation_job(sales_order):
	"""A job for every fully delivered opening that is not on another open job. Returns its name."""
	frappe.has_permission("NXG Installation Job", "create", throw=True)
	doc = frappe.new_doc("NXG Installation Job")
	doc.sales_order = sales_order
	service.fill_job(doc)
	doc.insert()
	return doc.name


@frappe.whitelist()
def set_install_status(job, opening, status):
	doc = _doc("NXG Installation Job", job)
	service.set_opening_status(doc, opening, status)
	return {"status": doc.status, "progress": doc.progress_percent}


@frappe.whitelist()
def add_snag(job, description, severity="Minor", opening=None):
	_doc("NXG Installation Job", job)
	return service.add_snag(job, opening, description, severity)


@frappe.whitelist()
def fix_snag(snag, resolution):
	_doc("NXG Snag", snag)
	service.move_snag(snag, "Fixed", resolution)
	return "Fixed"


@frappe.whitelist()
def close_snag(snag):
	_doc("NXG Snag", snag)
	service.move_snag(snag, "Closed")
	return "Closed"


@frappe.whitelist()
def reopen_snag(snag):
	_doc("NXG Snag", snag)
	service.move_snag(snag, "Open")
	return "Open"


@frappe.whitelist()
def hand_over(job, signatory, notes=None):
	doc = _doc("NXG Installation Job", job)
	service.hand_over(doc, signatory, notes)
	return doc.status


@frappe.whitelist()
def cancel_job(job):
	doc = _doc("NXG Installation Job", job)
	service.cancel_job(doc)
	return doc.status
