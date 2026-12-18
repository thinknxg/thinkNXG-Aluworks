"""Creates the Gulf Extrusions calculation rules. Run after the profile library is loaded:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_rules.load

One rule per system and panel type, tied to the system's series. A rule you already have for the same system, series
and panel type (active) is left alone, so edits are never overwritten. Returns what was created and skipped.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.setup.gulf_extrusions import ensure_accessories
from thinknxg_aluworks.setup.gulf_rules_data import CHECK_NOTE, RULES


def _rule_names(key, applies_to):
	meta = SYSTEM_BY_KEY[key]
	system = meta["system_name"]
	series = f"{system}-{meta['series_code']}"
	return system, series, frappe.db.get_value("NXG Calculation Rule", {"product_system": system, "product_series": series, "applies_to": applies_to, "disabled": 0})


@frappe.whitelist()
def add_accessory_lines():
	"""Add the gasket, cleat and hardware lines to rules you already loaded before they had them.

	Only appends: a rule line you have edited or removed is left alone, and an accessory item the rule already uses is not
	added again. New rules made by load() already include these lines. Returns how many lines were added.
	"""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	ensure_accessories()
	added = 0
	for key, rules in RULES.items():
		for applies_to, _constants, lines in rules:
			system, series, name = _rule_names(key, applies_to)
			if not name:
				continue
			doc = frappe.get_doc("NXG Calculation Rule", name)
			have = {l.item for l in doc.lines if l.component_kind == "Accessory"}
			before = added
			for line in lines:
				if line["component_kind"] == "Accessory" and line["item"] not in have:
					doc.append("lines", dict(line))
					have.add(line["item"])
					added += 1
			if added > before:
				doc.save(ignore_permissions=True)
	frappe.db.commit()
	return added


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "skipped": 0, "missing_profiles": []}
	ensure_accessories()
	for key, rules in RULES.items():
		meta = SYSTEM_BY_KEY[key]
		system = meta["system_name"]
		series = f"{system}-{meta['series_code']}"
		if not frappe.db.exists("NXG Product Series", series):
			frappe.throw(f"Load the profile library first (bench execute thinknxg_aluworks.setup.gulf_extrusions.load): series {series} is missing")
		for applies_to, constants, lines in rules:
			for line in lines:
				code = line.get("profile_code")
				if code and not frappe.db.exists("NXG Profile Master", {"profile_code": code, "product_series": series, "disabled": 0}):
					result["missing_profiles"].append(f"{code} in {series}")
			if frappe.db.exists("NXG Calculation Rule", {"product_system": system, "product_series": series, "applies_to": applies_to, "disabled": 0}):
				result["skipped"] += 1
				continue
			frappe.get_doc({
				"doctype": "NXG Calculation Rule", "rule_name": f"{system} {applies_to}", "product_system": system, "product_series": series,
				"applies_to": applies_to, "description": CHECK_NOTE, "lines": lines,
				"constants": [{"constant_name": n, "value": v, "description": "Typical value, confirm with Gulf Extrusions"} for n, v in constants],
			}).insert(ignore_permissions=True)
			result["created"] += 1
	frappe.db.commit()
	return result
