"""Database-backed quotation work: reads the approved estimate, creates the thinkNXG ERP Quotation and Sales Order."""

import frappe
from frappe import _
from frappe.utils import flt, getdate

OPENING_ITEM = "NXG-OPENING"
ESTIMATE_FIELDS = [
	"project_opening", "opening_ref", "location", "configuration", "technology", "width_mm", "height_mm", "quantity", "unit_selling", "unit_cost",
	"description",
]


def estimate_rows(estimate):
	t = frappe.qb.DocType("NXG Estimate Opening")
	q = frappe.qb.from_(t).select(*[t[f] for f in ESTIMATE_FIELDS]).where(t.parent == estimate).where(t.parenttype == "NXG Estimate").orderby(t.idx)
	return q.run(as_dict=True)


def limits():
	settings = frappe.get_cached_doc("NXG Aluworks Settings")
	return {
		"max_discount": flt(settings.max_discount_percent), "min_margin": flt(settings.min_margin_percent),
		"validity_days": int(settings.quotation_validity_days or 30),
	}


def currency_digits(company):
	"""Decimals of the Company currency, as thinkNXG ERP rounds its own Quotation (3 for OMR, 2 for AED)."""
	currency = frappe.get_cached_value("Company", company, "default_currency") if company else None
	return int(frappe.get_precision("Quotation", "total", currency=currency) or 3)


def default_tax_template(company):
	from thinknxg_aluworks.tax import service as tax

	named = tax.template_for(company, "sales")
	if named:
		return named
	return frappe.db.get_value("Sales Taxes and Charges Template", {"is_default": 1, "company": company, "disabled": 0})


def template_rows(template):
	"""The rows of a Sales Taxes and Charges Template, in order, for the VAT calculation."""
	if not template:
		return []
	t = frappe.qb.DocType("Sales Taxes and Charges")
	q = (
		frappe.qb.from_(t)
		.select(t.charge_type, t.row_id, t.rate, t.tax_amount, t.description, t.account_head, t.included_in_print_rate)
		.where(t.parent == template)
		.where(t.parenttype == "Sales Taxes and Charges Template")
		.orderby(t.idx)
	)
	return q.run(as_dict=True)


def ensure_opening_item():
	"""The one non-stock sales item that every opening line of an thinkNXG ERP quotation uses."""
	if frappe.db.exists("Item", OPENING_ITEM):
		return OPENING_ITEM
	group = "Finished Windows and Doors" if frappe.db.exists("Item Group", "Finished Windows and Doors") else "All Item Groups"
	frappe.get_doc(
		{
			"doctype": "Item", "item_code": OPENING_ITEM, "item_name": "Aluworks Fabricated Opening", "item_group": group, "stock_uom": "Nos",
			"is_stock_item": 0, "is_sales_item": 1, "is_purchase_item": 0, "include_item_in_manufacturing": 0,
			"description": "Fabricated and installed window, door or facade opening (described on each line).",
		}
	).insert(ignore_permissions=True)
	return OPENING_ITEM


def selling_price_list(currency):
	return frappe.db.get_value("Price List", {"selling": 1, "enabled": 1, "currency": currency}, order_by="creation asc")


def create_erp_quotation(doc):
	"""A submitted thinkNXG ERP Quotation carrying the NXG quotation's lines, discounts, tax template and terms."""
	item_code = ensure_opening_item()
	price_list = selling_price_list(doc.currency)
	if not price_list:
		frappe.throw(_("There is no enabled selling Price List in {0}. Create one so the thinkNXG ERP Quotation can be issued.").format(doc.currency))
	items = [
		{
			"item_code": item_code, "item_name": row.opening_ref or item_code, "description": row.description or row.opening_ref, "qty": row.quantity,
			"uom": "Nos", "price_list_rate": row.list_rate, "discount_percentage": row.discount_percent,
			"nxg_project_opening": row.project_opening, "nxg_configuration": row.configuration,
		}
		for row in doc.items
	]
	erp = frappe.get_doc(
		{
			"doctype": "Quotation", "quotation_to": doc.quotation_to, "party_name": doc.party_name, "company": doc.company, "order_type": "Sales",
			"transaction_date": doc.quotation_date, "valid_till": doc.valid_till, "currency": doc.currency, "selling_price_list": price_list,
			"price_list_currency": doc.currency, "plc_conversion_rate": 1, "conversion_rate": 1, "ignore_pricing_rule": 1,
			"taxes_and_charges": doc.taxes_and_charges, "payment_terms_template": doc.payment_terms_template, "tc_name": doc.tc_name, "terms": doc.terms,
			"apply_discount_on": "Net Total", "additional_discount_percentage": doc.additional_discount_percent, "items": items,
			"nxg_quotation": doc.name, "nxg_enquiry": doc.enquiry,
		}
	)
	erp.flags.ignore_permissions = True
	if doc.taxes_and_charges and not erp.get("taxes"):
		erp.append_taxes_from_master()  # created in code, so the template rows are not loaded by the form
	erp.insert()
	erp.submit()
	return {"name": erp.name, "total_taxes_and_charges": flt(erp.total_taxes_and_charges), "grand_total": flt(erp.grand_total)}


def cancel_erp_quotation(name):
	"""Cancel the thinkNXG ERP Quotation of a superseded or rejected version; leave it if a Sales Order already exists."""
	if not name or frappe.db.get_value("Quotation", name, "docstatus") != 1:
		return
	erp = frappe.get_doc("Quotation", name)
	erp.flags.ignore_permissions = True
	erp.cancel()


def create_sales_order(doc, delivery_date):
	"""Draft Sales Order from the thinkNXG ERP Quotation: one line per opening, linked to its approved configuration.

	A quotation addressed to a Prospect first turns the Prospect into a Customer (once); the order is made for that
	Customer. Returns (sales_order, customer)."""
	from erpnext.selling.doctype.quotation.quotation import _make_sales_order

	from thinknxg_aluworks.prospecting import service as prospecting

	customer = doc.customer
	if doc.quotation_to == "Prospect":
		customer = prospecting.convert_prospect(doc.party_name, frappe.db.get_value("NXG Enquiry", doc.enquiry, "lead"))
	so = _make_sales_order(doc.erp_quotation, ignore_permissions=True)
	so.delivery_date = delivery_date
	for row in so.items:
		row.delivery_date = delivery_date
	so.flags.ignore_permissions = True
	so.insert()
	return so.name, customer or so.customer


def check_valid(doc):
	if doc.valid_till and getdate(doc.valid_till) < getdate():
		frappe.throw(_("This quotation was valid till {0}. Create a new version.").format(doc.valid_till))
