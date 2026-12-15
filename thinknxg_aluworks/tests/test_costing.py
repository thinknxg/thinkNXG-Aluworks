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


class TestBomByOpening(unittest.TestCase):
	COMPS = [
		{"component_kind": "Glass", "qty": 1, "area_sqm": 1.0},
		{"component_kind": "Hardware", "hardware": "H1", "qty": 2},
		{"component_kind": "Profile", "profile": "P1", "profile_role": "Frame", "qty": 2, "length_mm": 1000},
	]
	RATES = [PROFILE_RATE, GLASS_RATE, HW_RATE]

	def lines(self, comps=None):
		return lines_for(comps or self.COMPS, self.RATES, cfg={"glass_specification": "G1"})

	def test_rows_follow_the_components_table_and_stay_grouped_by_opening(self):
		a, b = self.lines(), self.lines(self.COMPS[::-1])
		rows = C.bom_by_opening([(2, a, {"opening_ref": "MW01-W-01", "configuration_title": "MW01-W-01 v1"}),
								 (1, b, {"opening_ref": "MW01-D-01", "configuration_title": "MW01-D-01 v2"})])
		self.assertEqual([(r["opening_ref"], r["material_kind"]) for r in rows],
						 [("MW01-W-01", "Glass"), ("MW01-W-01", "Hardware"), ("MW01-W-01", "Profile"),
						  ("MW01-D-01", "Profile"), ("MW01-D-01", "Hardware"), ("MW01-D-01", "Glass")])
		self.assertEqual({r["configuration_title"] for r in rows[:3]}, {"MW01-W-01 v1"})

	def test_the_same_material_in_two_openings_is_two_rows_with_the_same_total(self):
		lines = self.lines()
		by_opening = C.bom_by_opening([(2, lines, {"opening_ref": "A"}), (3, lines, {"opening_ref": "B"})])
		merged = C.aggregate_bom([(2, lines), (3, lines)])
		self.assertEqual(len(by_opening), 2 * len(merged))
		self.assertAlmostEqual(sum(r["amount"] for r in by_opening), sum(r["amount"] for r in merged))

	def test_finish_rows_follow_the_profiles(self):
		comps = [{"component_kind": "Glass", "qty": 1, "area_sqm": 1.0}] + FRAME
		lines = lines_for(comps, self.RATES, cfg={"colour_finish": "White", "glass_specification": "G1"},
						  finish_rows=TestMaterialFinishColumns.ROWS)
		kinds = [r["material_kind"] for r in C.bom_by_opening([(1, lines, {})])]
		self.assertEqual(kinds, ["Glass", "Profile", "Finish"])


class TestMaterialFinishColumns(unittest.TestCase):
	ROWS = [{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 2}, {"colour_finish": "White", "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.5}]

	def lines(self, comps, rates, conversion=1, finish="White", rows=None):
		return lines_for(comps, rates, cfg={"colour_finish": finish}, finish_rows=self.ROWS if rows is None else rows, conversion=conversion,
						 sheet_kw={"name": "CS-1"})

	def test_profile_and_finish_rows_show_the_cost_sheet_finish_rate(self):
		lines = self.lines(FRAME, [PROFILE_RATE])
		prof = [l for l in lines if l["material_kind"] == "Profile"][0]
		fin = [l for l in lines if l["material_kind"] == "Finish"][0]
		for l in (prof, fin):
			self.assertEqual((l["colour_finish"], l["finish_rate"], l["finish_basis"], l["finish_type"]), ("White", 0.5, "Per Metre", "Powder Coating"))
		self.assertEqual(prof["finish_rate_source"], "CS-1: Frame")
		self.assertEqual(fin["finish_rate"], fin["rate"])

	def test_rate_converts_like_the_finish_row(self):
		lines = self.lines(FRAME, [PROFILE_RATE], conversion=2)
		prof = [l for l in lines if l["material_kind"] == "Profile"][0]
		fin = [l for l in lines if l["material_kind"] == "Finish"][0]
		self.assertEqual((prof["finish_rate"], fin["rate"]), (1.0, 1.0))

	def test_unrelated_rows_carry_no_finish(self):
		comps = FRAME + [
			{"component_kind": "Profile", "profile": "P2", "profile_role": "Gasket", "qty": 1, "length_mm": 1000},
			{"component_kind": "Glass", "qty": 1, "area_sqm": 1.0},
			{"component_kind": "Hardware", "hardware": "H1", "qty": 2},
		]
		lines = self.lines(comps, [PROFILE_RATE, GLASS_RATE, HW_RATE, {"rate_for": "Profile", "profile": "P2", "rate_basis": "Per Metre", "rate": 1}])
		for l in lines:
			if l["material_kind"] in ("Glass", "Hardware") or l["profile"] == "P2":
				self.assertEqual((l["colour_finish"], l["finish_rate"]), (None, None), l["description"])

	def test_profile_with_its_own_finish_is_not_charged(self):
		comps = [{"component_kind": "Profile", "profile": "P3", "profile_role": "Frame", "qty": 1, "length_mm": 1000}]
		lines = self.lines(comps, [{"rate_for": "Profile", "profile": "P3", "rate_basis": "Per Metre", "rate": 1}])
		self.assertEqual((lines[0]["colour_finish"], lines[0]["finish_rate"]), ("Black", None))
		self.assertIn("not charged", lines[0]["finish_rate_source"])

	def test_same_profile_in_two_finishes_stays_two_rows(self):
		a = self.lines(FRAME, [PROFILE_RATE])
		b = self.lines(FRAME, [PROFILE_RATE], finish="Mill")
		merged = C.aggregate_bom([(1, a), (1, b)])
		self.assertEqual(len([l for l in merged if l["material_kind"] == "Profile"]), 2)

	def test_missing_finish_rate_is_explained(self):
		lines = self.lines(FRAME, [PROFILE_RATE], rows=[])
		prof = [l for l in lines if l["material_kind"] == "Profile"][0]
		self.assertEqual((prof["colour_finish"], prof["finish_rate"]), ("White", None))
		self.assertIn("No finish rate", prof["finish_rate_source"])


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

	def test_opening_series_is_carried_without_changing_the_numbers(self):
		plain = C.build_estimate(estimate_input())
		data = estimate_input()
		data["openings"][0]["opening_series"] = "MW01"
		out = C.build_estimate(data)
		self.assertEqual([i["opening_series"] for i in out["items"]], ["MW01"])
		self.assertTrue(out["materials"] and all(m["opening_series"] == "MW01" for m in out["materials"]))
		self.assertEqual(out["totals"], plain["totals"])
		self.assertEqual([m["amount"] for m in out["materials"]], [m["amount"] for m in plain["materials"]])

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


PROCESS_FULL = {
	"technology": "All", "fabrication_per_sqm": 10, "fabrication_per_opening": 5, "installation_per_sqm": 4, "installation_per_opening": 1,
	"labour_per_sqm": 2, "labour_per_opening": 1, "transport_per_sqm": 1, "transport_per_opening": 2,
}


def full_input(**kw):
	data = estimate_input(**kw)
	data["sheet"]["process_rates"] = [PROCESS_FULL]
	return data


def three_openings(**kw):
	data = full_input(**kw)
	base = data["openings"][0]
	data["openings"] = [dict(base, name=f"OPN-{i}", opening_ref=f"W{i}", quantity=1, opening_series="MW01") for i in (1, 2, 3)]
	return data


DEFAULTS = [
	{"project_opening": f"OPN-{i}", "opening_ref": f"W{i}", "opening_series": "MW01" if i < 3 else "MW02", "labour_per_opening": 40.0, "transport_per_opening": 4.0}
	for i in (1, 2, 3)
]
SHARED = {"labour_per_opening": 40.0, "transport_per_opening": 4.0}


class TestOpeningRates(unittest.TestCase):
	def test_every_opening_can_have_its_own_labour_and_transport(self):
		data = three_openings()
		data["opening_rates"] = [
			{"project_opening": "OPN-1", "labour_quantity": 1, "labour_per_opening": 100, "transport_quantity": 1, "transport_per_opening": 25},
			{"project_opening": "OPN-2", "labour_quantity": 1, "labour_per_opening": 150, "transport_quantity": 1, "transport_per_opening": 35},
			{"project_opening": "OPN-3", "labour_quantity": 1, "labour_per_opening": 120, "transport_quantity": 1, "transport_per_opening": 30},
		]
		out = C.build_estimate(data)
		self.assertEqual(out["errors"], [])
		self.assertEqual([i["unit_labour"] for i in out["items"]], [100.0, 150.0, 120.0])
		self.assertEqual([i["unit_transport"] for i in out["items"]], [25.0, 35.0, 30.0])
		self.assertEqual((out["lump"]["labour_rate"], out["lump"]["transport_rate"]), (370.0, 90.0))

	def test_quantity_times_rate_is_the_amount_of_the_opening(self):
		data = three_openings()
		data["opening_rates"] = [{"project_opening": "OPN-1", "labour_quantity": 2, "labour_per_opening": 50, "transport_quantity": 25, "transport_per_opening": 4}]
		out = C.build_estimate(data)
		self.assertEqual((out["items"][0]["unit_labour"], out["items"][0]["unit_transport"]), (100.0, 100.0))
		self.assertEqual(C.opening_rate_amounts({"labour_quantity": 25, "labour_per_opening": 4, "transport_quantity": 25, "transport_per_opening": 4})["transport_amount"], 100.0)

	def test_an_opening_row_beats_a_series_row_and_the_estimate(self):
		data = three_openings(labour={"quantity": 3, "rate": 10})
		data["opening_rates"] = [
			{"opening_series": "MW01", "labour_quantity": 1, "labour_per_opening": 60},  # older estimate: a series row
			{"project_opening": "OPN-2", "labour_quantity": 1, "labour_per_opening": 150},
		]
		out = C.build_estimate(data)
		self.assertEqual(out["errors"], [])
		self.assertEqual(out["lump"]["labour_rate"], 210.0)  # series row spread over OPN-1 and OPN-3 (60), plus OPN-2 (150)
		self.assertEqual(out["items"][1]["unit_labour"], 150.0)

	def test_the_same_opening_twice_is_an_error(self):
		data = three_openings()
		data["opening_rates"] = [{"project_opening": "OPN-1"}, {"project_opening": "OPN-1"}]
		self.assertTrue(C.build_estimate(data)["errors"])

	def test_a_row_is_made_for_every_opening_from_the_cost_sheet(self):
		rows = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		self.assertEqual([r["project_opening"] for r in rows], ["OPN-1", "OPN-2", "OPN-3"])
		self.assertTrue(all(r["labour_per_opening"] == 40 and r["transport_per_opening"] == 4 and not r["individual"] for r in rows))
		self.assertTrue(all(r["labour_rate"] == 0 and r["transport_amount"] == 0 for r in rows))  # no quantity yet

	def test_a_new_row_starts_from_the_shared_rates_when_the_user_changed_them(self):
		rows = C.sync_opening_rate_rows(DEFAULTS, [], {"labour_per_opening": 55.0, "transport_per_opening": 4.0}, SHARED)
		self.assertEqual([r["labour_per_opening"] for r in rows], [55.0] * 3)

	def test_typed_quantities_and_rates_survive_and_mark_the_opening_individual(self):
		saved = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		typed = [dict(r) for r in saved]
		typed[1].update(labour_quantity=3, labour_per_opening=150)
		rows = C.sync_opening_rate_rows(DEFAULTS, typed, SHARED, SHARED, shared_before=SHARED, before_rows=saved)
		self.assertEqual((rows[1]["labour_quantity"], rows[1]["labour_per_opening"], rows[1]["labour_rate"], rows[1]["individual"]), (3, 150, 450.0, 1))
		self.assertEqual((rows[0]["individual"], rows[2]["individual"]), (0, 0))
		again = C.sync_opening_rate_rows(DEFAULTS, rows, SHARED, SHARED, shared_before=SHARED, before_rows=rows)  # saving again changes nothing
		self.assertEqual(again, rows)

	def test_a_shared_rate_the_form_already_applied_does_not_make_the_opening_individual(self):
		saved = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		now = {"labour_per_opening": 130.0, "transport_per_opening": 150.0}
		sent = [dict(r, labour_per_opening=130.0, transport_per_opening=150.0) for r in saved]  # what the form sends after the shared rate changed
		rows = C.sync_opening_rate_rows(DEFAULTS, sent, now, SHARED, shared_before=SHARED, before_rows=saved)
		self.assertEqual([(r["individual"], r["labour_per_opening"], r["transport_per_opening"]) for r in rows], [(0, 130.0, 150.0)] * 3)
		sent[0]["labour_per_opening"] = 99.0  # a different value is typed
		rows = C.sync_opening_rate_rows(DEFAULTS, sent, now, SHARED, shared_before=SHARED, before_rows=saved)
		self.assertEqual((rows[0]["individual"], rows[1]["individual"]), (1, 0))

	def test_a_changed_shared_rate_reaches_the_shared_openings_only(self):
		saved = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		typed = [dict(r) for r in saved]
		typed[1].update(labour_per_opening=150)
		saved = C.sync_opening_rate_rows(DEFAULTS, typed, SHARED, SHARED, shared_before=SHARED, before_rows=saved)
		now = {"labour_per_opening": 45.0, "transport_per_opening": 4.0}
		rows = C.sync_opening_rate_rows(DEFAULTS, saved, now, SHARED, shared_before=SHARED, before_rows=saved)
		self.assertEqual([r["labour_per_opening"] for r in rows], [45.0, 150.0, 45.0])

	def test_a_new_cost_sheet_resets_shared_openings_but_not_individual_ones(self):
		saved = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		typed = [dict(r) for r in saved]
		typed[0].update(transport_per_opening=9)
		saved = C.sync_opening_rate_rows(DEFAULTS, typed, SHARED, SHARED, shared_before=SHARED, before_rows=saved)
		new_defaults = [dict(d, labour_per_opening=70.0, transport_per_opening=7.0) for d in DEFAULTS]
		new_shared = {"labour_per_opening": 70.0, "transport_per_opening": 7.0}
		rows = C.sync_opening_rate_rows(new_defaults, saved, new_shared, new_shared, shared_before=SHARED, before_rows=saved, sheet_changed=True)
		self.assertEqual([(r["labour_per_opening"], r["transport_per_opening"]) for r in rows], [(40.0, 9.0), (70.0, 7.0), (70.0, 7.0)])

	def test_rows_of_closed_openings_go_and_older_series_rows_stay(self):
		old = {"opening_series": "MW01", "labour_quantity": 2, "labour_per_opening": 50}
		rows = C.sync_opening_rate_rows(DEFAULTS[:2], [old, {"project_opening": "OPN-9", "labour_quantity": 1}], SHARED, SHARED)
		self.assertEqual([r.get("project_opening") for r in rows], ["OPN-1", "OPN-2", None])
		self.assertEqual(rows[2]["labour_rate"], 100.0)

	def test_apply_to_all_a_series_or_selected_openings(self):
		rows = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		out, applied, skipped = C.apply_shared_opening_rates(rows, "All Openings", {"labour_quantity": 1, "labour_per_opening": 100})
		self.assertEqual((applied, skipped), (3, 0))
		self.assertEqual([r["labour_rate"] for r in out], [100.0] * 3)
		self.assertEqual([r["transport_per_opening"] for r in out], [4.0] * 3)  # what was not given stays
		out, applied, _ = C.apply_shared_opening_rates(rows, "Series", {"transport_quantity": 2, "transport_per_opening": 10}, series="MW02")
		self.assertEqual((applied, [r["transport_amount"] for r in out]), (1, [0.0, 0.0, 20.0]))
		out, applied, _ = C.apply_shared_opening_rates(rows, "Selected Openings", {"labour_quantity": 1}, openings=["OPN-1", "OPN-3"])
		self.assertEqual((applied, [r["labour_rate"] for r in out]), (2, [40.0, 0.0, 40.0]))

	def test_apply_keeps_individual_openings_unless_overwrite_is_chosen(self):
		rows = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		rows[1].update(individual=1, labour_per_opening=150)
		out, applied, skipped = C.apply_shared_opening_rates(rows, "All Openings", {"labour_per_opening": 100})
		self.assertEqual((applied, skipped, [r["labour_per_opening"] for r in out]), (2, 1, [100.0, 150.0, 100.0]))
		out, applied, skipped = C.apply_shared_opening_rates(rows, "All Openings", {"labour_per_opening": 100}, overwrite=True)
		self.assertEqual((applied, skipped, out[1]["individual"], out[1]["labour_per_opening"]), (3, 0, 0, 100.0))

	def test_apply_needs_something_to_apply_and_somewhere_to_apply_it(self):
		rows = C.sync_opening_rate_rows(DEFAULTS, [], SHARED, SHARED)
		for args in (("All Openings", {}), ("Series", {"labour_quantity": 1}), ("Selected Openings", {"labour_quantity": 1}), ("All Openings", {"labour_quantity": -1}), ("Nowhere", {"labour_quantity": 1})):
			with self.assertRaises(ValueError):
				C.apply_shared_opening_rates(rows, *args)


class TestEstimateComponents(unittest.TestCase):
	def test_labour_transport_contingency_build_up(self):
		out = C.build_estimate(full_input(contingency_percent=5))
		self.assertEqual(out["errors"], [])
		(i,) = out["items"]
		self.assertAlmostEqual(i["unit_labour"], 4.0)	  # 2 per m2 x 1.5 m2 + 1
		self.assertAlmostEqual(i["unit_transport"], 3.5)   # 1 per m2 x 1.5 m2 + 2

	def test_direct_contingency_overhead_margin_order(self):
		out = C.build_estimate(full_input(contingency_percent=5))
		(i,) = out["items"]
		direct = i["unit_material"] + i["unit_fabrication"] + i["unit_labour"] + i["unit_installation"] + i["unit_transport"]
		self.assertAlmostEqual(i["unit_contingency"], direct * 0.05, places=2)
		self.assertAlmostEqual(i["unit_overhead"], (direct + i["unit_contingency"]) * 0.10, places=2)
		self.assertAlmostEqual(i["unit_cost"], direct + i["unit_contingency"] + i["unit_overhead"], places=2)
		self.assertAlmostEqual(i["unit_selling"], i["unit_cost"] * 1.2, places=2)

	def test_a_contingency_amount_is_spread_over_the_direct_cost(self):
		out = C.build_estimate(full_input(contingency_amount=50))
		self.assertEqual(out["errors"], [])
		self.assertAlmostEqual(out["totals"]["total_contingency"], 50, delta=0.05)
		base = C.build_estimate(full_input())["totals"]
		self.assertAlmostEqual(out["totals"]["total_material"], base["total_material"])
		direct = sum(out["totals"][k] for k in ("total_material", "total_fabrication", "total_labour", "total_installation", "total_transport"))
		self.assertAlmostEqual(out["totals"]["total_cost"], (direct + 50) * 1.10, delta=0.1)  # overhead is charged on direct + contingency

	def test_a_contingency_amount_replaces_the_percentage(self):
		with_both = C.build_estimate(full_input(contingency_percent=9, contingency_amount=20))["totals"]
		amount_only = C.build_estimate(full_input(contingency_amount=20))["totals"]
		self.assertEqual(with_both["total_contingency"], amount_only["total_contingency"])
		self.assertAlmostEqual(with_both["total_contingency"], 20, delta=0.05)

	def test_a_contingency_amount_follows_the_direct_cost_of_each_opening(self):
		data = full_input(contingency_amount=60)
		data["openings"].append({"name": "OPN-2", "opening_ref": "W2", "floor": "1", "room": "Hall", "quantity": 1, "configuration": "CFG-2"})
		data["configs"]["CFG-2"] = dict(data["configs"]["CFG-1"], width_mm=2000, height_mm=2000)
		out = C.build_estimate(data)
		self.assertEqual(out["errors"], [])
		a, b = out["items"]
		share = lambda i: i["unit_contingency"] * i["quantity"]
		direct = lambda i: (i["unit_material"] + i["unit_fabrication"] + i["unit_labour"] + i["unit_installation"] + i["unit_transport"]) * i["quantity"]
		self.assertAlmostEqual(share(a) / direct(a), share(b) / direct(b), places=2)
		self.assertAlmostEqual(share(a) + share(b), 60, delta=0.05)

	def test_a_contingency_amount_cannot_be_negative_or_have_nothing_to_spread_over(self):
		self.assertTrue(C.build_estimate(full_input(contingency_amount=-1))["errors"])
		empty = estimate_input(contingency_amount=10)
		empty["configs"]["CFG-1"]["components"] = []
		empty["sheet"]["process_rates"] = []
		self.assertTrue(C.build_estimate(empty)["errors"])

	def test_labour_and_transport_rate_are_quantity_times_rate(self):
		out = C.build_estimate(full_input(labour={"quantity": 10, "rate": 7}, transport={"quantity": 3, "rate": 20}))
		self.assertEqual(out["errors"], [])
		self.assertEqual((out["lump"]["labour_rate"], out["lump"]["transport_rate"]), (70.0, 60.0))
		self.assertAlmostEqual(out["totals"]["total_labour"], 70.0, delta=0.05)
		self.assertAlmostEqual(out["totals"]["total_transport"], 60.0, delta=0.05)
		converted = C.build_estimate(full_input(labour={"quantity": 10, "rate": 7}, conversion_rate=0.5))
		self.assertAlmostEqual(converted["totals"]["total_labour"], 35.0, delta=0.05)

	def test_an_opening_series_rate_replaces_the_estimate_rate_for_its_openings(self):
		data = full_input(labour={"quantity": 10, "rate": 7})
		data["openings"][0]["opening_series"] = "MW01"
		data["opening_rates"] = [{"opening_series": "MW01", "labour_quantity": 2, "labour_per_opening": 50}]
		out = C.build_estimate(data)
		self.assertAlmostEqual(out["totals"]["total_labour"], 100.0, delta=0.05)
		self.assertEqual(out["lump"]["labour_rate"], 100.0)

	def test_a_material_override_changes_this_estimate_only(self):
		sheet_before = [dict(r) for r in estimate_input()["sheet"]["rates"]]
		data = estimate_input()
		base = C.build_estimate(data)["totals"]["total_material"]
		data["rate_overrides"] = [{"rate_for": "Glass", "glass_specification": "G1", "rate": GLASS_RATE["rate"] * 2}]
		out = C.build_estimate(data)
		self.assertGreater(out["totals"]["total_material"], base)
		self.assertEqual(data["sheet"]["rates"], sheet_before)  # the cost sheet is not touched

	def _technology_input(self, sheet_rates=(), overrides=()):
		catalog = {**CATALOG, "profiles": {**CATALOG["profiles"], "P1": {**CATALOG["profiles"]["P1"], "material_technology": "Aluminium"}}}
		data = estimate_input(catalog=catalog, rate_overrides=list(overrides))
		data["sheet"]["rates"] = data["sheet"]["rates"] + list(sheet_rates)
		return data

	def test_a_technology_rate_prices_every_profile_of_that_technology(self):
		base = C.build_estimate(self._technology_input())["totals"]["total_material"]
		tech = {"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Metre", "rate": 8}
		out = C.build_estimate(self._technology_input(sheet_rates=[tech]))
		self.assertGreater(out["totals"]["total_material"], base)  # 8 replaces the sheet's 4 for the profile
		other = C.build_estimate(self._technology_input(sheet_rates=[{**tech, "technology": "uPVC"}]))
		self.assertAlmostEqual(other["totals"]["total_material"], base)  # another technology changes nothing

	def test_a_profile_override_beats_the_technology_rate_which_beats_the_sheet_rate(self):
		tech = {"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Metre", "rate": 8}
		by_tech = C.build_estimate(self._technology_input(sheet_rates=[tech]))["totals"]["total_material"]
		override = {"rate_for": "Profile", "profile": "P1", "rate": 12}
		by_profile = C.build_estimate(self._technology_input(sheet_rates=[tech], overrides=[override]))["totals"]["total_material"]
		self.assertGreater(by_profile, by_tech)
		estimate_tech = {"rate_for": "Profile Technology", "technology": "Aluminium", "rate": 2}
		lower = C.build_estimate(self._technology_input(sheet_rates=[tech], overrides=[estimate_tech]))["totals"]["total_material"]
		self.assertLess(lower, by_tech)  # the estimate's technology rate replaces the sheet's

	def test_the_technology_rate_leaves_hardware_and_glass_alone(self):
		base = C.build_estimate(self._technology_input())["totals"]["total_material"]
		same = {"rate_for": "Profile Technology", "technology": "Aluminium", "rate_basis": "Per Metre", "rate": PROFILE_RATE["rate"]}
		out = C.build_estimate(self._technology_input(sheet_rates=[same]))["totals"]["total_material"]
		self.assertAlmostEqual(out, base)  # the same price for the profile moves nothing else

	def test_new_charges_are_zero_when_the_sheet_has_none(self):
		out = C.build_estimate(estimate_input())
		(i,) = out["items"]
		self.assertEqual((i["unit_labour"], i["unit_transport"], i["unit_contingency"]), (0, 0, 0))
		self.assertAlmostEqual(out["totals"]["total_selling"], 178.464)

	def test_tax_and_grand_total(self):
		out = C.build_estimate(full_input(tax_percent=5))
		t = out["totals"]
		self.assertAlmostEqual(t["total_tax"], t["total_selling"] * 0.05, places=2)
		self.assertAlmostEqual(t["grand_total"], t["total_selling"] + t["total_tax"], places=2)
		self.assertEqual(C.build_estimate(full_input())["totals"]["total_tax"], 0)


class TestItemCostSheet(unittest.TestCase):
	def test_lines_add_up_to_the_direct_cost(self):
		out = C.build_estimate(full_input(contingency_percent=3))
		(i,) = out["items"]
		lines = [c for c in out["item_costs"] if c["project_opening"] == i["project_opening"]]
		direct = i["unit_material"] + i["unit_fabrication"] + i["unit_labour"] + i["unit_installation"] + i["unit_transport"]
		self.assertAlmostEqual(sum(c["unit_amount"] for c in lines), direct, places=2)
		self.assertEqual({c["line_kind"] for c in lines}, {"Profile", "Glass", "Hardware", "Fabrication", "Labour", "Installation", "Transport"})
		self.assertEqual(C.verify_estimate(out), [])

	def test_totals_scale_with_the_opening_quantity(self):
		out = C.build_estimate(full_input())
		for c in out["item_costs"]:
			self.assertAlmostEqual(c["total_amount"], c["unit_amount"] * 2, places=2)

	def test_verification_catches_a_wrong_breakdown(self):
		out = C.build_estimate(full_input())
		out["item_costs"][0]["unit_amount"] += 5
		self.assertTrue(any("cost sheet lines add up" in p for p in C.verify_estimate(out)))

	def test_verification_catches_a_wrong_grand_total(self):
		out = C.build_estimate(full_input(tax_percent=5))
		out["totals"]["grand_total"] += 1
		self.assertTrue(any("grand total" in p for p in C.verify_estimate(out)))

	def test_dimension_change_reprices_through_the_same_engine(self):
		small, big = full_input(), full_input()
		big["configs"]["CFG-1"] = {**big["configs"]["CFG-1"], "width_mm": 2000, "height_mm": 2000}
		a, b = C.build_estimate(small)["items"][0], C.build_estimate(big)["items"][0]
		self.assertGreater(b["unit_fabrication"], a["unit_fabrication"])
		self.assertAlmostEqual(b["unit_labour"], 2 * 4.0 + 1)  # 2 per m2 x 4 m2 + 1


class TestSections(unittest.TestCase):
	def two_buildings(self):
		data = full_input(contingency_percent=2, tax_percent=5)
		data["openings"] = [
			{"name": "OPN-1", "opening_ref": "W1", "building": "Tower A", "floor": "1", "quantity": 2, "configuration": "CFG-1"},
			{"name": "OPN-2", "opening_ref": "W2", "building": "Tower B", "floor": "1", "quantity": 3, "configuration": "CFG-1"},
			{"name": "OPN-3", "opening_ref": "W3", "building": "Tower A", "floor": "2", "quantity": 1, "configuration": "CFG-1"},
		]
		return C.build_estimate(data)

	def test_sections_group_by_building(self):
		out = self.two_buildings()
		self.assertEqual(sorted(s["section"] for s in out["sections"]), ["Tower A", "Tower B"])
		a = [s for s in out["sections"] if s["section"] == "Tower A"][0]
		self.assertEqual((a["openings"], a["units"]), (2, 3))

	def test_sections_add_up_to_the_estimate(self):
		out = self.two_buildings()
		t = out["totals"]
		for key in ("total_material", "total_labour", "total_transport", "total_contingency", "total_overhead", "total_cost", "total_selling"):
			self.assertAlmostEqual(sum(s[key] for s in out["sections"]), t[key], places=1, msg=key)
		self.assertEqual(C.verify_estimate(out), [])

	def test_opening_without_building_goes_to_general(self):
		out = C.build_estimate(full_input())
		self.assertEqual([s["section"] for s in out["sections"]], ["General"])


FINISHES = {
	"White": {"finish_type": "Powder Coating", "default_rate": 2.0, "default_rate_basis": "Per Kg"},
	"Black": {"finish_type": "Powder Coating", "default_rate": 2.5, "default_rate_basis": "Per Kg"},
	"Bronze": {"finish_type": "Anodizing", "default_rate": 0.9, "default_rate_basis": "Per Metre"},
	"Mill": {"finish_type": "Mill Finish", "default_rate": 1.0},
	"Plain": {"finish_type": "Paint", "default_rate": 0},
}


class TestFinishByProfileType(unittest.TestCase):
	ROWS = [{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 2},
			{"colour_finish": "White", "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.5}]

	def test_row_for_the_profile_type_wins_over_the_all_types_row(self):
		fin = [l for l in lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=self.ROWS) if l["material_kind"] == "Finish"]
		self.assertEqual(len(fin), 1)
		self.assertAlmostEqual(fin[0]["amount"], 2.75)
		self.assertIn("Frame", fin[0]["description"])

	def test_other_profile_types_fall_back_to_the_all_types_row(self):
		rows = [self.ROWS[0], {"colour_finish": "White", "profile_role": "Sash", "rate_basis": "Per Metre", "rate": 9}]
		fin = [l for l in lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=rows) if l["material_kind"] == "Finish"]
		self.assertAlmostEqual(fin[0]["amount"], 13.75)

	def test_only_a_type_row_leaves_other_types_unpriced(self):
		lines = lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=[self.ROWS[1]])
		self.assertAlmostEqual(sum(l["amount"] for l in lines if l["material_kind"] == "Finish"), 2.75)

	def test_one_row_per_finish_and_profile_type(self):
		ok = C.cost_sheet_errors(sheet(finish_rates=self.ROWS))
		self.assertFalse([e for e in ok if "Finish rate" in e])
		dup = C.cost_sheet_errors(sheet(finish_rates=self.ROWS + [dict(self.ROWS[1])]))
		self.assertTrue(any("already has a rate for Frame" in e for e in dup))


class TestComponentFinish(unittest.TestCase):
	RATES = {("White", ""): {"rate": 2.0, "basis": "Per Kg"}, ("White", "Frame"): {"rate": 0.5, "basis": "Per Metre"}}

	def show(self, role, own=None, finish="White", ftype="Powder Coating", rates=None, sheet="CS-1"):
		return C.component_finish(finish, ftype, own, role, self.RATES if rates is None else rates, sheet, {"Own": "Anodizing"})

	def test_profile_type_row_beats_the_all_types_row(self):
		r = self.show("Frame")
		self.assertEqual((r["finish_rate"], r["finish_basis"], r["finish_rate_source"]), (0.5, "Per Metre", "CS-1: Frame"))
		r = self.show("Sash")
		self.assertEqual((r["finish_rate"], r["finish_basis"], r["finish_rate_source"]), (2.0, "Per Kg", "CS-1: all profile types"))
		self.assertEqual((r["colour_finish"], r["finish_type"]), ("White", "Powder Coating"))

	def test_no_finish_no_rate(self):
		self.assertTrue(all(v is None for v in self.show("Frame", finish=None, ftype=None).values()))

	def test_gaskets_and_reinforcement_show_nothing(self):
		for role in ("Gasket", "Reinforcement"):
			self.assertTrue(all(v is None for v in self.show(role).values()))

	def test_profile_with_its_own_finish_is_not_charged(self):
		r = self.show("Frame", own="Own")
		self.assertEqual((r["colour_finish"], r["finish_type"], r["finish_rate"]), ("Own", "Anodizing", None))

	def test_missing_rate_sheet_and_mill_finish_are_explained(self):
		self.assertIn("No finish rate", self.show("Frame", rates={})["finish_rate_source"])
		self.assertIn("No cost sheet", self.show("Frame", sheet=None)["finish_rate_source"])
		self.assertEqual(self.show("Frame", finish="Mill", ftype="Mill Finish")["finish_rate"], 0.0)

	def test_rows_price_the_same_as_the_estimate(self):
		"""The Components table and the estimate use one lookup: the rate shown for the frame is the rate the estimate charges."""
		rows = [{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 2}, {"colour_finish": "White", "profile_role": "Frame", "rate_basis": "Per Metre", "rate": 0.5}]
		fin = [l for l in lines_for(FRAME, [PROFILE_RATE], cfg={"colour_finish": "White"}, finish_rows=rows) if l["material_kind"] == "Finish"][0]
		self.assertEqual(fin["rate"], self.show("Frame")["finish_rate"])


class TestDefaultAndBulkFinishRates(unittest.TestCase):
	def test_defaults_skip_mill_finish_and_unpriced_finishes(self):
		rows = C.default_finish_rows(FINISHES)
		self.assertEqual([r["colour_finish"] for r in rows], ["Black", "Bronze", "White"])
		self.assertEqual([(r["rate_basis"], r["rate"]) for r in rows], [("Per Kg", 2.5), ("Per Metre", 0.9), ("Per Kg", 2.0)])
		self.assertTrue(all(r["profile_role"] == "" for r in rows))

	def test_add_missing_keeps_what_is_there(self):
		rows, n = C.bulk_change_finish_rates([{"colour_finish": "White", "rate_basis": "Per Kg", "rate": 3.3}], FINISHES, "Add Missing")
		self.assertEqual(n, {"changed": 0, "added": 2})
		self.assertEqual({r["colour_finish"]: r["rate"] for r in rows}, {"White": 3.3, "Black": 2.5, "Bronze": 0.9})

	def test_increase_by_finish_type_only(self):
		base, _ = C.bulk_change_finish_rates([], FINISHES, "Add Missing")
		rows, n = C.bulk_change_finish_rates(base, FINISHES, "Increase by %", 10, finish_type="Powder Coating")
		self.assertEqual(n["changed"], 2)
		self.assertEqual({r["colour_finish"]: r["rate"] for r in rows}, {"White": 2.2, "Black": 2.75, "Bronze": 0.9})

	def test_profile_type_adds_rows_and_changes_only_those(self):
		base, _ = C.bulk_change_finish_rates([], FINISHES, "Add Missing")
		rows, n = C.bulk_change_finish_rates(base, FINISHES, "Set Rate", 4, finish_type="Powder Coating", profile_role="Frame", add_missing=True, rate_basis="Per Metre")
		self.assertEqual(n, {"changed": 2, "added": 2})
		frame = {(r["colour_finish"], r["profile_role"]): (r["rate"], r["rate_basis"]) for r in rows}
		self.assertEqual(frame[("White", "Frame")], (4, "Per Metre"))
		self.assertEqual(frame[("Black", "Frame")], (4, "Per Metre"))
		self.assertEqual(frame[("White", "")], (2.0, "Per Kg"))
		self.assertNotIn(("Bronze", "Frame"), frame)

	def test_new_type_rows_start_from_the_all_types_rate(self):
		base = [{"colour_finish": "White", "rate_basis": "Per Metre", "rate": 7}]
		rows, n = C.bulk_change_finish_rates(base, FINISHES, "Add Missing", finish_type="Powder Coating", profile_role="Sash")
		sash = [r for r in rows if r["profile_role"] == "Sash" and r["colour_finish"] == "White"][0]
		self.assertEqual((sash["rate"], sash["rate_basis"]), (7, "Per Metre"))

	def test_decrease_and_reset(self):
		base, _ = C.bulk_change_finish_rates([], FINISHES, "Add Missing")
		down, _ = C.bulk_change_finish_rates(base, FINISHES, "Decrease by %", 50)
		self.assertEqual({r["colour_finish"]: r["rate"] for r in down}, {"White": 1.0, "Black": 1.25, "Bronze": 0.45})
		reset, n = C.bulk_change_finish_rates(down, FINISHES, "Reset to Default Rate")
		self.assertEqual({r["colour_finish"]: r["rate"] for r in reset}, {"White": 2.0, "Black": 2.5, "Bronze": 0.9})
		self.assertEqual(n["changed"], 3)

	def test_bad_values_are_refused(self):
		for mode, value in (("Set Rate", 0), ("Increase by %", 0), ("Decrease by %", 100), ("Nonsense", 1)):
			with self.assertRaises(ValueError):
				C.bulk_change_finish_rates([], FINISHES, mode, value)
		with self.assertRaises(ValueError):
			C.bulk_change_finish_rates([], FINISHES, "Set Rate", 1, rate_basis="Per Bar")


class TestLargeQuantities(unittest.TestCase):
	def test_big_quantities_do_not_trip_the_consistency_check(self):
		data = full_input(contingency_percent=2.5, tax_percent=5)
		data["sheet"]["rates"] = [{**PROFILE_RATE, "rate": 4.1237}, {**GLASS_RATE, "rate": 9.9731}, {**HW_RATE, "rate": 3.3333}]
		data["openings"] = [
			{"name": f"OPN-{n}", "opening_ref": f"W{n}", "building": b, "floor": "1", "quantity": q, "configuration": "CFG-1"}
			for n, (b, q) in enumerate([("Tower A", 987), ("Tower B", 1234), ("Tower A", 351), ("Tower C", 77)], 1)
		]
		out = C.build_estimate(data)
		self.assertEqual(out["errors"], [])
		self.assertEqual(C.verify_estimate(out), [])
		t = out["totals"]
		self.assertAlmostEqual(sum(s["total_margin"] for s in out["sections"]), t["total_margin"], delta=0.05)


class TestBreakdownAndCompare(unittest.TestCase):
	def test_breakdown_adds_up_to_selling(self):
		t = C.build_estimate(full_input(contingency_percent=4))["totals"]
		split = C.cost_breakdown(t)
		self.assertAlmostEqual(sum(p["amount"] for p in split), t["total_selling"], places=1)
		self.assertAlmostEqual(sum(p["percent"] for p in split), 100, delta=0.2)
		self.assertEqual([p["category"] for p in split][:3], ["Materials", "Fabrication", "Labour"])

	def test_compare_added_removed_changed_same(self):
		old = [{"project_opening": "A", "opening_ref": "W1", "quantity": 2, "unit_cost": 10, "unit_selling": 12, "total_cost": 20, "total_selling": 24},
			   {"project_opening": "B", "opening_ref": "W2", "quantity": 1, "unit_cost": 5, "unit_selling": 6, "total_cost": 5, "total_selling": 6},
			   {"project_opening": "C", "opening_ref": "W3", "quantity": 1, "unit_cost": 7, "unit_selling": 8, "total_cost": 7, "total_selling": 8}]
		new = [{"project_opening": "A", "opening_ref": "W1", "quantity": 3, "unit_cost": 10, "unit_selling": 12, "total_cost": 30, "total_selling": 36},
			   {"project_opening": "C", "opening_ref": "W3", "quantity": 1, "unit_cost": 7, "unit_selling": 8, "total_cost": 7, "total_selling": 8},
			   {"project_opening": "D", "opening_ref": "W4", "quantity": 1, "unit_cost": 9, "unit_selling": 10, "total_cost": 9, "total_selling": 10}]
		rows = {r["opening_ref"]: r for r in C.compare_estimates(old, new)}
		self.assertEqual({k: v["status"] for k, v in rows.items()}, {"W1": "Changed", "W2": "Removed", "W3": "Same", "W4": "Added"})
		self.assertAlmostEqual(rows["W1"]["diff_total_selling"], 12)
		self.assertAlmostEqual(rows["W2"]["diff_total_selling"], -6)
		self.assertAlmostEqual(rows["W4"]["diff_total_cost"], 9)


class TestNewCostSheetFields(unittest.TestCase):
	def test_negative_labour_or_transport_rejected(self):
		for f in ("labour_per_sqm", "labour_per_opening", "transport_per_sqm", "transport_per_opening"):
			s = sheet(process_rates=[{"technology": "All", f: -1}])
			self.assertTrue(any("cannot be negative" in e for e in C.cost_sheet_errors(s)), f)

	def test_contingency_limits(self):
		self.assertTrue(any("Contingency" in e for e in C.cost_sheet_errors(sheet(contingency_percent=-1))))
		self.assertFalse(any("Contingency" in e for e in C.cost_sheet_errors(sheet(contingency_percent=5))))

	def test_conversion_rate_scales_the_new_charges(self):
		base = C.build_estimate(full_input())["items"][0]
		half = C.build_estimate(full_input(conversion_rate=0.5))["items"][0]
		self.assertAlmostEqual(half["unit_labour"], base["unit_labour"] * 0.5, places=2)
		self.assertAlmostEqual(half["unit_transport"], base["unit_transport"] * 0.5, places=2)

