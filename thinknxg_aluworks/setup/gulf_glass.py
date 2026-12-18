"""Creates the glass specifications for the Gulf Extrusions systems:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_glass.load

A specification that already exists is left as it is, so your edits and rates are never overwritten; only an empty
sheet size or an empty Item link is filled in. Each specification gets a stock Item (group Glass, unit Square Meter) and
a sheet size of 6000 x 3210 mm. The purchase rate is left at zero (the catalogues give no glass prices); enter your
supplier's rate per m2 on each one you use.
Also fills the minimum and maximum glass thickness on the Gulf Extrusions series that have a stated limit and none set yet;
the calculator warns when the chosen glass is outside them.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.setup.gulf_glass_data import ITEM_GROUP, ITEM_UOM, LIMITS, SHEET_MM, SPECS, item_code


@frappe.whitelist()
def load():
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"created": 0, "skipped": 0, "items_created": 0, "filled": 0, "series_limits_set": 0}
	parent = "Raw Material" if frappe.db.exists("Item Group", "Raw Material") else "All Item Groups"
	if not frappe.db.exists("Item Group", ITEM_GROUP):
		frappe.get_doc({"doctype": "Item Group", "item_group_name": ITEM_GROUP, "parent_item_group": parent, "is_group": 0}).insert(ignore_permissions=True)
	for name, kind, comp, thickness, spacer, gas, interlayer in SPECS:
		code = item_code(name)
		if not frappe.db.exists("Item", code):
			frappe.get_doc({
				"doctype": "Item", "item_code": code, "item_name": name, "item_group": ITEM_GROUP, "stock_uom": ITEM_UOM,
				"is_stock_item": 1, "is_purchase_item": 1, "is_sales_item": 0, "description": f"{kind} glass, {comp or str(thickness) + ' mm'}",
			}).insert(ignore_permissions=True)
			result["items_created"] += 1
		if frappe.db.exists("NXG Glass Specification", name):
			result["skipped"] += 1
			have = frappe.db.get_value("NXG Glass Specification", name, ["item", "sheet_width_mm", "sheet_height_mm"], as_dict=True)
			fill = {}
			if not have.item:
				fill["item"] = code
			if not have.sheet_width_mm and not have.sheet_height_mm:
				fill.update(sheet_width_mm=SHEET_MM[0], sheet_height_mm=SHEET_MM[1])
			if fill:
				frappe.db.set_value("NXG Glass Specification", name, fill)
				result["filled"] += 1
			continue
		values = {"doctype": "NXG Glass Specification", "spec_name": name, "glass_type": kind, "composition": comp,
				  "item": code, "sheet_width_mm": SHEET_MM[0], "sheet_height_mm": SHEET_MM[1]}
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
		if frappe.db.exists("NXG Product Series", series) and not frappe.db.get_value("NXG Product Series", series, "min_glass_thickness_mm"):
			frappe.db.set_value("NXG Product Series", series, "min_glass_thickness_mm", limit[0])
	frappe.db.commit()
	return result
