"""Gulf Extrusions profile library: loads data/gulf_extrusions_profiles.csv into NXG Profile Master.

Source: the Gulf Extrusions system catalogues (Sliding 105/125, TB 105, Montana TB 120, Hinged 45, Vortex 70,
Curtain Wall 50, TB 600). Run on a site with:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_extrusions.load

Safe to run again: a profile code that already exists is left exactly as it is unless overwrite=1.
Review the rows flagged needs_review (profile role not identified from the catalogue) before using them in rules.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import BRAND, STANDARD_LENGTH_MM, description, read_rows


@frappe.whitelist()
def load(overwrite=0, standard_length_mm=STANDARD_LENGTH_MM):
	"""Create the Gulf Extrusions profiles. Returns {"created": n, "updated": n, "skipped": n}."""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "updated": 0, "skipped": 0}
	for row in read_rows():
		code = row["profile_code"]
		existing = frappe.db.get_value("NXG Profile Master", {"profile_code": code, "brand": BRAND})
		values = {
			"profile_code": code, "material_technology": "Aluminium", "profile_role": row["profile_role"],
			"description": description(row), "brand": BRAND, "weight_per_metre_kg": float(row["weight_per_metre_kg"]),
			"standard_length_mm": float(standard_length_mm),
		}
		if existing and not int(overwrite):
			result["skipped"] += 1
			continue
		if existing:
			doc = frappe.get_doc("NXG Profile Master", existing)
			doc.update(values)
			doc.save(ignore_permissions=True)
			result["updated"] += 1
		else:
			frappe.get_doc({"doctype": "NXG Profile Master", **values}).insert(ignore_permissions=True)
			result["created"] += 1
	frappe.db.commit()
	return result
