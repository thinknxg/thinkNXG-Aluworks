"""Creates a Hardware Master for each Gulf Extrusions operating hardware piece:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_hardware.load

Run after gulf_extrusions.load. Each master is linked to the Item the calculation rules already use, so quantities and
rules are unchanged; the calculator looks up the rating by that Item. A master that already exists is left as it is
(your rating is never overwritten); only an empty Item link is filled in. The catalogues give no load ratings, so the
Rated Sash Weight is 0 (not known, no warning) until you enter it.
"""

import frappe

from thinknxg_aluworks.setup.gulf_extrusions import ensure_accessories
from thinknxg_aluworks.setup.gulf_hardware_data import BRAND, HARDWARE, RATINGS, item_code


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	ensure_accessories()
	result = {"created": 0, "skipped": 0, "linked": 0, "rated": 0}
	for ref, name, hw_type, usage in HARDWARE:
		masters = frappe.get_all("NXG Hardware Master", filters={"hardware_code": ref}, fields=["name", "item", "max_sash_weight_kg", "colour_finish"])
		existing = next((m for m in masters if not m.colour_finish), None)
		if existing:
			result["skipped"] += 1
			fill = {}
			if not existing.item:
				fill["item"] = item_code(ref)
				result["linked"] += 1
			if ref in RATINGS and not existing.max_sash_weight_kg:
				fill["max_sash_weight_kg"] = RATINGS[ref]
				result["rated"] += 1
			if fill:
				frappe.db.set_value("NXG Hardware Master", existing.name, fill)
			continue
		frappe.get_doc({
			"doctype": "NXG Hardware Master", "hardware_code": ref, "description": name[:140], "hardware_type": hw_type,
			"material_technology": "Aluminium", "brand": BRAND, "item": item_code(ref), "usage_basis": usage,
			"max_sash_weight_kg": RATINGS.get(ref, 0),
		}).insert(ignore_permissions=True)
		result["created"] += 1
		if ref in RATINGS:
			result["rated"] += 1
	frappe.db.commit()
	return result
