"""Stage 1 of the demo load: users, company details, stock items, product systems, rules, cost sheet, QC and warranty."""

import frappe
from frappe.utils import getdate

from . import data as D


def _ensure(doctype, name, values, field="name"):
	if frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	doc = frappe.get_doc({"doctype": doctype, **values})
	doc.flags.ignore_permissions = True
	doc.insert()
	return doc


def company_name():
	return D.COMPANY["name"]


def abbr():
	return frappe.db.get_value("Company", company_name(), "abbr")


def setup_selling_price_list():
	"""The quotations of the demo are in AED, so there must be an enabled selling Price List in AED. One is created when the site has none."""
	if frappe.db.exists("Price List", {"selling": 1, "enabled": 1, "currency": D.COMPANY.get("currency", "AED")}):
		return
	currency = D.COMPANY.get("currency", "AED")
	name = "Standard Selling AED"
	if frappe.db.exists("Price List", name):
		frappe.db.set_value("Price List", name, {"enabled": 1, "selling": 1, "currency": currency})
		return
	_ensure("Price List", name, {"price_list_name": name, "currency": currency, "selling": 1, "enabled": 1})


def setup_fiscal_year():
	for year in (2025, 2026):
		name = str(year)
		if not frappe.db.exists("Fiscal Year", name):
			doc = frappe.get_doc({"doctype": "Fiscal Year", "year": name, "year_start_date": f"{year}-01-01", "year_end_date": f"{year}-12-31"})
			doc.flags.ignore_permissions = True
			doc.insert()
			doc.append("companies", {"company": company_name()}) if False else None


def setup_company_details():
	co = frappe.get_doc("Company", company_name())
	co.tax_id = D.COMPANY["trn"]
	co.phone_no = D.COMPANY["phone"]
	co.email = D.COMPANY["email"]
	co.flags.ignore_permissions = True
	co.save()
	if not frappe.db.exists("Address", {"address_title": co.name, "address_type": "Office"}):
		a = D.COMPANY["address"]
		frappe.get_doc({
			"doctype": "Address", "address_title": co.name, "address_type": "Office", "address_line1": a["line1"], "city": a["city"],
			"state": a["state"], "country": "United Arab Emirates", "is_your_company_address": 1,
			"links": [{"link_doctype": "Company", "link_name": co.name}],
		}).insert(ignore_permissions=True)
	from thinknxg_aluworks.api import tax
	tax.setup_company(co.name, "United Arab Emirates", 5)


def setup_users():
	out = {}
	for key, (full, email, roles) in D.USERS.items():
		out[key] = email
		if frappe.db.exists("User", email):
			user = frappe.get_doc("User", email)
			have = {r.role for r in user.roles}
			add = [r for r in roles if r not in have and frappe.db.exists("Role", r)]
			if add:
				user.add_roles(*add)
			continue
		first, _, last = full.partition(" ")
		user = frappe.get_doc({
			"doctype": "User", "email": email, "first_name": first, "last_name": last, "enabled": 1, "send_welcome_email": 0,
			"new_password": D.PASSWORD, "user_type": "System User",
			"roles": [{"role": r} for r in roles if frappe.db.exists("Role", r)],
		})
		user.flags.ignore_permissions = True
		user.flags.no_welcome_mail = True
		user.insert()
	return out


def _group(name, parent="All Item Groups"):
	_ensure("Item Group", name, {"item_group_name": name, "parent_item_group": parent, "is_group": 0})
	return name


def _uom(name):
	if not frappe.db.exists("UOM", name):
		frappe.get_doc({"doctype": "UOM", "uom_name": name}).insert(ignore_permissions=True)


def _item(code, name, group, uom, rate, stock=1):
	_uom(uom)
	if frappe.db.exists("Item", code):
		return code
	frappe.get_doc({
		"doctype": "Item", "item_code": code, "item_name": name, "item_group": group, "stock_uom": uom, "is_stock_item": stock,
		"valuation_rate": rate, "standard_rate": rate, "include_item_in_manufacturing": 0, "is_purchase_item": 1,
	}).insert(ignore_permissions=True)
	return code


def setup_items():
	# profile reservations are fractional bars, so Nos must allow fractions on this site
	frappe.db.set_value("UOM", "Nos", "must_be_whole_number", 0)
	"""Create stock items for every profile (bars), glass (m2), hardware and accessory. Returns {code: item}."""
	g_pro, g_gl, g_hw, g_acc, g_srv = (_group(n) for n in ("Aluminium Profiles", "Glass", "Hardware", "Installation Materials", "Services"))
	items = {}
	for code, system, role, desc, kgm, w, d, wall in D.PROFILES:
		bar_kg = kgm * D.PROFILE_BAR_MM / 1000.0
		items[code] = _item(f"AL-{code}", f"{desc} ({D.PROFILE_BAR_MM / 1000:.0f} m bar)", g_pro, "Nos", round(bar_kg * D.PROFILE_RM_RATE_KG, 2))
	for spec in D.GLASS:
		name, rate = spec[0], spec[9]
		items[name] = _item("GL-" + "".join(c for c in name.upper() if c.isalnum())[:18], name, g_gl, "Square Meter", round(rate * 0.86, 2))
	for code, htype, desc, usage, kg, rate, uom in D.HARDWARE:
		items[code] = _item(code, desc, g_hw, uom, rate)
	for code, desc, uom, rate in D.ACCESSORIES:
		items[code] = _item(code, desc, g_acc, uom, rate)
	_item(D.SERVICE_ITEM[0], D.SERVICE_ITEM[1], g_srv, "Nos", 150.0, stock=0)
	return items


def setup_suppliers():
	for name, kind, addr, trn in D.SUPPLIERS:
		if not frappe.db.exists("Supplier", name):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": "Raw Material", "supplier_type": "Company", "tax_id": trn, "country": "United Arab Emirates"}).insert(ignore_permissions=True)


def setup_customers():
	out = {}
	for key, (name, emirate, area, line, trn, contact, phone, email, ctype) in D.CUSTOMERS.items():
		out[key] = name
		if frappe.db.exists("Customer", name):
			continue
		cust = frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_type": ctype, "customer_group": "Commercial", "territory": "United Arab Emirates", "tax_id": trn, "default_currency": "AED"})
		cust.flags.ignore_permissions = True
		cust.insert()
		addr = frappe.get_doc({"doctype": "Address", "address_title": name, "address_type": "Billing", "address_line1": line, "city": area, "state": emirate, "country": "United Arab Emirates", "phone": phone, "email_id": email, "links": [{"link_doctype": "Customer", "link_name": name}]})
		addr.insert(ignore_permissions=True)
		first, _, last = contact.partition(" ")
		con = frappe.get_doc({"doctype": "Contact", "first_name": first, "last_name": last, "email_ids": [{"email_id": email, "is_primary": 1}], "phone_nos": [{"phone": phone, "is_primary_mobile_no": 1}], "links": [{"link_doctype": "Customer", "link_name": name}]})
		con.insert(ignore_permissions=True)
	return out


def setup_opening_stock(posting_date, items):
	"""One Stock Reconciliation brings in opening stock (bars, glass, hardware, accessories) at valuation rate."""
	ab = abbr()
	if frappe.db.exists("Stock Reconciliation", {"company": company_name(), "docstatus": 1}):
		return None
	warehouse = f"Stores - {ab}"
	qty = {}
	for code, system, role, *_ in D.PROFILES:
		qty[items[code]] = 60 if role in ("Frame", "Sash", "Stile", "Rail") else 40
	for spec in D.GLASS:
		qty[items[spec[0]]] = 120
	for code, *_x, uom in [(h[0], 0, 0, h[6]) for h in D.HARDWARE]:
		qty[items[code]] = 300
	for code, *_x in D.ACCESSORIES:
		qty[items[code]] = 400
	rows = []
	for item, q in qty.items():
		rate = frappe.db.get_value("Item", item, "valuation_rate")
		rows.append({"item_code": item, "warehouse": warehouse, "qty": q, "valuation_rate": rate})
	sr = frappe.get_doc({"doctype": "Stock Reconciliation", "purpose": "Opening Stock", "company": company_name(), "posting_date": posting_date, "posting_time": "09:00:00", "set_posting_time": 1, "expense_account": f"Temporary Opening - {ab}", "items": rows})
	sr.flags.ignore_permissions = True
	sr.insert()
	sr.submit()
	return sr.name


def setup_engineering(items):
	"""Finishes, systems, series, layouts, profile/hardware/glass masters, calculation rules. Returns lookups."""
	from thinknxg_aluworks.setup.layouts import create_layout_templates
	from thinknxg_aluworks.utils.validators import hardware_unique_key, profile_unique_key

	for name, ftype, applies, ral, hexc, rate in D.FINISHES:
		_ensure("NXG Colour Finish", name, {"finish_name": name, "finish_type": ftype, "applicable_to": applies, "ral_code": ral, "hex_colour": hexc,
											"default_rate": rate, "default_rate_basis": "Per Kg"})
	create_layout_templates()
	for name, cat, cols, rows, frame, mull, types in D.LAYOUT_EXTRA:
		panels = [{"row_no": r, "col_no": c, "panel_type": types[(r - 1) * cols + c - 1]} for r in range(1, rows + 1) for c in range(1, cols + 1)]
		_ensure("NXG Layout Template", name, {"template_name": name, "product_category": cat, "applicable_technology": "All", "columns": cols, "rows": rows, "frame_face_mm": frame, "mullion_face_mm": mull, "panels": panels})
	systems, series = {}, {}
	for key, (sname, cat, op, scode, minw, maxw, minh, maxh, kg, waste) in D.SYSTEMS.items():
		_ensure("NXG Product System", sname, {"system_name": sname, "material_technology": "Aluminium", "product_category": cat, "operation_type": op, "brand": "Gulf Glass Systems", "default_wastage_percent": waste, "description": sname})
		systems[key] = sname
		sid = f"{sname}-{scode}"
		_ensure("NXG Product Series", sid, {"product_system": sname, "series_code": scode, "series_name": f"{scode} Series", "min_width_mm": minw, "max_width_mm": maxw, "min_height_mm": minh, "max_height_mm": maxh, "max_sash_weight_kg": kg})
		series[key] = sid
	profiles, hardware, glass = {}, {}, {}
	for code, system, role, desc, kgm, w, d, wall in D.PROFILES:
		uk = profile_unique_key({"product_series": series[system], "profile_code": code})
		existing = frappe.db.get_value("NXG Profile Master", {"unique_key": uk})
		if existing:
			profiles[code] = existing
			continue
		doc = frappe.get_doc({"doctype": "NXG Profile Master", "profile_code": code, "material_technology": "Aluminium", "profile_role": role, "product_series": series[system], "description": desc, "brand": "Gulf Glass Systems", "item": items[code], "width_mm": w, "depth_mm": d, "wall_thickness_mm": wall, "weight_per_metre_kg": kgm, "standard_length_mm": D.PROFILE_BAR_MM, "purchase_rate_per_kg": D.PROFILE_RM_RATE_KG})
		doc.insert(ignore_permissions=True)
		profiles[code] = doc.name
	for code, htype, desc, usage, kg, rate, uom in D.HARDWARE:
		uk = hardware_unique_key({"hardware_code": code})
		existing = frappe.db.get_value("NXG Hardware Master", {"unique_key": uk})
		if existing:
			hardware[code] = existing
			continue
		doc = frappe.get_doc({"doctype": "NXG Hardware Master", "hardware_code": code, "hardware_type": htype, "material_technology": "Aluminium", "description": desc, "item": items[code], "usage_basis": usage, "max_sash_weight_kg": kg, "purchase_rate": rate, "brand": "Gulf Glass Systems"})
		doc.insert(ignore_permissions=True)
		hardware[code] = doc.name
	for name, gtype, comp, thk, panes, temp, lam, inter, kg, rate, spacer, gas in D.GLASS:
		vals = {"spec_name": name, "glass_type": gtype, "composition": comp, "thickness_mm": thk, "pane_count": panes, "sheet_width_mm": D.GLASS_SHEET_MM[0], "sheet_height_mm": D.GLASS_SHEET_MM[1], "weight_kg_per_sqm": kg, "item": items[name], "is_tempered": temp, "is_laminated": lam, "interlayer_thickness_mm": inter, "spacer_type": spacer, "gas_fill": gas, "purchase_rate_per_sqm": rate, "edge_processing": "Seamed"}
		_ensure("NXG Glass Specification", name, vals)
		glass[name] = name
	_rules(systems, profiles)
	return {"systems": systems, "series": series, "profiles": profiles, "hardware": hardware, "glass": glass}


def _line(kind, **kw):
	return {"component_kind": kind, **kw}


def _rules(systems, profiles):
	def rule(skey, applies_to, lines, consts=()):
		system = systems[skey]
		if frappe.db.exists("NXG Calculation Rule", {"product_system": system, "applies_to": applies_to, "disabled": 0}):
			return
		frappe.get_doc({"doctype": "NXG Calculation Rule", "rule_name": f"{skey} {applies_to}", "product_system": system, "applies_to": applies_to, "description": f"{system}: {applies_to}", "lines": lines, "constants": [{"constant_name": n, "value": v} for n, v in consts]}).insert(ignore_permissions=True)

	def frame(code, ang="45"):
		return [
			_line("Profile", profile_code=code, length_formula="W", qty_formula="2", cut_angle=ang, description="Frame horizontal"),
			_line("Profile", profile_code=code, length_formula="H", qty_formula="2", cut_angle=ang, description="Frame vertical"),
			_line("Accessory", item="ACC-ANC-M8", qty_formula="ceil(2 * (W + H) / 600)", description="Fixing anchors"),
			_line("Accessory", item="ACC-SIL-NEU", qty_formula="ceil((W + H) / 2500)", description="Perimeter sealant"),
			_line("Accessory", item="ACC-PUF-750", qty_formula="ceil(LM / 4)", description="Gap foam"),
			_line("Accessory", item="ACC-BKR-10", qty_formula="PERIMETER", description="Backer rod"),
		]

	# S100 sliding window
	rule("S100", "Frame", frame("S100-F01"))
	rule("S100", "Vertical Mullion", [_line("Profile", profile_code="S100-I01", length_formula="CH", qty_formula="COLS - 1", cut_angle="90")])
	sash = lambda: [
		_line("Profile", profile_code="S100-S01", length_formula="PH", qty_formula="2", cut_angle="45", description="Sash stile"),
		_line("Profile", profile_code="S100-S02", length_formula="PW + overlap", qty_formula="2", cut_angle="45", description="Sash rail"),
		_line("Glass", width_formula="PW + overlap - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Hardware", hardware_code="HW-RLR-S100", qty_formula="2"),
		_line("Hardware", hardware_code="HW-HDL-S100", qty_formula="1"),
		_line("Hardware", hardware_code="HW-BRS-S100", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
	]
	rule("S100", "Sliding Left", sash(), [("overlap", 40), ("glass_deduction", 62)])
	rule("S100", "Sliding Right", sash(), [("overlap", 40), ("glass_deduction", 62)])
	rule("S100", "Fixed", [
		_line("Profile", profile_code="S100-B01", length_formula="PW", qty_formula="2", cut_angle="45", description="Bead horizontal"),
		_line("Profile", profile_code="S100-B01", length_formula="PH", qty_formula="2", cut_angle="45", description="Bead vertical"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="1"),
	], [("glass_deduction", 40)])
	# C60 casement window
	rule("C60", "Frame", frame("C60-F01"))
	rule("C60", "Vertical Mullion", [_line("Profile", profile_code="C60-M01", length_formula="CH", qty_formula="COLS - 1", cut_angle="90")])
	cas = lambda: [
		_line("Profile", profile_code="C60-S01", length_formula="PH - 14", qty_formula="2", cut_angle="45", description="Sash vertical"),
		_line("Profile", profile_code="C60-S01", length_formula="PW - 14", qty_formula="2", cut_angle="45", description="Sash horizontal"),
		_line("Profile", profile_code="C60-B01", length_formula="PW - 90", qty_formula="2", cut_angle="45", description="Bead horizontal"),
		_line("Profile", profile_code="C60-B01", length_formula="PH - 90", qty_formula="2", cut_angle="45", description="Bead vertical"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Hardware", hardware_code="HW-STY-C60", qty_formula="2"),
		_line("Hardware", hardware_code="HW-HDL-C60", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="1"),
	]
	rule("C60", "Casement Left", cas(), [("glass_deduction", 100)])
	rule("C60", "Casement Right", cas(), [("glass_deduction", 100)])
	rule("C60", "Fixed", [
		_line("Profile", profile_code="C60-B01", length_formula="PW", qty_formula="2", cut_angle="45"),
		_line("Profile", profile_code="C60-B01", length_formula="PH", qty_formula="2", cut_angle="45"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
	], [("glass_deduction", 40)])
	# SD150 sliding door
	rule("SD150", "Frame", frame("SD150-F01"))
	rule("SD150", "Vertical Mullion", [_line("Profile", profile_code="SD150-I01", length_formula="CH", qty_formula="COLS - 1", cut_angle="90")])
	dsash = lambda: [
		_line("Profile", profile_code="SD150-S01", length_formula="PH", qty_formula="2", cut_angle="45", description="Sash stile"),
		_line("Profile", profile_code="SD150-S02", length_formula="PW + overlap", qty_formula="2", cut_angle="45", description="Sash rail"),
		_line("Glass", width_formula="PW + overlap - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Hardware", hardware_code="HW-RLR-SD150", qty_formula="2"),
		_line("Hardware", hardware_code="HW-LCK-SD150", qty_formula="1"),
		_line("Hardware", hardware_code="HW-HDL-SD150", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="2"),
	]
	rule("SD150", "Sliding Left", dsash(), [("overlap", 50), ("glass_deduction", 110)])
	rule("SD150", "Sliding Right", dsash(), [("overlap", 50), ("glass_deduction", 110)])
	# SF50 shopfront
	rule("SF50", "Frame", [
		_line("Profile", profile_code="SF50-F01", length_formula="W", qty_formula="2", cut_angle="45"),
		_line("Profile", profile_code="SF50-F01", length_formula="H", qty_formula="2", cut_angle="45"),
		_line("Hardware", hardware_code="HW-CLT-SF50", qty_formula="4"),
		_line("Accessory", item="ACC-ANC-M8", qty_formula="ceil(2 * (W + H) / 500)"),
		_line("Accessory", item="ACC-SIL-NEU", qty_formula="ceil((W + H) / 2000)"),
		_line("Accessory", item="ACC-PUF-750", qty_formula="ceil((W + H) / 4000)"),
	])
	rule("SF50", "Vertical Mullion", [_line("Profile", profile_code="SF50-M01", length_formula="CH", qty_formula="COLS - 1", cut_angle="90")])
	rule("SF50", "Fixed", [
		_line("Profile", profile_code="SF50-B01", length_formula="PW", qty_formula="2", cut_angle="90", description="Pressure bead horizontal"),
		_line("Profile", profile_code="SF50-B01", length_formula="PH", qty_formula="2", cut_angle="90", description="Pressure bead vertical"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="2"),
	], [("glass_deduction", 24)])
	# H70 hinged door
	rule("H70", "Frame", frame("H70-F01"))
	rule("H70", "Vertical Mullion", [_line("Profile", profile_code="H70-F01", length_formula="CH", qty_formula="COLS - 1", cut_angle="90")])
	leaf = lambda: [
		_line("Profile", profile_code="H70-L01", length_formula="PH - 6", qty_formula="2", cut_angle="45", description="Leaf stile"),
		_line("Profile", profile_code="H70-L02", length_formula="PW - 6", qty_formula="2", cut_angle="45", description="Leaf rail"),
		_line("Profile", profile_code="H70-B01", length_formula="PW - 150", qty_formula="2", cut_angle="45"),
		_line("Profile", profile_code="H70-B01", length_formula="PH - 330", qty_formula="2", cut_angle="45"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - 2 * glass_deduction", qty_formula="1"),
		_line("Hardware", hardware_code="HW-HNG-H70", qty_formula="3"),
		_line("Hardware", hardware_code="HW-MPL-H70", qty_formula="1"),
		_line("Hardware", hardware_code="HW-HDL-H70", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
		_line("Accessory", item="ACC-STB-GL", qty_formula="2"),
	]
	rule("H70", "Door Leaf Left", leaf(), [("glass_deduction", 150)])
	rule("H70", "Door Leaf Right", leaf(), [("glass_deduction", 150)])
	rule("H70", "Fixed", [
		_line("Profile", profile_code="H70-B01", length_formula="PW", qty_formula="2", cut_angle="45"),
		_line("Profile", profile_code="H70-B01", length_formula="PH", qty_formula="2", cut_angle="45"),
		_line("Glass", width_formula="PW - glass_deduction", height_formula="PH - glass_deduction", qty_formula="1"),
		_line("Accessory", item="ACC-GSK-EPDM", qty_formula="2 * (PW + PH) / 1000"),
	], [("glass_deduction", 40)])


def setup_cost_sheet(lookup, valid_from):
	"""Submitted AED cost sheet valid from `valid_from` covering every profile, hardware, glass, accessory and finish."""
	name = "GGA Rates 2026"
	if frappe.db.exists("NXG Cost Sheet", {"sheet_name": name, "docstatus": 1}):
		existing = frappe.db.get_value("NXG Cost Sheet", {"sheet_name": name, "docstatus": 1})
		if not frappe.db.exists("NXG Cost Sheet Rate", {"parent": existing, "rate_for": "Profile Technology"}):
			# a sheet loaded by an earlier version: add the technology rate directly (the sheet is submitted)
			idx = frappe.db.count("NXG Cost Sheet Rate", {"parent": existing}) + 1
			frappe.get_doc({"doctype": "NXG Cost Sheet Rate", "parent": existing, "parenttype": "NXG Cost Sheet", "parentfield": "rates", "idx": idx,
							"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Kg", "rate": D.PROFILE_COST_RATE_KG}).db_insert()
		return existing
	rates = []
	for code, *_ in D.PROFILES:
		rates.append({"rate_for": "Profile", "profile": lookup["profiles"][code], "rate_basis": "Per Kg", "rate": D.PROFILE_COST_RATE_KG})
	for code, htype, desc, usage, kg, rate, uom in D.HARDWARE:
		rates.append({"rate_for": "Hardware", "hardware": lookup["hardware"][code], "rate_basis": "Each", "rate": round(rate * 1.1, 2)})
	for spec in D.GLASS:
		rates.append({"rate_for": "Glass", "glass_specification": spec[0], "rate_basis": "Per m2", "rate": round(spec[9] * 1.1, 2)})
	for code, desc, uom, rate in D.ACCESSORIES:
		rates.append({"rate_for": "Accessory", "item": code, "rate_basis": "Each", "rate": round(rate * 1.1, 2)})
	# one rate for every Aluminium profile (an estimate may override it for its own project)
	rates.append({"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Kg", "rate": D.PROFILE_COST_RATE_KG})
	doc = frappe.get_doc({
		"doctype": "NXG Cost Sheet", "sheet_name": name, "company": company_name(), "currency": "AED", "valid_from": valid_from,
		"overhead_percent": D.OVERHEAD_PCT, "margin_percent": D.MARGIN_PCT, "glass_wastage_percent": D.GLASS_WASTAGE_PCT,
		"notes": "Illustrative UAE market rates for the demonstration company", "rates": rates,
		"finish_rates": [{"colour_finish": n, "rate_basis": "Per Kg", "rate": r} for n, _t, _a, _r, _h, r in D.FINISHES],
		"process_rates": [{"technology": "All", **{k: v for k, v in D.PROCESS_RATES.items()}}],
	})
	doc.flags.ignore_permissions = True
	doc.insert()
	doc.submit()
	return doc.name


def setup_quality_and_warranty(systems):
	for name, stage, checks in (("Aluminium Fabrication Check", "Fabrication", D.QC_FABRICATION), ("Aluminium Final Check", "Final", D.QC_FINAL), ("Door Final Check", "Final", D.QC_FINAL_DOOR)):
		door = name.startswith("Door")
		values = {"template_name": name, "stage": stage, "checks": [{"description": d, "check_type": t, "target_value": tv, "tolerance": tol, "unit": u, "mandatory": m} for d, t, tv, tol, u, m in checks]}
		if door:
			values["product_system"] = systems["SD150"]
		_ensure("NXG QC Template", name, values)
	for name, skey, fr, gl, hw, fin, ins, text in D.WARRANTY_TERMS:
		values = {"terms_name": name, "frame_years": fr, "glass_years": gl, "hardware_years": hw, "finish_years": fin, "installation_years": ins, "terms_text": text}
		if skey:
			values["product_system"] = systems[skey]
		_ensure("NXG Warranty Terms", name, values)


def setup_settings(items):
	s = frappe.get_doc("NXG Aluworks Settings")
	s.default_company = company_name()
	s.default_source_warehouse = f"Stores - {abbr()}"
	s.service_item = D.SERVICE_ITEM[0]
	s.auto_issue_warranty = 1
	s.require_fabrication_qc = 1
	s.require_final_qc = 1
	s.max_discount_percent = 10
	s.min_margin_percent = 12
	s.procurement_lead_days = 7
	s.flags.ignore_permissions = True
	s.save()
