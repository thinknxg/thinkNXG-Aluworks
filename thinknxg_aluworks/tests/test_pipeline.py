import unittest

from thinknxg_aluworks.calculators import pipeline as P
from thinknxg_aluworks.calculators.resolve import resolve_hardware, resolve_profile
from thinknxg_aluworks.calculators.rules import rule_errors
from thinknxg_aluworks.calculators.status import label_for, pick_current

SERIES = "SYS-S1"
LAYOUT = {
	"name": "2 Panel Sliding", "applicable_technology": "All", "columns": 2, "rows": 1, "frame_face_mm": 50, "mullion_face_mm": 0,
	"panels": [{"row_no": 1, "col_no": 1, "panel_type": "Sliding Left"}, {"row_no": 1, "col_no": 2, "panel_type": "Sliding Right"}],
}


def line(kind, **kw):
	return {"component_kind": kind, **kw}


RULES = [
	{"name": "R1", "product_system": "SYS", "applies_to": "Frame", "lines": [
		line("Profile", profile_role="Frame", length_formula="W", qty_formula="2"),
		line("Profile", profile_role="Frame", length_formula="H", qty_formula="2"),
	]},
	{"name": "R2", "product_system": "SYS", "applies_to": "Vertical Mullion", "lines": [
		line("Profile", profile_role="Interlock", length_formula="CH", qty_formula="COLS - 1")]},
	{"name": "R3", "product_system": "SYS", "applies_to": "Any Panel",
	 "constants": [{"constant_name": "overlap", "value": 40}, {"constant_name": "ded", "value": 60}],
	 "lines": [
		 line("Profile", profile_role="Sash", length_formula="PW + overlap", qty_formula="2"),
		 line("Glass", width_formula="PW + overlap - ded", height_formula="PH - ded"),
		 line("Hardware", hardware_type="Roller", qty_formula="2"),
		 line("Hardware", hardware_type="Handle", qty_formula="1", condition="PW > 1500"),
	 ]},
]
CATALOG = {
	"system": {"material_technology": "Aluminium"},
	"limits": {"product_system": "SYS", "min_width_mm": 600, "max_width_mm": 3600, "min_height_mm": 600, "max_height_mm": 2400, "max_sash_weight_kg": 40},
	"profiles": [
		{"name": "P1", "profile_code": "F1", "profile_role": "Frame", "product_series": SERIES, "item": "ITM-F"},
		{"name": "P2", "profile_code": "S1", "profile_role": "Sash", "product_series": SERIES, "colour_finish": "White"},
		{"name": "P3", "profile_code": "I1", "profile_role": "Interlock", "product_series": SERIES},
	],
	"hardware": [{"name": "H1", "hardware_code": "RL", "hardware_type": "Roller", "material_technology": "Aluminium", "max_sash_weight_kg": 30}],
	"glass": {"name": "G6", "weight_kg_per_sqm": 15.0, "item": "ITM-G"},
}
CATALOG["profiles_by_name"] = {p["name"]: p for p in CATALOG["profiles"]}
CFG = {"product_system": "SYS", "product_series": SERIES, "layout_template": "L", "width_mm": 1800, "height_mm": 1200, "colour_finish": "White"}


class TestPipeline(unittest.TestCase):
	def run_it(self, **cfg):
		return P.run({**CFG, **cfg}, LAYOUT, RULES, CATALOG)

	def test_components_and_sizes(self):
		r = self.run_it()
		self.assertEqual(r["errors"], [])
		kinds = [c["component_kind"] for c in r["components"]]
		self.assertEqual(kinds.count("Profile"), 2 + 1 + 2)  # 2 frame lines, 1 mullion line, 1 sash line per panel
		glass = [c for c in r["components"] if c["component_kind"] == "Glass"]
		self.assertEqual(len(glass), 2)
		self.assertEqual((glass[0]["width_mm"], glass[0]["height_mm"]), (850 + 40 - 60, 1100 - 60))
		self.assertEqual(glass[0]["area_sqm"], round(830 * 1040 / 1e6, 4))
		mull = [c for c in r["components"] if c["element"] == "Vertical Mullion"][0]
		self.assertEqual((mull["qty"], mull["length_mm"], mull["profile"]), (1, 1100, "P3"))

	def test_linear_metre_and_perimeter_variables(self):
		"""Width 1200 x height 1000 mm: LM 2.2 m and perimeter 4.4 m for one opening, so 5 openings give 11.00 m of linear metre."""
		rules = [{"name": "LMR", "product_system": "SYS", "applies_to": "Frame", "lines": [
			line("Accessory", item="GASKET", qty_formula="LM", description="Gasket"),
			line("Accessory", item="SILICONE", qty_formula="PERIMETER / 4", description="Silicone"),
		]}]
		r = P.run({**CFG, "width_mm": 1200, "height_mm": 1000}, LAYOUT, rules, CATALOG)
		self.assertEqual(r["errors"], [])
		qty = {c["item"]: c["qty"] for c in r["components"] if c["component_kind"] == "Accessory"}
		self.assertEqual(qty, {"GASKET": 2.2, "SILICONE": 1.1})
		self.assertAlmostEqual(qty["GASKET"] * 5, 11.00)
		self.assertAlmostEqual(2 * (1200 + 1000) / 1000, 4.40)

	def test_resolution_and_unresolved(self):
		r = self.run_it()
		frame = [c for c in r["components"] if c["profile"] == "P1"]
		self.assertEqual(sum(c["qty"] for c in frame), 4)
		self.assertEqual(frame[0]["item"], "ITM-F")
		# Handle needs PW > 1500: never at 1800 wide; Roller resolved, no unresolved items
		self.assertEqual(r["unresolved"], 0)
		self.assertEqual([c for c in r["components"] if c["component_kind"] == "Hardware"][0]["hardware"], "H1")

	def test_missing_catalogue_items_are_unresolved_not_errors(self):
		cat = {**CATALOG, "glass": None, "hardware": []}
		r = P.run(CFG, LAYOUT, RULES, cat)
		self.assertEqual(r["errors"], [])
		self.assertEqual(r["unresolved"], 4)
		self.assertTrue(any("No glass" in w for w in r["warnings"]))

	def test_condition_and_summary(self):
		wide = self.run_it(width_mm=3600)
		self.assertEqual(wide["errors"], [])
		self.assertEqual(len([c for c in wide["components"] if c["component_kind"] == "Hardware" and "Handle" in c["description"]]), 2)
		s = self.run_it()["summary"]
		self.assertEqual(s["total_components"], len(self.run_it()["components"]))
		self.assertGreater(s["profile_length_m"], 0)
		self.assertAlmostEqual(s["glass_area_sqm"], round(2 * 830 * 1040 / 1e6, 3), places=3)

	def test_limits_and_inputs(self):
		self.assertTrue(self.run_it(width_mm=5000)["errors"])
		self.assertTrue(self.run_it(height_mm=300)["errors"])
		self.assertTrue(self.run_it(product_system="")["errors"])
		self.assertTrue(P.run({**CFG, "product_series": SERIES}, {**LAYOUT, "applicable_technology": "uPVC"}, RULES, CATALOG)["errors"])
		self.assertTrue(P.run(CFG, LAYOUT, RULES, {**CATALOG, "limits": {**CATALOG["limits"], "product_system": "OTHER"}})["errors"])

	def test_formula_error_is_reported_with_location(self):
		bad = [{"name": "RB", "product_system": "SYS", "applies_to": "Frame", "lines": [line("Profile", profile_role="Frame", length_formula="W / 0")]}]
		r = P.run(CFG, LAYOUT, bad, CATALOG)
		self.assertEqual(len(r["errors"]), 1)
		self.assertIn("RB line 1 (Frame)", r["errors"][0])

	def test_series_rule_overrides_system_rule(self):
		wide = {"name": "W", "product_system": "SYS", "applies_to": "Frame", "lines": [line("Profile", profile_role="Frame", length_formula="1")]}
		spec = {"name": "S", "product_system": "SYS", "product_series": SERIES, "applies_to": "Frame", "lines": [line("Profile", profile_role="Frame", length_formula="2")]}
		self.assertEqual(P.select_rule([wide, spec], "SYS", SERIES, "Frame")["name"], "S")
		self.assertEqual(P.select_rule([wide, spec], "SYS", "OTHER", "Frame")["name"], "W")
		self.assertIsNone(P.select_rule([{**wide, "disabled": 1}], "SYS", SERIES, "Frame"))

	def test_weight_warnings(self):
		heavy = {**CATALOG, "glass": {"name": "G", "weight_kg_per_sqm": 60.0}}
		r = P.run({**CFG, "width_mm": 3200, "height_mm": 2200}, LAYOUT, RULES, heavy)
		self.assertTrue(any("series limit" in w for w in r["warnings"]))
		self.assertTrue(any("rating" in w for w in r["warnings"]))

	def test_rated_hardware_master_checks_an_accessory_line_by_item(self):
		rules = [{"name": "A", "product_system": "SYS", "applies_to": "Any Panel", "lines": [
			line("Glass", width_formula="PW", height_formula="PH"),
			line("Accessory", item="ITM-ROLL", qty_formula="2", description="Roller"),
			line("Accessory", item="ITM-OTHER", qty_formula="1", description="Other"),
		]}]
		heavy = {**CATALOG, "glass": {"name": "G", "weight_kg_per_sqm": 60.0}, "limits": {**CATALOG["limits"], "max_sash_weight_kg": 0},
				 "hardware": [{"name": "H9", "hardware_code": "ROLL", "hardware_type": "Roller", "material_technology": "Aluminium", "item": "ITM-ROLL", "max_sash_weight_kg": 50}]}
		r = P.run({**CFG, "width_mm": 3200, "height_mm": 2200}, LAYOUT, rules, heavy)
		warned = [w for w in r["warnings"] if "rating" in w]
		self.assertTrue(warned and all("Roller" in w for w in warned))
		# a rating of zero means "not known": no warning
		unrated = {**heavy, "hardware": [{**heavy["hardware"][0], "max_sash_weight_kg": 0}]}
		self.assertFalse([w for w in P.run({**CFG, "width_mm": 3200, "height_mm": 2200}, LAYOUT, rules, unrated)["warnings"] if "rating" in w])
		self.assertTrue(all("_rated_kg" not in c for c in r["components"]))

	def test_glass_thickness_against_series_limits(self):
		def run_with(thickness, lo, hi):
			cat = {**CATALOG, "glass": {"name": "G", "weight_kg_per_sqm": 15.0, "thickness_mm": thickness}, "limits": {**CATALOG["limits"], "min_glass_thickness_mm": lo, "max_glass_thickness_mm": hi}}
			return [w for w in P.run(CFG, LAYOUT, RULES, cat)["warnings"] if "thick" in w]
		self.assertEqual(run_with(24, 18, 38), [])
		self.assertTrue(any("above the 28 mm" in w for w in run_with(32, 4, 28)))
		self.assertTrue(any("below the 18 mm" in w for w in run_with(10, 18, 38)))
		self.assertEqual(run_with(32, 0, 0), [])  # no limits set: no warning

	def test_panel_numbers_and_types(self):
		r = self.run_it()
		sash = [c for c in r["components"] if c["profile_role"] == "Sash"]
		self.assertEqual([(c["panel_no"], c["panel_type"]) for c in sash], [(1, "Sliding Left"), (2, "Sliding Right")])


class TestEngines(unittest.TestCase):
	def test_upvc_adds_reinforcement(self):
		cat = {
			"system": {"material_technology": "uPVC"}, "limits": {}, "hardware": [], "glass": None,
			"profiles": [{"name": "UF", "profile_code": "UF1", "profile_role": "Frame", "product_series": "S", "reinforcement_required": 1, "reinforcement_profile": "ST"}],
			"profiles_by_name": {"UF": {"name": "UF", "profile_code": "UF1", "reinforcement_required": 1, "reinforcement_profile": "ST"}, "ST": {"name": "ST", "item": "STEEL"}},
		}
		rules = [{"name": "U", "product_system": "SYS", "applies_to": "Frame", "constants": [{"constant_name": "reinforcement_deduction_mm", "value": 40}],
				  "lines": [line("Profile", profile_role="Frame", length_formula="W", qty_formula="2")]}]
		r = P.run({**CFG, "product_series": "S"}, {**LAYOUT, "columns": 1, "panels": LAYOUT["panels"][:1]}, rules, {**cat, "limits": {}})
		self.assertEqual(r["errors"], [])
		steel = [c for c in r["components"] if c["profile_role"] == "Reinforcement"]
		self.assertEqual(len(steel), 1)
		self.assertEqual((steel[0]["qty"], steel[0]["length_mm"], steel[0]["item"]), (2, 1720, "STEEL"))

	def test_wood_rounds_up(self):
		cat = {"system": {"material_technology": "Wood"}, "limits": {}, "hardware": [], "glass": None,
			   "profiles": [{"name": "S", "profile_code": "S1", "profile_role": "Stile", "product_series": "S"}], "profiles_by_name": {}}
		rules = [{"name": "W", "product_system": "SYS", "applies_to": "Frame", "constants": [{"constant_name": "length_round_mm", "value": 50}],
				  "lines": [line("Profile", profile_role="Stile", length_formula="W + 7")]}]
		r = P.run({**CFG, "product_series": "S"}, {**LAYOUT, "columns": 1, "panels": LAYOUT["panels"][:1]}, rules, cat)
		self.assertEqual(r["components"][0]["length_mm"], 1850)


class TestResolveRulesStatus(unittest.TestCase):
	def test_profile_resolution_prefers_finish(self):
		profs = [
			{"name": "a", "profile_code": "X", "profile_role": "Sash", "product_series": "S", "colour_finish": "Black"},
			{"name": "b", "profile_code": "X", "profile_role": "Sash", "product_series": "S", "colour_finish": "White"},
			{"name": "c", "profile_code": "Y", "profile_role": "Sash", "product_series": "S"},
		]
		self.assertEqual(resolve_profile(profs, "S", "Sash", None, "White")[0]["name"], "b")
		self.assertEqual(resolve_profile(profs, "S", "Sash", None, "Red")[0]["name"], "c")
		rec, note = resolve_profile(profs[:1], "S", "Sash", None, "Red")
		self.assertEqual(rec["name"], "a")
		self.assertIn("Finish differs", note)
		self.assertEqual(resolve_profile(profs, "S", None, "Y", None)[0]["name"], "c")
		self.assertIsNone(resolve_profile(profs, "S", "Frame", None, None)[0])
		self.assertIsNone(resolve_profile([{**profs[2], "disabled": 1}], "S", "Sash")[0])

	def test_hardware_resolution_by_technology(self):
		hw = [{"name": "h", "hardware_type": "Hinge", "material_technology": "uPVC"}, {"name": "i", "hardware_type": "Hinge", "material_technology": "All"}]
		self.assertEqual(resolve_hardware(hw, "Aluminium", "Hinge")[0]["name"], "i")
		self.assertEqual(resolve_hardware(hw, "uPVC", "Hinge")[0]["name"], "h")
		self.assertIsNone(resolve_hardware(hw, "Wood", "Stay")[0])

	def test_rule_validation(self):
		ok = {"applies_to": "Frame", "constants": [{"constant_name": "k", "value": 1}], "lines": [line("Profile", profile_role="Frame", length_formula="W - k")]}
		self.assertEqual(rule_errors(ok), [])
		self.assertTrue(rule_errors({**ok, "applies_to": "Roof"}))
		self.assertTrue(rule_errors({**ok, "lines": []}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Profile", profile_role="Frame", length_formula="W - zz")]}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Profile", length_formula="W")]}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Profile", profile_role="Frame")]}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Hardware")]}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Accessory")]}))
		self.assertTrue(rule_errors({**ok, "constants": [{"constant_name": "W", "value": 1}]}))
		self.assertTrue(rule_errors({**ok, "constants": [{"constant_name": "1x", "value": 1}]}))
		self.assertTrue(rule_errors({**ok, "constants": [{"constant_name": "k", "value": 1}, {"constant_name": "k", "value": 2}]}))
		self.assertTrue(rule_errors({**ok, "lines": [line("Glass", width_formula="__import__('os')")]}))

	def test_pick_current(self):
		cfgs = [
			{"name": "a", "status": "Approved", "version": 1},
			{"name": "b", "status": "Draft", "version": 3},
			{"name": "c", "status": "Superseded", "version": 4},
		]
		self.assertEqual(pick_current(cfgs)["name"], "a")
		self.assertEqual(pick_current(cfgs[1:])["name"], "b")
		self.assertIsNone(pick_current(cfgs[2:]))
		self.assertEqual(label_for(None), "Not configured")
		self.assertEqual(label_for({"status": "Draft", "unresolved_count": 2}), "Draft - unresolved items")
		self.assertEqual(label_for(cfgs[0]), "Approved")


if __name__ == "__main__":
	unittest.main()
