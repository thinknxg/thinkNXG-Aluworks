import frappe
from frappe import _
from frappe.utils import cint, flt

from thinknxg_aluworks.estimation import service

APPROVER_ROLES = ("Costing Manager", "thinkNXG Administrator", "System Manager")
RATE_EDITOR_ROLES = ("Purchase Manager", "thinkNXG Administrator", "System Manager")


def _finish_masters():
	return {f.name: f for f in frappe.get_all("NXG Colour Finish", filters={"disabled": 0}, fields=["name", "finish_type", "default_rate", "default_rate_basis"], limit_page_length=0)}


@frappe.whitelist()
def default_finish_rates():
	"""A Finish Rates row for every finish that has a default rate: what a new cost sheet starts with."""
	from thinknxg_aluworks.estimation.costing import default_finish_rows

	frappe.has_permission("NXG Cost Sheet", "write", throw=True)
	return default_finish_rows(_finish_masters())


@frappe.whitelist()
def bulk_change_finish_rates(rows, mode, value=0, finish_type=None, profile_role=None, rate_basis=None, add_missing=0):
	"""Apply a bulk change to the finish rate rows passed in and return the new rows. Nothing is saved: the sheet form saves them."""
	from thinknxg_aluworks.estimation.costing import bulk_change_finish_rates as change

	frappe.has_permission("NXG Cost Sheet", "write", throw=True)
	try:
		new, summary = change(frappe.parse_json(rows) or [], _finish_masters(), mode, value, finish_type or None, profile_role or None, rate_basis or None, cint(add_missing))
	except ValueError as e:
		frappe.throw(str(e))
	return {"rows": new, **summary}


@frappe.whitelist()
def default_cost_sheet(company, estimate_date=None):
	"""Newest submitted cost sheet of the company valid on the date, with its overhead and margin."""
	frappe.has_permission("NXG Cost Sheet", "read", throw=True)
	name = service.default_cost_sheet(company, estimate_date)
	if not name:
		return None
	return frappe.db.get_value("NXG Cost Sheet", name, ["name", "currency", "overhead_percent", "margin_percent", "contingency_percent"], as_dict=True)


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
def submit_estimate(estimate):
	"""Send a Costed estimate to the approver. It is locked until it is approved or rejected."""
	doc = frappe.get_doc("NXG Estimate", estimate)
	doc.check_permission("write")
	doc.submit_for_approval()
	return doc.status


@frappe.whitelist()
def reject_estimate(estimate, reason):
	frappe.only_for(APPROVER_ROLES)
	doc = frappe.get_doc("NXG Estimate", estimate)
	doc.check_permission("write")
	doc.reject(reason)
	return doc.status


@frappe.whitelist()
def new_version(estimate, reason=None):
	"""An unsaved copy of an estimate as the next draft version; saving it recalculates everything. The source is never changed."""
	source = frappe.get_doc("NXG Estimate", estimate)
	source.check_permission("read")
	frappe.has_permission("NXG Estimate", "create", throw=True)
	doc = frappe.copy_doc(source)
	doc.status = "Draft"
	doc.version = None
	doc.estimate_date = frappe.utils.today()
	doc.revision_of = source.name
	doc.revision_reason = reason
	doc.approved_by = doc.approved_on = doc.submitted_by = doc.submitted_on = None
	doc.rejected_by = doc.rejected_on = doc.rejection_reason = None
	doc.inputs_snapshot = None
	for table in ("items", "materials", "sections", "item_costs"):
		doc.set(table, [])
	return doc


@frappe.whitelist()
def estimate_summary(estimate):
	"""The estimate summary shown on the form and used by every report: headline figures and the cost split by category."""
	doc = frappe.get_doc("NXG Estimate", estimate)
	doc.check_permission("read")
	from thinknxg_aluworks.estimation.costing import cost_breakdown

	t = doc.as_dict()
	return {
		"estimate": doc.name, "version": doc.version, "status": doc.status, "currency": doc.currency, "enquiry": doc.enquiry,
		"customer": doc.customer_name, "project": doc.project_name, "openings": doc.total_openings, "units": doc.total_units,
		"area_sqm": round(sum(flt(i.area_sqm) * i.quantity for i in doc.items), 3), "unpriced": doc.unpriced_count,
		"total_cost": flt(doc.total_cost), "total_selling": flt(doc.total_selling), "tax_percent": flt(doc.tax_percent), "total_tax": flt(doc.total_tax),
		"grand_total": flt(doc.grand_total), "margin_percent": flt(doc.margin_of_selling_percent), "breakdown": cost_breakdown(t),
		"sections": [{"section": r.section, "total_cost": flt(r.total_cost), "total_selling": flt(r.total_selling), "openings": r.openings} for r in doc.sections],
	}


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def sibling_versions(doctype, txt, searchfield, start, page_len, filters):
	"""Link query: the other versions of the same enquiry's estimate."""
	enquiry = frappe.db.get_value("NXG Estimate", (filters or {}).get("estimate"), "enquiry")
	rows = frappe.get_list(
		"NXG Estimate", filters={"enquiry": enquiry, "name": ["like", f"%{txt}%"]}, fields=["name", "version", "status"],
		order_by="version desc", limit_start=start, limit_page_length=page_len,
	)
	return [(r.name, f"v{r.version} {r.status}") for r in rows]


@frappe.whitelist()
def compare_versions(old, new):
	"""Compare two versions of the same enquiry's estimate, opening by opening, with the headline totals."""
	from thinknxg_aluworks.estimation.costing import compare_estimates

	a, b = frappe.get_doc("NXG Estimate", old), frappe.get_doc("NXG Estimate", new)
	a.check_permission("read")
	b.check_permission("read")
	if a.enquiry != b.enquiry:
		frappe.throw(_("{0} and {1} belong to different enquiries").format(old, new))
	rows = compare_estimates([i.as_dict() for i in a.items], [i.as_dict() for i in b.items])
	keys = ("total_material", "total_fabrication", "total_labour", "total_installation", "total_transport", "total_contingency", "total_overhead",
			"total_cost", "total_margin", "total_selling", "total_tax", "grand_total")
	return {"rows": rows, "totals": {k: {"old": flt(a.get(k)), "new": flt(b.get(k)), "diff": flt(b.get(k)) - flt(a.get(k))} for k in keys},
			"old": {"version": a.version, "status": a.status, "cost_sheet": a.cost_sheet}, "new": {"version": b.version, "status": b.status, "cost_sheet": b.cost_sheet,
			"reason": b.revision_reason}}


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
