"""Rules for turning an enquiry into a Lead and finding its Prospect (framework-free).

Every enquiry has its own new Lead. Every Lead sits in exactly one Prospect (an thinkNXG ERP Prospect is one company; its
name is the company name). Leads of the same company, matched on the cleaned, case-insensitive company name, share a
Prospect; a company seen for the first time gets a new one.
"""

NAME_LIMIT = 140


def clean(value):
	return " ".join(str(value or "").split())


def prospect_key(party_name, contact_name=None):
	"""The Prospect name for a party: the company name, or the contact's name when no company is given."""
	return clean(party_name or contact_name)[:NAME_LIMIT]


def same_key(a, b):
	return clean(a).casefold() == clean(b).casefold()


def lead_values(enquiry, party_name):
	"""Field values for the new Lead of an enquiry. `enquiry` is a dict of NXG Enquiry values."""
	contact = clean(enquiry.get("contact_person")) or clean(party_name)
	values = {
		"first_name": contact,
		"company_name": clean(party_name),
		"company": enquiry.get("company"),
		"mobile_no": clean(enquiry.get("mobile_no")) or None,
		"email_id": clean(enquiry.get("email_id")) or None,
		"utm_source": enquiry.get("enquiry_source") or None,
		"lead_owner": enquiry.get("sales_representative") or None,
		"request_type": "Product Enquiry",
	}
	return {k: v for k, v in values.items() if v}


def drop_duplicate_email(values, email_in_use, duplicates_allowed):
	"""thinkNXG ERP refuses a second Lead with the same email unless CRM Settings allow it. Keep the Lead, drop the email.

	Returns (values, dropped_email). The email stays on the enquiry."""
	email = values.get("email_id")
	if email and email_in_use and not duplicates_allowed:
		return {k: v for k, v in values.items() if k != "email_id"}, email
	return values, None


def prospect_values(party_name, lead):
	"""Field values for a new Prospect created for `lead` (a dict of Lead values)."""
	values = {
		"company_name": prospect_key(party_name, lead.get("lead_name")),
		"company": lead.get("company"),
		"territory": lead.get("territory"),
		"industry": lead.get("industry"),
		"market_segment": lead.get("market_segment"),
		"no_of_employees": lead.get("no_of_employees"),
		"website": lead.get("website"),
		"prospect_owner": lead.get("lead_owner"),
	}
	return {k: v for k, v in values.items() if v}
