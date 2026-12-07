import frappe

from thinknxg_aluworks.einvoice import service as einvoice
from thinknxg_aluworks.tax import service as tax


@frappe.whitelist()
def setup_company(company, country=None, rate=None):
	"""Create the VAT accounts, templates and Tax Profile of a company. Safe to run again."""
	frappe.only_for(("Accounts Manager", "System Manager"))
	return tax.setup_company(company, country, rate)


@frappe.whitelist()
def prepare_einvoice(sales_invoice):
	frappe.has_permission("Sales Invoice", "read", doc=sales_invoice, throw=True)
	frappe.has_permission("NXG EInvoice Record", "create", throw=True)
	return einvoice.prepare(sales_invoice)


def _record(name):
	doc = frappe.get_doc("NXG EInvoice Record", name)
	doc.check_permission("write")
	return doc


@frappe.whitelist()
def recheck_einvoice(record):
	doc = _record(record)
	return {"name": einvoice.prepare(doc.sales_invoice)}


@frappe.whitelist()
def einvoice_handlers():
	return einvoice.handlers()


@frappe.whitelist()
def hand_over_einvoice(record, handler=None):
	doc = _record(record)
	einvoice.hand_over(doc, handler or None)
	return {"status": doc.status, "reference": doc.external_reference}


@frappe.whitelist()
def mark_einvoice_handed_over(record, reference):
	doc = _record(record)
	einvoice.mark_handed_over(doc, reference)
	return doc.status
