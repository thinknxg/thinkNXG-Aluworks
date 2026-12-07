"""Database-backed VAT set-up: accounts, templates and the Tax Profile of a Company."""

import frappe
from frappe import _

from thinknxg_aluworks.tax import rules


def template_for(company, kind="sales"):
	"""The standard template the company's Tax Profile names, else the company's default sales template."""
	field = {"sales": "sales_template", "purchase": "purchase_template", "zero": "zero_rated_template", "exempt": "exempt_template"}[kind]
	named = frappe.db.get_value("NXG Tax Profile", company, field)
	if named:
		return named
	if kind == "sales":
		return frappe.db.get_value("Sales Taxes and Charges Template", {"is_default": 1, "company": company, "disabled": 0})
	return None


def _account(company, name):
	existing = frappe.db.get_value("Account", {"company": company, "account_name": name, "is_group": 0})
	if existing:
		return existing
	parent = frappe.db.get_value("Account", {"company": company, "account_name": "Duties and Taxes", "is_group": 1})
	if not parent:
		frappe.throw(_("Company {0} has no 'Duties and Taxes' account group. Create the VAT accounts, put them on the Tax Profile and run the set-up again.").format(company))
	acc = frappe.get_doc({"doctype": "Account", "account_name": name, "parent_account": parent, "company": company, "account_type": "Tax", "is_group": 0})
	acc.insert(ignore_permissions=True)
	return acc.name


def _template(doctype, company, title, rows, default=False):
	existing = frappe.db.get_value(doctype, {"title": title, "company": company})
	if existing:
		return existing, False
	doc = frappe.get_doc({"doctype": doctype, "title": title, "company": company, "is_default": 1 if default else 0, "taxes": rows})
	doc.insert(ignore_permissions=True)
	return doc.name, True


def setup_company(company, country=None, rate=None):
	"""Create (or complete) the Tax Profile, the VAT accounts and the VAT templates of a company. Safe to run again."""
	if not frappe.db.exists("Company", company):
		frappe.throw(_("Company {0} was not found").format(company))
	country = country or frappe.db.get_value("Company", company, "country")
	base = rules.defaults(country)
	if not base:
		frappe.throw(_("{0} is not one of the supported countries ({1})").format(country, ", ".join(rules.COUNTRIES)))
	rate = base["rate"] if rate in (None, "") else float(rate)
	problem = rules.rate_problem(rate)
	if problem:
		frappe.throw(problem)
	prof = frappe.get_doc("NXG Tax Profile", company) if frappe.db.exists("NXG Tax Profile", company) else frappe.new_doc("NXG Tax Profile")
	prof.company, prof.country, prof.vat_rate = company, country, rate
	if not prof.einvoice_scheme or prof.einvoice_scheme == "None":
		prof.einvoice_scheme = base["scheme"]
	prof.output_account = prof.output_account or _account(company, "VAT Output")
	prof.input_account = prof.input_account or _account(company, "VAT Input")
	has_default = frappe.db.exists("Sales Taxes and Charges Template", {"company": company, "is_default": 1})
	created = []
	for spec in rules.template_plan(rate):
		rows = [{"charge_type": "On Net Total", "account_head": prof.output_account, "description": spec["description"], "rate": spec["rate"]}]
		name, new = _template("Sales Taxes and Charges Template", company, spec["title"], rows, default=(spec["key"] == "standard" and not has_default))
		field = {"standard": "sales_template", "zero": "zero_rated_template", "exempt": "exempt_template"}[spec["key"]]
		if not prof.get(field):
			prof.set(field, name)
		if new:
			created.append(name)
	for spec in rules.purchase_plan(rate):
		rows = [{"category": "Total", "add_deduct_tax": "Add", "charge_type": "On Net Total", "account_head": prof.input_account, "description": spec["description"], "rate": spec["rate"]}]
		name, new = _template("Purchase Taxes and Charges Template", company, spec["title"], rows)
		if not prof.purchase_template:
			prof.purchase_template = name
		if new:
			created.append(name)
	prof.flags.ignore_permissions = True
	if prof.is_new():
		prof.insert()
	else:
		prof.save()
	return {"profile": prof.name, "created": created}
