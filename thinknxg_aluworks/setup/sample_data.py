"""Optional demo masters. Every record is prefixed SAMPLE- and uses illustrative figures, NOT a vendor catalogue.

	bench --site <site> execute thinknxg_aluworks.setup.sample_data.load_sample_masters
"""

FINISHES = [
	("SAMPLE White RAL 9016", "Powder Coating", "Aluminium", "RAL 9016", "#F4F4F4"),
	("SAMPLE Black RAL 9005", "Powder Coating", "Aluminium", "RAL 9005", "#0A0A0A"),
	("SAMPLE Anodized Natural", "Anodizing", "Aluminium", "", "#C0C0C0"),
	("SAMPLE uPVC White", "Mill Finish", "uPVC", "", "#FFFFFF"),
	("SAMPLE Teak Polish", "Wood Polish", "Wood", "", "#8B5A2B"),
]

FINISH_DEFAULTS = {  # illustrative default rates, replace with your coater's prices
	"SAMPLE White RAL 9016": {"default_rate": 0.45, "default_rate_basis": "Per Kg"},
	"SAMPLE Black RAL 9005": {"default_rate": 0.50, "default_rate_basis": "Per Kg"},
	"SAMPLE Anodized Natural": {"default_rate": 0.60, "default_rate_basis": "Per Kg"},
	"SAMPLE Teak Polish": {"default_rate": 0.80, "default_rate_basis": "Per Metre"},
}

SYSTEMS = [
	# name, technology, category, operation
	("SAMPLE Aluminium Sliding Window", "Aluminium", "Window", "Sliding"),
	("SAMPLE Aluminium Casement Window", "Aluminium", "Window", "Casement"),
	("SAMPLE uPVC Casement Window", "uPVC", "Window", "Casement"),
	("SAMPLE uPVC Sliding Door", "uPVC", "Door", "Sliding"),
	("SAMPLE Wooden Panel Door", "Wood", "Door", "Panel"),
]

# system, code, name, min_w, max_w, min_h, max_h
SERIES = [
	("SAMPLE Aluminium Sliding Window", "S1", "Sample Series 1", 600, 3600, 600, 2400),
	("SAMPLE uPVC Casement Window", "C1", "Sample Series 1", 400, 1800, 400, 2200),
	("SAMPLE Wooden Panel Door", "W1", "Sample Series 1", 600, 1200, 1800, 2400),
]

# technology, role, code, system, series_code, weight_per_m, length_mm
PROFILES = [
	("Aluminium", "Frame", "SAMPLE-AF-100", "SAMPLE Aluminium Sliding Window", "S1", 1.250, 6000),
	("Aluminium", "Sash", "SAMPLE-AS-101", "SAMPLE Aluminium Sliding Window", "S1", 0.980, 6000),
	("Aluminium", "Interlock", "SAMPLE-AI-102", "SAMPLE Aluminium Sliding Window", "S1", 0.760, 6000),
	("uPVC", "Frame", "SAMPLE-UF-200", "SAMPLE uPVC Casement Window", "C1", 1.150, 5800),
	("uPVC", "Sash", "SAMPLE-US-201", "SAMPLE uPVC Casement Window", "C1", 1.050, 5800),
	("Wood", "Stile", "SAMPLE-WS-300", "SAMPLE Wooden Panel Door", "W1", 0, 3000),
]

HARDWARE = [
	("SAMPLE-HW-HANDLE-1", "Handle", "Aluminium", "Per Sash"),
	("SAMPLE-HW-ROLLER-1", "Roller", "Aluminium", "Per Sash"),
	("SAMPLE-HW-HINGE-1", "Hinge", "All", "Per Sash"),
	("SAMPLE-HW-LOCK-1", "Multipoint Lock", "uPVC", "Per Sash"),
]

# name, type, composition, thickness (single glass only)
GLASS = [
	("SAMPLE 6mm Clear", "Clear", "", 6),
	("SAMPLE 6mm Toughened", "Toughened", "6T", 6),
	("SAMPLE 6.38 Laminated", "Laminated", "6.38L", 6.38),
	("SAMPLE IGU 6T+12A+6T", "Double Glazing (IGU)", "6T+12A+6T", 24),
]


def load_sample_masters():
	import frappe

	from thinknxg_aluworks.utils.validators import hardware_unique_key, profile_unique_key

	created = 0

	def make(doctype, filters, values):
		nonlocal created
		if frappe.db.exists(doctype, filters):
			return None
		doc = frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)
		created += 1
		return doc

	for name, ftype, applies, ral, colour in FINISHES:
		make("NXG Colour Finish", name, {"finish_name": name, "finish_type": ftype, "applicable_to": applies, "ral_code": ral, "hex_colour": colour, **FINISH_DEFAULTS.get(name, {})})

	for name, tech, cat, op in SYSTEMS:
		make("NXG Product System", name, {"system_name": name, "material_technology": tech, "product_category": cat, "operation_type": op, "brand": "Generic (sample)"})

	for system, code, sname, min_w, max_w, min_h, max_h in SERIES:
		make("NXG Product Series", f"{system}-{code}", {
			"product_system": system, "series_code": code, "series_name": sname,
			"min_width_mm": min_w, "max_width_mm": max_w, "min_height_mm": min_h, "max_height_mm": max_h,
		})

	for tech, role, code, system, scode, wpm, length in PROFILES:
		series = f"{system}-{scode}"
		key = profile_unique_key({"product_series": series, "profile_code": code})
		make("NXG Profile Master", {"unique_key": key}, {
			"profile_code": code, "material_technology": tech, "profile_role": role, "product_series": series,
			"description": "SAMPLE - illustrative values, replace with supplier catalogue",
			"weight_per_metre_kg": wpm, "standard_length_mm": length,
		})

	for code, htype, tech, usage in HARDWARE:
		key = hardware_unique_key({"hardware_code": code})
		make("NXG Hardware Master", {"unique_key": key}, {
			"hardware_code": code, "hardware_type": htype, "material_technology": tech, "usage_basis": usage,
			"description": "SAMPLE - illustrative",
		})

	for name, gtype, comp, thk in GLASS:
		make("NXG Glass Specification", name, {"spec_name": name, "glass_type": gtype, "composition": comp, "thickness_mm": thk})

	created += load_sample_rules()
	created += load_sample_cost_sheet()
	frappe.db.commit()
	return created


def load_sample_rules():
	"""Illustrative rules for SAMPLE Aluminium Sliding Window. Replace with your supplier's real cutting formulas."""
	import frappe

	system = "SAMPLE Aluminium Sliding Window"
	sash_lines = [
		{"component_kind": "Profile", "profile_role": "Sash", "length_formula": "PW + overlap", "qty_formula": "2", "cut_angle": "90", "description": "Sash horizontal"},
		{"component_kind": "Profile", "profile_role": "Sash", "length_formula": "PH", "qty_formula": "2", "cut_angle": "90", "description": "Sash vertical"},
		{"component_kind": "Glass", "width_formula": "PW + overlap - glass_deduction", "height_formula": "PH - glass_deduction", "qty_formula": "1"},
		{"component_kind": "Hardware", "hardware_type": "Roller", "qty_formula": "2"},
		{"component_kind": "Hardware", "hardware_type": "Handle", "qty_formula": "1"},
	]
	specs = [
		("Frame", [
			{"component_kind": "Profile", "profile_role": "Frame", "length_formula": "W", "qty_formula": "2", "cut_angle": "45", "description": "Frame horizontal"},
			{"component_kind": "Profile", "profile_role": "Frame", "length_formula": "H", "qty_formula": "2", "cut_angle": "45", "description": "Frame vertical"},
		], []),
		("Vertical Mullion", [{"component_kind": "Profile", "profile_role": "Interlock", "length_formula": "CH", "qty_formula": "COLS - 1", "cut_angle": "90"}], []),
		("Sliding Left", sash_lines, [("overlap", 40), ("glass_deduction", 60)]),
		("Sliding Right", sash_lines, [("overlap", 40), ("glass_deduction", 60)]),
	]
	created = 0
	for applies_to, lines, consts in specs:
		if frappe.db.exists("NXG Calculation Rule", {"product_system": system, "applies_to": applies_to, "product_series": ["is", "not set"], "disabled": 0}):
			continue
		frappe.get_doc(
			{
				"doctype": "NXG Calculation Rule", "rule_name": f"SAMPLE {applies_to}", "product_system": system, "applies_to": applies_to,
				"description": "SAMPLE - illustrative formulas", "lines": lines,
				"constants": [{"constant_name": n, "value": v} for n, v in consts],
			}
		).insert(ignore_permissions=True)
		created += 1
	return created


def load_sample_cost_sheet():
	"""A submitted SAMPLE cost sheet in the company currency covering the SAMPLE masters. Illustrative figures only."""
	import frappe
	from frappe.utils import getdate

	company = frappe.defaults.get_defaults().company
	if not company or frappe.db.exists("NXG Cost Sheet", {"sheet_name": "SAMPLE Rates", "docstatus": ["!=", 2]}):
		return 0
	currency = frappe.get_cached_value("Company", company, "default_currency")
	if not currency:
		return 0

	def profile(code):
		return frappe.db.get_value("NXG Profile Master", {"profile_code": code})

	def hardware(code):
		return frappe.db.get_value("NXG Hardware Master", {"hardware_code": code})

	rates = []
	for code, rate, basis in (
		("SAMPLE-AF-100", 1.10, "Per Kg"), ("SAMPLE-AS-101", 1.10, "Per Kg"), ("SAMPLE-AI-102", 1.10, "Per Kg"),
		("SAMPLE-UF-200", 1.60, "Per Metre"), ("SAMPLE-US-201", 1.50, "Per Metre"), ("SAMPLE-WS-300", 3.20, "Per Metre"),
	):
		if profile(code):
			rates.append({"rate_for": "Profile", "profile": profile(code), "rate_basis": basis, "rate": rate})
	for code, rate in (("SAMPLE-HW-HANDLE-1", 2.5), ("SAMPLE-HW-ROLLER-1", 1.2), ("SAMPLE-HW-HINGE-1", 0.8), ("SAMPLE-HW-LOCK-1", 6.0)):
		if hardware(code):
			rates.append({"rate_for": "Hardware", "hardware": hardware(code), "rate_basis": "Each", "rate": rate})
	for name, rate in (("SAMPLE 6mm Clear", 4.5), ("SAMPLE 6mm Toughened", 7.0), ("SAMPLE 6.38 Laminated", 9.0), ("SAMPLE IGU 6T+12A+6T", 16.0)):
		if frappe.db.exists("NXG Glass Specification", name):
			rates.append({"rate_for": "Glass", "glass_specification": name, "rate_basis": "Per m2", "rate": rate})
	finish = [
		{"colour_finish": n, "rate_basis": b, "rate": r}
		for n, b, r in (("SAMPLE White RAL 9016", "Per Kg", 0.45), ("SAMPLE Black RAL 9005", "Per Kg", 0.50), ("SAMPLE Anodized Natural", "Per Kg", 0.60), ("SAMPLE Teak Polish", "Per Metre", 0.80))
		if frappe.db.exists("NXG Colour Finish", n)
	]
	doc = frappe.get_doc(
		{
			"doctype": "NXG Cost Sheet", "sheet_name": "SAMPLE Rates", "company": company, "currency": currency,
			"valid_from": getdate(f"{getdate().year}-01-01"), "overhead_percent": 8, "margin_percent": 15, "glass_wastage_percent": 5,
			"notes": "SAMPLE - illustrative figures, replace with your supplier prices", "rates": rates, "finish_rates": finish,
			"process_rates": [
				{"technology": "Aluminium", "fabrication_per_sqm": 12, "fabrication_per_opening": 4, "installation_per_sqm": 6, "installation_per_opening": 3},
				{"technology": "All", "fabrication_per_sqm": 10, "fabrication_per_opening": 3, "installation_per_sqm": 5, "installation_per_opening": 2},
			],
		}
	)
	doc.flags.ignore_permissions = True
	doc.insert()
	doc.submit()
	return 1
