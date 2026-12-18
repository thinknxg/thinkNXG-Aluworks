"""Creates the Gulf Extrusions calculation rules. Run after the profile library is loaded:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_rules.load

One rule per system and panel type, tied to the system's series. A rule you already have for the same system, series
and panel type (active) is left alone, so edits are never overwritten. Returns what was created and skipped.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.setup.gulf_rules_data import CHECK_NOTE, RULES


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "skipped": 0, "missing_profiles": []}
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
