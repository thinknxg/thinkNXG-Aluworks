"""Creates the Gulf Extrusions calculation rules. Run after the profile library is loaded:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_rules.load

One rule per system and panel type, tied to the system's series. A rule you already have for the same system, series
and panel type (active) is left alone, so edits are never overwritten. Returns what was created and skipped.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.setup.gulf_extrusions import ensure_accessories
from thinknxg_aluworks.setup.gulf_rules_data import CHECK_NOTE, CORRECTIONS, RULES


def _rule_names(key, applies_to):
	meta = SYSTEM_BY_KEY[key]
	system = meta["system_name"]
	series = f"{system}-{meta['series_code']}"
	return system, series, frappe.db.get_value("NXG Calculation Rule", {"product_system": system, "product_series": series, "applies_to": applies_to, "disabled": 0})


@frappe.whitelist()
def add_missing_lines():
	"""Add the lines a newer version of the rules has and your rules do not yet have.

	Appends accessory lines whose item the rule does not use, and profile lines whose profile code the rule does not use,
	plus any constant the rule lacks (for example fly_screen). A line or constant you have edited is left alone, and nothing is removed. New rules made by load() already include everything.
	Returns how many lines were added.
	"""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	ensure_accessories()
	added = 0
	for key, rules in RULES.items():
		for applies_to, constants, lines in rules:
			system, series, name = _rule_names(key, applies_to)
			if not name:
				continue
			doc = frappe.get_doc("NXG Calculation Rule", name)
			have = {c.constant_name for c in doc.constants}
			new_constants = [(n, v) for n, v in constants if n not in have]
			items = {l.item for l in doc.lines if l.component_kind == "Accessory"}
			codes = {l.profile_code for l in doc.lines if l.component_kind == "Profile"}
			before = added
			for line in lines:
				if line["component_kind"] == "Accessory" and line["item"] not in items:
					items.add(line["item"])
				elif line["component_kind"] == "Profile" and line["profile_code"] not in codes:
					codes.add(line["profile_code"])
				else:
					continue
				doc.append("lines", dict(line))
				added += 1
			if added > before or new_constants:
				for n, v in new_constants:
					doc.append("constants", {"constant_name": n, "value": v, "description": "Typical value, confirm with Gulf Extrusions"})
				doc.save(ignore_permissions=True)
	frappe.db.commit()
	return added


@frappe.whitelist()
def correct_rules():
	"""Apply the corrections a newer version made to rules you already have (see CORRECTIONS in gulf_rules_data).

	A correction changes a line only when the line still has exactly the values an earlier version generated, so a line
	you edited is left alone. Safe to run again: a corrected line no longer matches. Returns how many lines changed.
	"""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	changed = 0
	for fix in CORRECTIONS:
		_system, _series, name = _rule_names(fix["system"], fix["applies_to"])
		if not name:
			continue
		doc = frappe.get_doc("NXG Calculation Rule", name)
		hits = [l for l in doc.lines if all((l.get(k) or "") == v for k, v in fix["match"].items())]
		if len(hits) != 1:
			continue
		hits[0].update(fix["set"])
		doc.save(ignore_permissions=True)
		changed += 1
	frappe.db.commit()
	return changed


@frappe.whitelist()
def add_accessory_lines():
	"""The name used since 1.38.0; does the same as add_missing_lines."""
	return add_missing_lines()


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
