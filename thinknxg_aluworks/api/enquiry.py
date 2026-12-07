import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc

from thinknxg_aluworks.prospecting import service as prospecting


@frappe.whitelist()
def make_site_survey(source_name, target_doc=None):
	"""Create a (draft, unsaved) Site Survey from an Enquiry. Used by open_mapped_doc."""
	frappe.has_permission("NXG Enquiry", "read", source_name, throw=True)

	def post(source, target):
		target.company = source.company

	doc = get_mapped_doc(
		"NXG Enquiry",
		source_name,
		{"NXG Enquiry": {"doctype": "NXG Site Survey", "field_map": {"name": "enquiry"}}},
		target_doc,
		post,
	)
	return doc


@frappe.whitelist()
def make_customer(enquiry):
	"""Create a Customer (and a Contact) from the enquiry, link both, and return the Customer name."""
	enq = frappe.get_doc("NXG Enquiry", enquiry)
	enq.check_permission("write")
	if enq.customer:
		frappe.throw(_("Enquiry {0} is already linked to Customer {1}").format(enq.name, enq.customer))
	if not frappe.has_permission("Customer", "create"):
		frappe.throw(_("You do not have permission to create Customers"), frappe.PermissionError)
	if enq.prospect:
		# the Prospect becomes the Customer, as it does when a quotation to the Prospect is accepted
		name = prospecting.convert_prospect(enq.prospect, enq.lead)
		prospecting.ensure_contact(name, enq)
		enq.db_set("customer", name)
		return name
	group = frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value(
		"Customer Group", {"is_group": 0}, "name"
	)
	territory = frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value(
		"Territory", {"is_group": 0}, "name"
	)
	customer = frappe.get_doc(
		{
			"doctype": "Customer", "customer_name": enq.customer_name, "customer_type": "Company",
			"customer_group": group, "territory": territory, "lead_name": enq.lead or None,
		}
	).insert()
	if enq.contact_person or enq.mobile_no or enq.email_id:
		contact = frappe.new_doc("Contact")
		contact.first_name = enq.contact_person or enq.customer_name
		if enq.email_id:
			contact.append("email_ids", {"email_id": enq.email_id, "is_primary": 1})
		if enq.mobile_no:
			contact.append("phone_nos", {"phone": enq.mobile_no, "is_primary_mobile_no": 1})
		contact.append("links", {"link_doctype": "Customer", "link_name": customer.name})
		contact.insert()
	enq.db_set("customer", customer.name)
	return customer.name


@frappe.whitelist()
def create_enquiry_from_lead(lead):
	"""Create a draft NXG Enquiry from a Lead (the Lead form button calls this)."""
	frappe.has_permission("Lead", "read", lead, throw=True)
	lead_doc = frappe.get_doc("Lead", lead)
	existing = frappe.db.get_value("NXG Enquiry", {"lead": lead}, "name")
	if existing:
		frappe.throw(_("Lead {0} already has Enquiry {1}").format(lead, existing))
	company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
		"NXG Aluworks Settings", "default_company"
	)
	enq = frappe.new_doc("NXG Enquiry")
	enq.update(
		{
			"company": company, "lead": lead,
			"customer_name": lead_doc.company_name or lead_doc.lead_name,
			"contact_person": lead_doc.lead_name, "mobile_no": lead_doc.mobile_no or lead_doc.phone,
			"email_id": lead_doc.email_id, "enquiry_source": lead_doc.utm_source,
			"sales_representative": lead_doc.lead_owner or frappe.session.user,
		}
	)
	return enq
