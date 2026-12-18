"""Gulf Extrusions library: supplier, product systems, product series, items and profiles, all linked.

Reads data/gulf_extrusions_profiles.csv (from the Gulf Extrusions system catalogues). Run on a site with:

	bench --site <site> execute thinknxg_aluworks.setup.gulf_extrusions.load

Safe to run again. Anything that already exists is left as it is (a profile's role, rates and edits are never
overwritten unless overwrite=1); the run only fills in what is missing, including the system, series and item links.
A profile that belongs to several systems has one Profile Master per series, all pointing at the same Item.
Review the profiles marked [check role] before using them in calculation rules.
"""

import frappe

from thinknxg_aluworks.setup.gulf_data import (
	BRAND,
	ITEM_GROUP,
	REPAIRS,
	STANDARD_LENGTH_MM,
	SUPPLIER,
	SYSTEM_BY_KEY,
	SYSTEMS,
	description,
	item_code,
	read_rows,
	row_systems,
)


def _ensure(doctype, filters, values):
	name = frappe.db.get_value(doctype, filters)
	if name:
		return name, False
	return frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True).name, True


def ensure_supplier():
	group = (frappe.db.get_value("Supplier Group", {"is_group": 0}) or "All Supplier Groups")
	return _ensure("Supplier", {"supplier_name": SUPPLIER}, {
		"supplier_name": SUPPLIER, "supplier_group": group, "supplier_type": "Company", "country": "United Arab Emirates",
	})


def ensure_item_group():
	parent = "Raw Material" if frappe.db.exists("Item Group", "Raw Material") else "All Item Groups"
	return _ensure("Item Group", {"item_group_name": ITEM_GROUP}, {"item_group_name": ITEM_GROUP, "parent_item_group": parent, "is_group": 0})[0]


def ensure_systems(supplier):
	"""Returns {key: (system name, series name)}; creates the missing ones."""
	out, created = {}, {"systems": 0, "series": 0}
	for s in SYSTEMS:
		system, new = _ensure("NXG Product System", {"system_name": s["system_name"]}, {
			"system_name": s["system_name"], "material_technology": "Aluminium", "product_category": s["category"],
			"operation_type": s["operation"], "brand": BRAND, "supplier": supplier, "thermal_break": s["thermal_break"],
			"description": "Gulf Extrusions " + s["series_name"].replace("Gulf ", "") + " system (" + str(s["depth"]) + " mm). Profiles from the Gulf Extrusions catalogue.",
		})
		created["systems"] += new
		series, new = _ensure("NXG Product Series", {"product_system": system, "series_code": s["series_code"]}, {
			"product_system": system, "series_code": s["series_code"], "series_name": s["series_name"],
			"material_technology": "Aluminium", "brand": BRAND, "frame_depth_mm": s["depth"],
		})
		created["series"] += new
		out[s["key"]] = (system, series)
	return out, created


def ensure_item(code, weight, supplier, group):
	name = item_code(code)
	if frappe.db.exists("Item", name):
		return name, False
	frappe.get_doc({
		"doctype": "Item", "item_code": name, "item_name": "Gulf Extrusions profile " + code, "item_group": group,
		"stock_uom": "Meter", "is_stock_item": 1, "is_purchase_item": 1, "is_sales_item": 0, "brand": BRAND,
		"weight_per_unit": weight, "weight_uom": "Kg", "description": "Aluminium extrusion, Gulf Extrusions die " + code + ", " + str(weight) + " kg per metre",
		"supplier_items": [{"supplier": supplier, "supplier_part_no": code}],
	}).insert(ignore_permissions=True)
	return name, True


def ensure_accessories(supplier=None):
	"""Create the gasket, cleat and hardware Items the calculation rules use. Returns the number created."""
	from thinknxg_aluworks.setup.gulf_accessories_data import ACCESSORIES, ACCESSORY_GROUP, item_code as acc_code

	_ensure_brand()
	supplier = supplier or ensure_supplier()[0]
	parent = "Raw Material" if frappe.db.exists("Item Group", "Raw Material") else "All Item Groups"
	_ensure("Item Group", {"item_group_name": ACCESSORY_GROUP}, {"item_group_name": ACCESSORY_GROUP, "parent_item_group": parent, "is_group": 0})
	created = 0
	for ref, name, uom, kind in ACCESSORIES:
		code = acc_code(ref)
		if frappe.db.exists("Item", code):
			continue
		frappe.get_doc({
			"doctype": "Item", "item_code": code, "item_name": name[:140], "item_group": ACCESSORY_GROUP, "stock_uom": uom,
			"is_stock_item": 1, "is_purchase_item": 1, "is_sales_item": 0, "brand": BRAND,
			"description": f"{kind} from the Gulf Extrusions catalogue, reference {ref}", "supplier_items": [{"supplier": supplier, "supplier_part_no": ref}],
		}).insert(ignore_permissions=True)
		created += 1
	return created


def _ensure_brand():
	if not frappe.db.exists("Brand", BRAND):
		frappe.get_doc({"doctype": "Brand", "brand": BRAND}).insert(ignore_permissions=True)


@frappe.whitelist()
def apply_roles():
	"""Give the profile role from the catalogue to Gulf Extrusions profiles that still have the placeholder role "Other".

	Only masters whose role is still Other are touched, so a role you have chosen yourself is never changed.
	A description's "[check role]" note is removed when the catalogue role is certain. Returns the number changed.
	"""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	changed = 0
	for row in read_rows():
		if row["profile_role"] == "Other":
			continue
		for name, desc in frappe.get_all("NXG Profile Master", {"profile_code": row["profile_code"], "brand": BRAND, "profile_role": "Other"}, ["name", "description"], as_list=True):
			values = {"profile_role": row["profile_role"]}
			if str(row.get("needs_review")) != "1" and desc and desc.endswith(" [check role]"):
				values["description"] = desc[: -len(" [check role]")]
			frappe.db.set_value("NXG Profile Master", name, values)
			changed += 1
	for old, new, codes in REPAIRS:
		for name in frappe.get_all("NXG Profile Master", {"profile_code": ["in", codes], "brand": BRAND, "profile_role": old}, pluck="name"):
			frappe.db.set_value("NXG Profile Master", name, "profile_role", new)
			changed += 1
	frappe.db.commit()
	return changed


@frappe.whitelist()
def load(overwrite=0, standard_length_mm=STANDARD_LENGTH_MM):
	"""Create or complete the Gulf Extrusions library. Returns counts of what was created, updated or linked."""
	frappe.only_for(("System Manager", "NXG Product Engineer", "Administrator"))
	result = {"supplier": 0, "systems": 0, "series": 0, "items": 0, "accessories": 0, "profiles_created": 0, "profiles_linked": 0, "profiles_updated": 0, "profiles_skipped": 0}
	_ensure_brand()
	supplier, new = ensure_supplier()
	result["supplier"] = int(new)
	group = ensure_item_group()
	result["accessories"] = ensure_accessories(supplier)
	mapping, made = ensure_systems(supplier)
	result["systems"], result["series"] = made["systems"], made["series"]
	for row in read_rows():
		code, weight = row["profile_code"], float(row["weight_per_metre_kg"])
		item, new = ensure_item(code, weight, supplier, group)
		result["items"] += int(new)
		for key in row_systems(row):
			system, series = mapping[key]
			values = {
				"profile_code": code, "material_technology": "Aluminium", "profile_role": row["profile_role"], "description": description(row),
				"brand": BRAND, "weight_per_metre_kg": weight, "standard_length_mm": float(standard_length_mm),
				"product_series": series, "item": item,
			}
			mine = frappe.db.get_value("NXG Profile Master", {"profile_code": code, "brand": BRAND, "product_series": series})
			unlinked = frappe.db.get_value("NXG Profile Master", {"profile_code": code, "brand": BRAND, "product_series": ["is", "not set"]})
			if mine and not int(overwrite):
				if not frappe.db.get_value("NXG Profile Master", mine, "item"):
					frappe.db.set_value("NXG Profile Master", mine, "item", item)
					result["profiles_linked"] += 1
				else:
					result["profiles_skipped"] += 1
			elif unlinked and not mine:  # a profile loaded earlier without a series: attach the first system's series and the item
				doc = frappe.get_doc("NXG Profile Master", unlinked)
				doc.product_series, doc.item = series, item
				doc.save(ignore_permissions=True)
				result["profiles_linked"] += 1
			elif mine:
				doc = frappe.get_doc("NXG Profile Master", mine)
				doc.update(values)
				doc.save(ignore_permissions=True)
				result["profiles_updated"] += 1
			else:
				frappe.get_doc({"doctype": "NXG Profile Master", **values}).insert(ignore_permissions=True)
				result["profiles_created"] += 1
	frappe.db.commit()
	result["roles_set"] = apply_roles()
	return result
