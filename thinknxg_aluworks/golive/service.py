"""Database-backed go-live checks."""

import frappe

from thinknxg_aluworks.golive import rules


def _count(doctype, filters=None):
	return frappe.db.count(doctype, filters or {})


def gather():
	settings = frappe.get_cached_doc("NXG Aluworks Settings")
	from thinknxg_aluworks.setup import roles as roles_mod

	used = set(frappe.get_all("Has Role", filters={"parenttype": "User", "parent": ["not in", ["Administrator", "Guest"]]}, pluck="role", distinct=True, limit_page_length=0))
	f = {
		"product_systems": _count("NXG Product System"),
		"profiles": _count("NXG Profile Master", {"disabled": 0}),
		"layout_templates": _count("NXG Layout Template"),
		"colours": _count("NXG Colour Finish"),
		"calculation_rules": _count("NXG Calculation Rule"),
		"cost_sheets": _count("NXG Cost Sheet", {"docstatus": 1}),
		"profiles_no_item": _count("NXG Profile Master", {"disabled": 0, "item": ["is", "not set"]}),
		"hardware_no_item": _count("NXG Hardware Master", {"disabled": 0, "item": ["is", "not set"]}),
		"glass_no_item": _count("NXG Glass Specification", {"disabled": 0, "item": ["is", "not set"]}),
		"profiles_no_bar": _count("NXG Profile Master", {"disabled": 0, "standard_length_mm": ["is", "not set"]}),
		"qc_templates": {s: _count("NXG QC Template", {"stage": s, "disabled": 0}) for s in ("Fabrication", "Final")},
		"require_fabrication_qc": bool(settings.require_fabrication_qc),
		"require_final_qc": bool(settings.require_final_qc),
		"warranty_terms": _count("NXG Warranty Terms", {"disabled": 0}),
		"service_item": settings.service_item,
		"roles_without_users": [r for r in roles_mod.ROLES if r != roles_mod.ADMIN_ROLE and r not in used],
		"companies": [],
	}
	for c in frappe.get_all("Company", fields=["name", "tax_id"], limit_page_length=0):
		profile = frappe.db.get_value("NXG Tax Profile", c.name, ["country", "einvoice_scheme"], as_dict=True)
		f["companies"].append({
			"name": c.name, "tax_id": c.tax_id, "has_profile": bool(profile), "country": profile.country if profile else None, "scheme": profile.einvoice_scheme if profile else None,
			"has_default_template": bool(frappe.db.exists("Sales Taxes and Charges Template", {"company": c.name, "is_default": 1, "disabled": 0})),
			"has_warehouse": bool(frappe.db.exists("Warehouse", {"company": c.name, "is_group": 0})),
		})
	return f


def run():
	results = rules.evaluate(gather())
	return {"results": results, "summary": rules.summarise(results)}
