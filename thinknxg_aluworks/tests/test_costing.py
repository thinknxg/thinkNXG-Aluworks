import unittest

from thinknxg_aluworks.estimation import costing as C


def sheet(**kw):
	base = {
		"sheet_name": "S", "company": "Co", "currency": "USD", "valid_from": "2026-01-01", "overhead_percent": 10, "margin_percent": 20,
		"glass_wastage_percent": 5, "rates": [], "finish_rates": [], "process_rates": [],
	}
	base.update(kw)
	return base


PROFILE_RATE = {"rate_for": "Profile", "profile": "P1", "rate_basis": "Per Metre", "rate": 4}
GLASS_RATE = {"rate_for": "Glass", "glass_specification": "G1", "rate_basis": "Per m2", "rate": 10}
HW_RATE = {"rate_for": "Hardware", "hardware": "H1", "rate_basis": "Each", "rate": 3}
FRAME = [
	{"component_kind": "Profile", "profile": "P1", "profile_role": "Frame", "qty": 2, "length_mm": 1000},
	{"component_kind": "Profile", "profile": "P1", "profile_role": "Frame", "qty": 2, "length_mm": 1500},
]
CATALOG = {
	"profiles": {
		"P1": {"profile_code": "AF-100", "description": "Frame", "profile_role": "Frame", "weight_per_metre_kg": 1.25},
		"P2": {"profile_code": "GK-1", "description": "Gasket", "profile_role": "Gasket", "weight_per_metre_kg": 0.1},
		"P3": {"profile_code": "AF-200", "description": "Coated frame", "profile_role": "Frame", "weight_per_metre_kg": 1.0, "colour_finish": "Black"},
	},
	"hardware": {"H1": {"hardware_code": "RL-1", "description": "Roller"}},
	"glass": {"G1": {"spec_name": "6mm Clear"}},
	"finishes": {"White": {"finish_type": "Powder Coating"}, "Mill": {"finish_type": "Mill Finish"}},
}


def lines_for(components, rate_rows, cfg=None, conversion=1, finish_rows=(), wastage=10, sheet_kw=None):
	s = sheet(rates=list(rate_rows), finish_rates=list(finish_rows), **(sheet_kw or {}))
	rates = C.index_rates(s, conversion)
	lines, _ = C.opening_materials(components, cfg or {}, CATALOG, rates, wastage)
	return lines


class TestCostSheetErrors(unittest.TestCase):
	def test_valid_sheet(self):
		self.assertEqual(C.cost_sheet_errors(sheet(rates=[PROFILE_RATE, GLASS_RATE, HW_RATE])), [])

	def test_required_headers(self):
		self.assertTrue(C.cost_sheet_errors(sheet(company="", currency="")))

	def test_zero_rate_and_wrong_basis(self):
		errors = C.cost_sheet_errors(sheet(rates=[{**PROFILE_RATE, "rate": 0}, {**GLASS_RATE, "rate_basis": "Each"}]))
		self.assertEqual(len(errors), 2)

	def test_duplicate_and_mixed_reference(self):
		errors = C.cost_sheet_errors(sheet(rates=[PROFILE_RATE, PROFILE_RATE, {**HW_RATE, "profile": "P1"}]))
		self.assertTrue(any("already has a rate" in e for e in errors))
		self.assertTrue(any("must not also name" in e for e in errors))

	def test_percent_limits(self):
		self.assertTrue(C.cost_sheet_errors(sheet(glass_wastage_percent=120)))
		self.assertTrue(C.cost_sheet_errors(sheet(overhead_percent=-1)))

	def test_process_rows_unique_per_technology(self):
		rows = [{"technology": "All"}, {"technology": "All"}]
		self.assertTrue(any("already has a row" in e for e in C.cost_sheet_errors(sheet(process_rates=rows))))

	def test_finish_rows(self):
		errors = C.cost_sheet_errors(sheet(finish_rates=[{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 0}]))
		self.assertTrue(errors)


class TestMaterials(unittest.TestCase):
	def test_profile_per_metre_with_wastage(self):
		(line,) = lines_for(FRAME, [PROFILE_RATE])
		self.assertEqual(line["net_quantity"], 5.0)
		self.assertAlmostEqual(line["quantity"], 5.5)
		self.assertAlmostEqual(line["gross_length_m"], 5.5)
		self.assertAlmostEqual(line["amount"], 22.0)
		self.assertEqual(line["priced"], 1)

	def test_profile_per_kg_uses_weight(self):
		(line,) = lines_for(FRAME, [{**PROFILE_RATE, "rate_basis": "Per Kg", "rate": 6}])
		self.assertEqual(line["unit_basis"], "kg")
		self.assertAlmostEqual(line["net_quantity"], 6.25)
		self.assertAlmostEqual(line["quantity"], 6.875)
		self.assertAlmostEqual(line["amount"], 41.25)
		self.assertAlmostEqual(line["gross_length_m"], 5.5)

	def test_per_kg_without_weight_is_unpriced(self):
		comps = [{"component_kind": "Profile", "profile": "PX", "qty": 1, "length_mm": 1000}]
		s = sheet(rates=[{"rate_for": "Profile", "profile": "PX", "rate_basis": "Per Kg", "rate": 5}])
		cat = {"profiles": {"PX": {"profile_code": "NW", "weight_per_metre_kg": 0}}}
		lines, _ = C.opening_materials(comps, {}, cat, C.index_rates(s, 1), 0)
		self.assertEqual(lines[0]["priced"], 0)
		self.assertEqual(lines[0]["amount"], 0)

	def test_missing_rate_is_unpriced_not_zero_priced(self):
		(line,) = lines_for(FRAME, [])
		self.assertEqual(line["priced"], 0)
		self.assertIn("No rate", line["note"])
		self.assertEqual(line["amount"], 0)

	def test_glass_area_with_sheet_wastage(self):
		comps = [{"component_kind": "Glass", "qty": 1, "area_sqm": 1.2}, {"component_kind": "Glass", "qty": 1, "area_sqm": 1.2}]
		(line,) = lines_for(comps, [GLASS_RATE], cfg={"glass_specification": "G1"})
		self.assertAlmostEqual(line["net_quantity"], 2.4)
		self.assertAlmostEqual(line["quantity"], 2.52)
		self.assertAlmostEqual(line["amount"], 25.2)

	def test_glass_without_specification_is_unpriced(self):
		comps = [{"component_kind": "Glass", "qty": 1, "area_sqm": 1.0}]
		(line,) = lines_for(comps, [GLASS_RATE], cfg={})
		self.assertEqual(line["priced"], 0)

	def test_hardware_summed_and_priced_each(self):
		comps = [{"component_kind": "Hardware", "hardware": "H1", "qty": 1}, {"component_kind": "Hardware", "hardware": "H1", "qty": 1}]
		(line,) = lines_for(comps, [HW_RATE])
		self.assertEqual(line["quantity"], 2)
		self.assertAlmostEqual(line["amount"], 6.0)

	def test_unresolved_component_is_reported(self):
		lines = lines_for([{"component_kind": "Hardware", "hardware_type": "Handle", "qty": 1, "description": "Handle"}], [])
		self.assertEqual(lines[0]["material_kind"], "Other")
		self.assertEqual(lines[0]["priced"], 0)

	def test_conversion_applies_to_rates(self):
		(line,) = lines_for(FRAME, [PROFILE_RATE], conversion=0.5)
		self.assertAlmostEqual(line["rate"], 2.0)
		self.assertAlmostEqual(line["amount"], 11.0)


class TestFinish(unittest.TestCase):
	FIN = [{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 2}]

	def test_finish_on_gross_weight(self):
		lines = lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=self.FIN)
		fin = [l for l in lines if l["material_kind"] == "Finish"][0]
		self.assertAlmostEqual(fin["quantity"], 6.875)
		self.assertAlmostEqual(fin["amount"], 13.75)

	def test_per_metre_finish(self):
		lines = lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=[{"colour_finish": "White", "rate_basis": "Per Metre", "rate": 0.5}])
		fin = [l for l in lines if l["material_kind"] == "Finish"][0]
		self.assertAlmostEqual(fin["amount"], 2.75)

	def test_gasket_and_pre_finished_profiles_excluded(self):
		comps = [
			{"component_kind": "Profile", "profile": "P2", "profile_role": "Gasket", "qty": 1, "length_mm": 1000},
			{"component_kind": "Profile", "profile": "P3", "profile_role": "Frame", "qty": 1, "length_mm": 1000},
		]
		rates = [{"rate_for": "Profile", "profile": "P2", "rate_basis": "Per Metre", "rate": 1}, {"rate_for": "Profile", "profile": "P3", "rate_basis": "Per Metre", "rate": 1}]
		lines = lines_for(comps, rates, cfg={"colour_finish": "White"}, finish_rows=self.FIN)
		self.assertFalse([l for l in lines if l["material_kind"] == "Finish"])

	def test_missing_finish_rate_is_unpriced(self):
		lines = lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"})
		fin = [l for l in lines if l["material_kind"] == "Finish"][0]
		self.assertEqual(fin["priced"], 0)

	def test_mill_finish_needs_no_rate(self):
		lines = lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "Mill"})
		self.assertFalse([l for l in lines if l["material_kind"] == "Finish"])

	def test_no_finish_chosen(self):
		lines = lines_for(FRAME, [PROFILE_RATE], finish_rows=self.FIN)
		self.assertEqual(len(lines), 1)


class TestPricing(unittest.TestCase):
	PROCESS = {"fabrication_per_sqm": 10, "fabrication_per_opening": 5, "installation_per_sqm": 4, "installation_per_opening": 1}

	def test_cost_build_up(self):
		p = C.price_opening([{"amount": 100, "priced": 1}], 2.0, self.PROCESS, 10, 20)
		self.assertEqual(p["unit_material"], 100)
		self.assertEqual(p["unit_fabrication"], 25)
		self.assertEqual(p["unit_installation"], 9)
		self.assertAlmostEqual(p["unit_overhead"], 13.4)
		self.assertAlmostEqual(p["unit_cost"], 147.4)
		self.assertAlmostEqual(p["unit_margin"], 29.48)
		self.assertAlmostEqual(p["unit_selling"], 176.88)
		self.assertEqual(p["unpriced_count"], 0)

	def test_missing_process_row_counts_as_unpriced(self):
		p = C.price_opening([{"amount": 10, "priced": 1}], 1.0, None, 0, 0)
		self.assertEqual(p["unpriced_count"], 1)
		self.assertEqual(p["unit_cost"], 10)

	def test_process_falls_back_to_all(self):
		process = {"All": {"x": 1}, "uPVC": {"x": 2}}
		self.assertEqual(C.pick_process(process, "uPVC"), {"x": 2})
		self.assertEqual(C.pick_process(process, "Wood"), {"x": 1})
		self.assertIsNone(C.pick_process({"uPVC": {}}, "Wood"))


class TestBom(unittest.TestCase):
	def test_aggregate_multiplies_by_opening_quantity(self):
		lines = lines_for(FRAME, [PROFILE_RATE])
		bom = C.aggregate_bom([(2, lines), (3, lines)])
		self.assertEqual(len(bom), 1)
		self.assertAlmostEqual(bom[0]["quantity"], 27.5)
		self.assertAlmostEqual(bom[0]["amount"], 110.0)

	def test_unpriced_flag_survives_aggregation(self):
		bom = C.aggregate_bom([(1, lines_for(FRAME, []))])
		self.assertEqual(bom[0]["priced"], 0)
		self.assertEqual(bom[0]["amount"], 0)


def estimate_input(**kw):
	s = sheet(
		rates=[PROFILE_RATE, GLASS_RATE, HW_RATE],
		process_rates=[{"technology": "All", "fabrication_per_sqm": 10, "fabrication_per_opening": 5, "installation_per_sqm": 4, "installation_per_opening": 1}],
	)
	comps = FRAME + [
		{"component_kind": "Glass", "qty": 1, "area_sqm": 1.2},
		{"component_kind": "Hardware", "hardware": "H1", "qty": 2},
	]
	cfg = {"technology": "Aluminium", "colour_finish": None, "glass_specification": "G1", "width_mm": 1000, "height_mm": 1500, "profile_wastage": 10, "components": comps}
	data = {
		"openings": [{"name": "OPN-1", "opening_ref": "W1", "floor": "1", "room": "Hall", "quantity": 2, "configuration": "CFG-1"}],
		"configs": {"CFG-1": cfg}, "catalog": CATALOG, "sheet": s, "conversion_rate": 1, "overhead_percent": 10, "margin_percent": 20,
	}
	data.update(kw)
	return data


class TestEstimate(unittest.TestCase):
	def test_end_to_end_numbers(self):
		out = C.build_estimate(estimate_input())
		self.assertEqual(out["errors"], [])
		(item,) = out["items"]
		self.assertAlmostEqual(item["unit_material"], 40.6)
		self.assertAlmostEqual(item["unit_fabrication"], 20)
		self.assertAlmostEqual(item["unit_installation"], 7)
		self.assertAlmostEqual(item["unit_overhead"], 6.76)
		self.assertAlmostEqual(item["unit_cost"], 74.36)
		self.assertAlmostEqual(item["unit_selling"], 89.232)
		t = out["totals"]
		self.assertAlmostEqual(t["total_cost"], 148.72)
		self.assertAlmostEqual(t["total_selling"], 178.464)
		self.assertAlmostEqual(t["total_margin"], 29.744)
		self.assertAlmostEqual(t["margin_of_selling_percent"], 16.67, places=2)
		self.assertEqual((t["total_openings"], t["total_units"], out["unpriced_count"]), (1, 2, 0))
		self.assertEqual([m["material_kind"] for m in out["materials"]], ["Profile", "Glass", "Hardware"])
		self.assertAlmostEqual(sum(m["amount"] for m in out["materials"]), 81.2)

	def test_currency_conversion_scales_everything(self):
		base = C.build_estimate(estimate_input())["totals"]["total_selling"]
		converted = C.build_estimate(estimate_input(conversion_rate=0.385))["totals"]["total_selling"]
		self.assertAlmostEqual(converted, base * 0.385, places=2)

	def test_opening_without_configuration_is_unpriced(self):
		data = estimate_input()
		data["openings"].append({"name": "OPN-2", "opening_ref": "W2", "quantity": 1, "configuration": None})
		out = C.build_estimate(data)
		self.assertEqual(out["unpriced_count"], 1)
		self.assertTrue(any("no approved configuration" in w for w in out["warnings"]))
		self.assertAlmostEqual(out["totals"]["total_selling"], 178.464)

	def test_missing_rate_flags_unpriced(self):
		data = estimate_input()
		data["sheet"]["rates"] = [PROFILE_RATE, GLASS_RATE]
		out = C.build_estimate(data)
		self.assertEqual(out["unpriced_count"], 1)
		self.assertEqual(out["items"][0]["unpriced_count"], 1)

	def test_missing_process_row_warns(self):
		data = estimate_input()
		data["sheet"]["process_rates"] = []
		out = C.build_estimate(data)
		self.assertGreaterEqual(out["unpriced_count"], 1)
		self.assertTrue(any("fabrication or installation" in w for w in out["warnings"]))

	def test_no_openings_and_bad_rate_are_errors(self):
		self.assertTrue(C.build_estimate(estimate_input(openings=[]))["errors"])
		self.assertTrue(C.build_estimate(estimate_input(conversion_rate=0))["errors"])

	def test_profile_wastage_resolution(self):
		settings = {"default_wastage_aluminium": 4, "default_wastage_upvc": 3, "default_wastage_wood": 12}
		self.assertEqual(C.profile_wastage_for(8, "Aluminium", settings), 8)
		self.assertEqual(C.profile_wastage_for(0, "Aluminium", settings), 4)
		self.assertEqual(C.profile_wastage_for(None, "Wood", settings), 12)
		self.assertEqual(C.profile_wastage_for(None, None, settings), 0)
