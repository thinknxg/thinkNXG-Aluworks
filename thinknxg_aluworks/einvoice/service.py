"""Database-backed e-invoice records: facts of a Sales Invoice, readiness, and hand-over to your e-invoicing app."""

import json

import frappe
from frappe import _
from frappe.utils import now_datetime

from thinknxg_aluworks.einvoice import rules


def invoice_facts(name):
	inv = frappe.get_doc("Sales Invoice", name)
	scheme = frappe.db.get_value("NXG Tax Profile", inv.company, "einvoice_scheme")
	rows = [{"charge_type": t.charge_type, "account_head": t.account_head, "rate": t.rate, "description": t.description} for t in inv.taxes]
	lines = []
	for it in inv.items:
		try:
			override = json.loads(it.item_tax_rate) if it.item_tax_rate else {}
		except ValueError:
			override = {}
		rate = rules.line_tax_rate(rows, override)
		net = float(it.net_amount if it.net_amount is not None else it.amount or 0)
		lines.append({"description": it.description or it.item_name, "qty": it.qty, "rate": it.net_rate if it.net_rate is not None else it.rate, "net": net, "tax_rate": rate, "tax_amount": round(net * rate / 100, 2)})
	company = frappe.get_cached_value("Company", inv.company, ["company_name", "tax_id", "country"], as_dict=True)
	buyer_type = frappe.db.get_value("Customer", inv.customer, "customer_type")
	facts = {
		"invoice_no": inv.name, "posting_date": inv.posting_date, "due_date": inv.due_date, "currency": inv.currency, "is_return": bool(inv.is_return),
		"seller_name": company.company_name, "seller_tax_id": company.tax_id, "seller_country": company.country,
		"seller_address": inv.get("company_address_display") or inv.get("company_address"),
		"buyer_name": inv.customer_name, "buyer_tax_id": inv.get("tax_id"), "buyer_address": inv.get("address_display") or inv.get("customer_address"),
		"buyer_is_business": buyer_type == "Company",
		"lines": lines, "unsupported_taxes": rules.unsupported_taxes(rows),
		"net_total": inv.net_total, "tax_total": inv.total_taxes_and_charges, "grand_total": inv.grand_total,
	}
	return scheme, facts, inv


def prepare(sales_invoice):
	"""Create or refresh the record of a Sales Invoice. Returns its name."""
	if not frappe.db.exists("Sales Invoice", sales_invoice):
		frappe.throw(_("Sales Invoice {0} was not found").format(sales_invoice))
	name = frappe.db.get_value("NXG EInvoice Record", {"sales_invoice": sales_invoice})
	doc = frappe.get_doc("NXG EInvoice Record", name) if name else frappe.new_doc("NXG EInvoice Record")
	if doc.status == "Handed Over":
		frappe.throw(_("This invoice has already been handed over. Issue a credit note for corrections."))
	scheme, facts, inv = invoice_facts(sales_invoice)
	problems = rules.readiness(scheme, facts)
	doc.sales_invoice, doc.company, doc.customer_name = sales_invoice, inv.company, inv.customer_name
	doc.country = facts.get("seller_country")
	doc.scheme = scheme or "None"
	doc.problems = "\n".join(problems)
	doc.status = "Not Ready" if problems else "Ready"
	doc.payload = json.dumps(rules.build_payload(scheme, facts), indent=1, default=str)
	doc.flags.ignore_permissions = True
	if doc.is_new():
		doc.insert()
	else:
		doc.save()
	return doc.name


def handlers():
	"""Dotted paths of the e-invoicing handlers other apps registered under the nxg_einvoice_handlers hook."""
	return list(frappe.get_hooks("nxg_einvoice_handlers") or [])


def _ready_to_send(doc):
	if doc.status == "Handed Over":
		frappe.throw(_("Already handed over"))
	if frappe.db.get_value("Sales Invoice", doc.sales_invoice, "docstatus") != 1:
		frappe.throw(_("Submit Sales Invoice {0} before handing it over").format(doc.sales_invoice))
	prepare(doc.sales_invoice)
	doc.reload()
	if doc.status != "Ready":
		frappe.throw(_("The invoice is not ready:<br>{0}").format((doc.problems or "").replace("\n", "<br>")), title=_("E-invoice not ready"))


def hand_over(doc, handler=None):
	"""Pass the payload to a registered handler. The handler returns a reference string or a dict with 'reference'."""
	_ready_to_send(doc)
	available = handlers()
	if not available:
		frappe.throw(_("No e-invoicing app has registered a handler. Use Mark as Handed Over after sending the data yourself."))
	if handler is None:
		if len(available) > 1:
			frappe.throw(_("Choose a handler: {0}").format(", ".join(available)))
		handler = available[0]
	if handler not in available:
		frappe.throw(_("{0} is not a registered handler").format(handler))
	result = frappe.get_attr(handler)(json.loads(doc.payload), doc.name)
	reference = result.get("reference") if isinstance(result, dict) else result
	_mark(doc, handler, reference)


def mark_handed_over(doc, reference):
	_ready_to_send(doc)
	if not (reference or "").strip():
		frappe.throw(_("Enter the reference your e-invoicing app gave this invoice"))
	_mark(doc, "Manual", reference.strip())


def _mark(doc, handler, reference):
	doc.status, doc.handler, doc.external_reference, doc.handed_over_on = "Handed Over", handler, reference, now_datetime()
	doc.flags.ignore_permissions = True
	doc.save()


def invoice_cancelled(doc, method=None):
	"""Hook: a handed-over invoice cannot be cancelled; any other record is removed with it."""
	name = frappe.db.get_value("NXG EInvoice Record", {"sales_invoice": doc.name}, ["name", "status"], as_dict=True)
	if not name:
		return
	if name.status == "Handed Over":
		frappe.throw(_("{0} was handed over to your e-invoicing app. Issue a credit note instead of cancelling it.").format(doc.name))
	frappe.delete_doc("NXG EInvoice Record", name.name, ignore_permissions=True, force=True)
