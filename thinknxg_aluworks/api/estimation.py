import frappe
from frappe import _
from frappe.utils import flt

from thinknxg_aluworks.estimation import service

APPROVER_ROLES = ("Costing Manager", "thinkNXG Administrator", "System Manager")
RATE_EDITOR_ROLES = ("Purchase Manager", "thinkNXG Administrator", "System Manager")


@frappe.whitelist()
def default_cost_sheet(company, estimate_date=None):
	"""Newest submitted cost sheet of the company valid on the date, with its overhead and margin."""
	frappe.has_permission("NXG Cost Sheet", "read", throw=True)
	name = service.default_cost_sheet(company, estimate_date)
	if not name:
		return None
	return frappe.db.get_value("NXG Cost Sheet", name, ["name", "currency", "overhead_percent", "margin_percent"], as_dict=True)


@frappe.whitelist()
def fetch_conversion_rate(cost_sheet, estimate_date=None):
	"""Exchange rate from the cost sheet currency to the company currency on the date (0 when none is recorded)."""
	frappe.has_permission("NXG Cost Sheet", "read", cost_sheet, throw=True)
	sheet = frappe.db.get_value("NXG Cost Sheet", cost_sheet, ["company", "currency"], as_dict=True)
	company_currency = frappe.get_cached_value("Company", sheet.company, "default_currency")
	return {
		"rate": service.exchange_rate(sheet.currency, company_currency, estimate_date or frappe.utils.today()),
		"from_currency": sheet.currency, "to_currency": company_currency,
	}


@frappe.whitelist()
def approve_estimate(estimate):
	frappe.only_for(APPROVER_ROLES)
	doc = frappe.get_doc("NXG Estimate", estimate)
	doc.check_permission("write")
	doc.approve()
	return doc.status


@frappe.whitelist()
def new_version(estimate):
	"""An unsaved copy of an estimate as the next draft version; saving it recalculates everything."""
	source = frappe.get_doc("NXG Estimate", estimate)
	source.check_permission("read")
	frappe.has_permission("NXG Estimate", "create", throw=True)
	doc = frappe.copy_doc(source)
	doc.status = "Draft"
	doc.version = None
	doc.approved_by = doc.approved_on = None
	doc.set("items", [])
	doc.set("materials", [])
	return doc


@frappe.whitelist()
def fill_missing_rates(cost_sheet):
	"""Add a row for every profile, hardware item and glass specification that has none, using the reference rate on its master.

	The master rates carry no currency; they are assumed to be in this sheet's currency. Check them before submitting.
	"""
	frappe.only_for(RATE_EDITOR_ROLES)
	doc = frappe.get_doc("NXG Cost Sheet", cost_sheet)
	doc.check_permission("write")
	if doc.docstatus != 0:
		frappe.throw(_("Only a draft cost sheet can be changed"))
	have = {(r.rate_for, r.profile or r.hardware or r.glass_specification or r.item) for r in doc.rates}
	added = 0
	for p in frappe.get_all("NXG Profile Master", filters={"disabled": 0}, fields=["name", "purchase_rate_per_metre", "purchase_rate_per_kg"], limit_page_length=0):
		if ("Profile", p.name) in have:
			continue
		if flt(p.purchase_rate_per_metre) > 0:
			doc.append("rates", {"rate_for": "Profile", "profile": p.name, "rate_basis": "Per Metre", "rate": p.purchase_rate_per_metre})
		elif flt(p.purchase_rate_per_kg) > 0:
			doc.append("rates", {"rate_for": "Profile", "profile": p.name, "rate_basis": "Per Kg", "rate": p.purchase_rate_per_kg})
		else:
			continue
		added += 1
	for h in frappe.get_all("NXG Hardware Master", filters={"disabled": 0}, fields=["name", "purchase_rate"], limit_page_length=0):
		if ("Hardware", h.name) not in have and flt(h.purchase_rate) > 0:
			doc.append("rates", {"rate_for": "Hardware", "hardware": h.name, "rate_basis": "Each", "rate": h.purchase_rate})
			added += 1
	for g in frappe.get_all("NXG Glass Specification", filters={"disabled": 0}, fields=["name", "purchase_rate_per_sqm"], limit_page_length=0):
		if ("Glass", g.name) not in have and flt(g.purchase_rate_per_sqm) > 0:
			doc.append("rates", {"rate_for": "Glass", "glass_specification": g.name, "rate_basis": "Per m2", "rate": g.purchase_rate_per_sqm})
			added += 1
	if added:
		doc.save()
	return {"added": added}
