"""Creates the glass specifications for the Gulf Extrusions systems:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_glass.load

A specification that already exists is left as it is, so your edits and rates are never overwritten. The purchase rate
is left at zero (the catalogues give no glass prices); enter your supplier's rate per m2 on each one you use.
Also fills the maximum glass thickness on the Gulf Extrusions series that have a stated limit and none set yet.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.setup.gulf_glass_data import LIMITS, SPECS


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "skipped": 0, "series_limits_set": 0}
	for name, kind, comp, thickness, spacer, gas, interlayer in SPECS:
		if frappe.db.exists("NXG Glass Specification", name):
			result["skipped"] += 1
			continue
		values = {"doctype": "NXG Glass Specification", "spec_name": name, "glass_type": kind, "composition": comp}
		if thickness:
			values["thickness_mm"] = thickness
		if spacer:
			values["spacer_type"] = spacer
		if gas:
			values["gas_fill"] = gas
		if interlayer:
			values["interlayer_thickness_mm"] = interlayer
		frappe.get_doc(values).insert(ignore_permissions=True)
		result["created"] += 1
	for key, limit in LIMITS.items():
		if not limit:
			continue
		meta = SYSTEM_BY_KEY[key]
		series = f"{meta['system_name']}-{meta['series_code']}"
		if frappe.db.exists("NXG Product Series", series) and not frappe.db.get_value("NXG Product Series", series, "max_glass_thickness_mm"):
			frappe.db.set_value("NXG Product Series", series, "max_glass_thickness_mm", limit[1])
			result["series_limits_set"] += 1
	frappe.db.commit()
	return result
