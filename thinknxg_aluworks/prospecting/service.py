"""Database-backed Lead and Prospect handling for enquiries and quotations. Only this module touches the CRM doctypes."""

import frappe
from frappe import _

from thinknxg_aluworks.prospecting import rules

ENQUIRY_FIELDS = ["company", "customer", "customer_name", "contact_person", "mobile_no", "email_id", "enquiry_source", "sales_representative", "lead", "prospect"]


def auto_enabled():
	value = frappe.db.get_single_value("NXG Aluworks Settings", "auto_create_prospects")
	return value is None or bool(int(value))


def party_name_of(enq):
	"""The company name of an enquiry's party: the Customer's name when one is chosen."""
	if enq.get("customer"):
		return frappe.db.get_value("Customer", enq["customer"], "customer_name") or enq.get("customer_name")
	return enq.get("customer_name")


def create_lead(enq):
	"""A new Lead for the enquiry. The enquiry never shares a Lead with another enquiry."""
	party = party_name_of(enq)
	values = rules.lead_values(enq, party)
	email = values.get("email_id")
	in_use = bool(email and frappe.db.exists("Lead", {"email_id": email}))
	allowed = bool(frappe.db.get_single_value("CRM Settings", "allow_lead_duplication_based_on_emails"))
	values, dropped = rules.drop_duplicate_email(values, in_use, allowed)
	if dropped:
		frappe.msgprint(
			_("Email {0} is already on another Lead, so the new Lead was created without it. The email stays on the enquiry.").format(dropped),
			indicator="orange", alert=True,
		)
	lead = frappe.get_doc(dict(values, doctype="Lead"))
	lead.flags.ignore_permissions = True
	lead.flags.in_nxg_prospecting = True  # the caller places the Lead in its Prospect, with the Customer in mind
	lead.insert()
	return lead.name


def find_prospect(party, customer=None):
	"""The Prospect of a company: the Customer's own, else the one named like the company."""
	if customer:
		linked = frappe.db.get_value("Customer", customer, "prospect_name")
		if linked and frappe.db.exists("Prospect", linked):
			return linked
	key = rules.prospect_key(party)
	if not key:
		return None
	if frappe.db.exists("Prospect", key):
		return key
	rows = frappe.db.sql("select name from `tabProspect` where lower(name) = %s limit 1", key.casefold())
	return rows[0][0] if rows else None


def prospect_of_lead(lead):
	return frappe.db.get_value("Prospect Lead", {"lead": lead, "parenttype": "Prospect"}, "parent")


def ensure_prospect_for_lead(lead, party=None, customer=None):
	"""Put the Lead in a Prospect (finding or creating it) and return the Prospect name. Safe to call again."""
	existing = prospect_of_lead(lead)
	if existing:
		return existing
	doc = frappe.get_doc("Lead", lead)
	party = party or doc.company_name or doc.lead_name
	name = find_prospect(party, customer)
	row = {"lead": doc.name, "lead_name": doc.lead_name, "email": doc.email_id, "mobile_no": doc.mobile_no, "lead_owner": doc.lead_owner, "status": doc.status}
	if name:
		prospect = frappe.get_doc("Prospect", name)
		prospect.append("leads", row)
	else:
		company = doc.company or frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("NXG Aluworks Settings", "default_company")
		values = rules.prospect_values(party, dict(doc.as_dict(), company=company))
		prospect = frappe.get_doc(dict(values, doctype="Prospect", leads=[row]))
	prospect.flags.ignore_permissions = True
	prospect.flags.ignore_mandatory = True
	prospect.save()
	return prospect.name


def lead_saved(doc, method=None):
	"""doc_events hook: every Lead that is saved is recorded in a Prospect."""
	if doc.flags.get("in_nxg_prospecting") or not auto_enabled():
		return
	doc.flags.in_nxg_prospecting = True
	try:
		ensure_prospect_for_lead(doc.name)
	except Exception:
		# never block saving a Lead; the Lead is picked up again the next time it is saved
		frappe.log_error(title="Aluworks: could not place Lead {0} in a Prospect".format(doc.name))
	finally:
		doc.flags.in_nxg_prospecting = False


def ensure_for_enquiry(enq):
	"""Give the enquiry its own new Lead and record that Lead in a Prospect. Returns (lead, prospect).

	`enq` is the NXG Enquiry document. Nothing changes when the enquiry already has both."""
	if not auto_enabled():
		return enq.lead, enq.prospect
	values = {k: enq.get(k) for k in ENQUIRY_FIELDS}
	lead = enq.lead
	if not lead:
		lead = create_lead(values)
	prospect = enq.prospect if enq.prospect and frappe.db.exists("Prospect", enq.prospect) else None
	prospect = prospect or ensure_prospect_for_lead(lead, party_name_of(values), enq.customer)
	return lead, prospect


def check_lead_unique(enquiry):
	"""A Lead belongs to one enquiry."""
	if not enquiry.lead:
		return
	other = frappe.db.get_value("NXG Enquiry", {"lead": enquiry.lead, "name": ["!=", enquiry.name or ""]}, "name")
	if other:
		frappe.throw(_("Lead {0} already belongs to Enquiry {1}. Every enquiry is made on its own new Lead.").format(enquiry.lead, other))


def ensure_contact(customer, enq):
	"""A Contact for the enquiry's contact person, unless the Customer already has one (thinkNXG ERP copies the Lead's)."""
	if not (enq.contact_person or enq.mobile_no or enq.email_id):
		return
	if frappe.db.exists("Dynamic Link", {"link_doctype": "Customer", "link_name": customer, "parenttype": "Contact"}):
		return
	contact = frappe.new_doc("Contact")
	contact.first_name = enq.contact_person or enq.customer_name
	if enq.email_id:
		contact.append("email_ids", {"email_id": enq.email_id, "is_primary": 1})
	if enq.mobile_no:
		contact.append("phone_nos", {"phone": enq.mobile_no, "is_primary_mobile_no": 1})
	contact.append("links", {"link_doctype": "Customer", "link_name": customer})
	contact.insert()


def convert_prospect(prospect, lead=None):
	"""Create the Customer of a Prospect (once). Mirrors thinkNXG ERP's own conversion, without needing Customer create rights.

	The Customer is linked to the Prospect, and to the Lead when the Prospect has one lead or `lead` is given."""
	existing = frappe.db.get_value("Customer", {"prospect_name": prospect}, "name")
	if existing:
		return existing
	doc = frappe.get_doc("Prospect", prospect)
	name = doc.company_name
	clash = frappe.db.get_value("Customer", {"customer_name": name}, "name")
	if clash:
		frappe.throw(_("Customer {0} already exists with the name of Prospect {1}. Choose it on the enquiry so the quotation goes to the Customer.").format(clash, prospect))
	group = doc.customer_group or frappe.db.get_single_value("Selling Settings", "customer_group") or frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
	territory = doc.territory or frappe.db.get_single_value("Selling Settings", "territory") or frappe.db.get_value("Territory", {"is_group": 0}, "name")
	values = {
		"doctype": "Customer", "customer_name": name, "customer_type": "Company", "customer_group": group, "territory": territory,
		"prospect_name": prospect,
	}
	lead = lead or (doc.leads[0].lead if len(doc.leads) == 1 else None)
	if lead and not frappe.db.exists("Customer", {"lead_name": lead}):
		values["lead_name"] = lead
	customer = frappe.get_doc(values)
	customer.flags.ignore_permissions = True
	customer.insert()
	return customer.name
