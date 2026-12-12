import frappe
from frappe import _

APPROVER_ROLES = ("Sales Manager", "thinkNXG Administrator", "System Manager")


def _doc(quotation, ptype="write"):
	doc = frappe.get_doc("NXG Quotation", quotation)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def create_quotation(enquiry):
	"""An unsaved quotation for the enquiry's approved estimate."""
	frappe.has_permission("NXG Quotation", "create", throw=True)
	frappe.has_permission("NXG Enquiry", "read", enquiry, throw=True)
	estimate = frappe.db.get_value("NXG Enquiry", enquiry, "active_estimate")
	if not estimate:
		frappe.throw(_("Enquiry {0} has no approved estimate yet. Approve an estimate first.").format(enquiry))
	return {"enquiry": enquiry, "estimate": estimate}


@frappe.whitelist()
def create_quotation_from_estimate(estimate, another=0):
	"""Details for a new (unsaved) quotation from an approved estimate. When quotations already exist for it, they are listed
	first so the user decides on a further one on purpose; nothing is created or changed here."""
	frappe.has_permission("NXG Quotation", "create", throw=True)
	frappe.has_permission("NXG Estimate", "read", estimate, throw=True)
	est = frappe.db.get_value("NXG Estimate", estimate, ["enquiry", "status", "company"], as_dict=True)
	if not est:
		frappe.throw(_("Estimate {0} was not found").format(estimate))
	if est.status != "Approved":
		frappe.throw(_("Estimate {0} is {1}. Only an approved estimate can be quoted.").format(estimate, est.status))
	existing = frappe.get_all(
		"NXG Quotation", {"estimate": estimate, "status": ["not in", ["Rejected", "Expired", "Superseded"]]}, ["name", "status"], order_by="creation"
	)
	if existing and not frappe.utils.cint(another):
		return {"existing": existing}
	enq = frappe.db.get_value("NXG Enquiry", est.enquiry, ["customer_name", "project_name"], as_dict=True) or {}
	return {"values": {"enquiry": est.enquiry, "estimate": estimate, "company": est.company, "customer_name": enq.get("customer_name"), "project_name": enq.get("project_name")}}


@frappe.whitelist()
def request_approval(quotation):
	doc = _doc(quotation)
	doc.request_approval()
	return doc.status


@frappe.whitelist()
def approve_quotation(quotation):
	frappe.only_for(APPROVER_ROLES)
	doc = _doc(quotation)
	doc.approve()
	return doc.status


@frappe.whitelist()
def issue_quotation(quotation):
	doc = _doc(quotation)
	doc.issue()
	return {"status": doc.status, "erp_quotation": doc.erp_quotation}


@frappe.whitelist()
def accept_quotation(quotation, delivery_date=None):
	doc = _doc(quotation)
	return {"sales_order": doc.accept(delivery_date)}


@frappe.whitelist()
def reject_quotation(quotation, reason=None, remarks=None):
	doc = _doc(quotation)
	doc.reject(reason, remarks)
	return doc.status


@frappe.whitelist()
def new_version(quotation):
	"""An unsaved copy as the next version; it is re-priced from the approved estimate when saved."""
	source = _doc(quotation, "read")
	frappe.has_permission("NXG Quotation", "create", throw=True)
	doc = frappe.copy_doc(source)
	for key in ("erp_quotation", "sales_order", "approved_by", "approved_on", "lost_reason", "lost_remarks", "version", "valid_till", "erp_grand_total"):
		doc.set(key, None)
	doc.status = "Draft"
	doc.estimate = frappe.db.get_value("NXG Enquiry", source.enquiry, "active_estimate") or source.estimate
	doc.quotation_date = frappe.utils.today()
	return doc
