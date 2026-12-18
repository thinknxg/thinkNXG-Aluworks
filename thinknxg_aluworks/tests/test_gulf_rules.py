import csv
import unittest

from thinknxg_aluworks.calculators.rules import rule_errors
from thinknxg_aluworks.setup import gulf_data as D
from thinknxg_aluworks.setup.gulf_rules_data import RULES


class TestGulfRules(unittest.TestCase):
	def test_every_rule_passes_the_rule_validation(self):
		for key, rules in RULES.items():
			seen = set()
			for applies_to, constants, lines in rules:
				self.assertNotIn(applies_to, seen, f"{key} has two {applies_to} rules")
				seen.add(applies_to)
				errors = rule_errors({"applies_to": applies_to, "constants": [{"constant_name": n, "value": v} for n, v in constants], "lines": lines})
				self.assertEqual(errors, [], f"{key} {applies_to}")

	def test_every_profile_belongs_to_the_system_it_is_used_in(self):
		by = {r["profile_code"]: r for r in D.read_rows()}
		for key, rules in RULES.items():
			self.assertIn(key, D.SYSTEM_BY_KEY)
			for applies_to, _constants, lines in rules:
				for line in lines:
					code = line.get("profile_code")
					if code:
						self.assertIn(code, by, f"{key} {applies_to}: {code} is not in the library")
						self.assertIn(key, D.row_systems(by[code]), f"{key} {applies_to}: {code} is not a {key} profile")

	def test_roles_match_how_the_rules_use_the_profiles(self):
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		accessories = {"22193", "22159", "10692", "10077", "09006", "11388", "11472", "11069", "10657", "22414"}  # clips, adaptor, thresholds, pressure plates and caps
		allowed = {
			"Frame": {"Frame"}, "Sliding Left": {"Sash", "Interlock"}, "Sliding Right": {"Sash", "Interlock"},
			"Casement Left": {"Sash", "Bead"}, "Casement Right": {"Sash", "Bead"}, "Top Hung": {"Sash", "Bead"}, "Fixed": {"Bead", "Other"},
			"Door Leaf Left": {"Sash", "Rail", "Bead"}, "Door Leaf Right": {"Sash", "Rail", "Bead"},
			"Vertical Mullion": {"Mullion", "Interlock", "Transom"}, "Horizontal Transom": {"Mullion", "Transom"},
		}
		for key, rules in RULES.items():
			for applies_to, _c, lines in rules:
				for line in lines:
					code = line.get("profile_code")
					if code and code not in accessories:
						ok = allowed[applies_to] | ({"Mullion", "Transom"} if key in ("Vortex 70", "Vortex 70 Kit B", "Curtain Wall 50") and applies_to == "Frame" else set())
						ok = ok | ({"Frame"} if key == "Curtain Wall 50" and applies_to in ("Casement Left", "Casement Right", "Top Hung") else set())
						self.assertIn(by[code], ok, f"{key} {applies_to}: {code} is {by[code]}")

	def test_every_accessory_line_uses_a_catalogue_accessory(self):
		from thinknxg_aluworks.setup.gulf_accessories_data import ACCESSORIES, BY_REF, ITEM_PREFIX

		refs = [a[0] for a in ACCESSORIES]
		self.assertEqual(len(refs), len(set(refs)))
		self.assertTrue(all(a[2] in ("Meter", "Nos") and a[3] in ("Gasket", "Brush", "Cleat", "Fastener", "Fitting", "Hardware", "Thermal Strip") for a in ACCESSORIES))
		self.assertTrue(all(a[2] == "Meter" for a in ACCESSORIES if a[3] in ("Gasket", "Brush", "Thermal Strip")))
		self.assertTrue(all(a[2] == "Nos" for a in ACCESSORIES if a[3] not in ("Gasket", "Brush", "Thermal Strip")))
		used = set()
		for key, rules in RULES.items():
			for applies_to, _c, lines in rules:
				items = [l["item"] for l in lines if l["component_kind"] == "Accessory"]
				self.assertEqual(len(items), len(set(items)), f"{key} {applies_to} repeats an accessory")
				for item in items:
					self.assertTrue(item.startswith(ITEM_PREFIX), item)
					self.assertIn(item[len(ITEM_PREFIX):], BY_REF, f"{key} {applies_to}: {item}")
					used.add(item[len(ITEM_PREFIX):])
		self.assertEqual(used, set(refs), "every accessory in the list is used by a rule")

	def test_gaskets_are_in_metres_and_cleats_are_counted(self):
		from thinknxg_aluworks.setup.gulf_accessories_data import BY_REF, ITEM_PREFIX

		montana = {a: lines for a, _c, lines in RULES["Montana TB 120 Sliding"]}
		by_item = {l["item"][len(ITEM_PREFIX):]: l for l in montana["Sliding Left"] if l["component_kind"] == "Accessory"}
		self.assertEqual(by_item["CA-20503"]["qty_formula"], "4")
		self.assertEqual(by_item["EPDM-20503-3"]["qty_formula"], "(2 * (PW + overlap - glass_deduction) + 2 * (PH - glass_deduction)) / 1000")
		self.assertEqual(BY_REF["EPDM-20503-3"][2], "Meter")
		sliding = {a: lines for a, _c, lines in RULES["Sliding 105/125"]}
		gasket = next(l for l in sliding["Sliding Left"] if l.get("item", "").endswith("GE-G-010"))
		self.assertTrue(gasket["qty_formula"].startswith("2 * "))

	def test_second_vortex_kit_gets_the_vent_hardware_too(self):
		kit_b = {a: lines for a, _c, lines in RULES["Vortex 70 Kit B"]}
		for applies_to in ("Casement Left", "Casement Right", "Top Hung"):
			self.assertEqual(len([l for l in kit_b[applies_to] if l["component_kind"] == "Accessory"]), 3)  # stay arm, locking system, thermal strip

	def test_vortex_second_kit_mirrors_the_first(self):
		first, second = RULES["Vortex 70"], RULES["Vortex 70 Kit B"]
		self.assertEqual([a for a, _c, _l in first], [a for a, _c, _l in second])
		codes = {l["profile_code"] for _a, _c, lines in second for l in lines if l.get("profile_code")}
		self.assertEqual(codes, {"13509", "13510", "13511"})
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		self.assertEqual((by["13509"], by["13510"], by["13511"]), ("Mullion", "Transom", "Sash"))
		self.assertEqual(D.SYSTEM_BY_KEY["Vortex 70 Kit B"]["series_code"], "GE-VX70B")

	def test_curtain_wall_vents_use_the_vent_frame_and_sash(self):
		vents = {a: lines for a, _c, lines in RULES["Curtain Wall 50"] if a in ("Casement Left", "Casement Right", "Top Hung")}
		self.assertEqual(len(vents), 3)
		for lines in vents.values():
			self.assertEqual({l["profile_code"] for l in lines if l.get("profile_code")}, {"10744", "13212"})
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		self.assertEqual((by["13212"], by["10744"]), ("Sash", "Frame"))

	def test_montana_interlock_and_dust_proof_profiles(self):
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		self.assertEqual(by["22153"], "Interlock")
		montana = {a: lines for a, _c, lines in RULES["Montana TB 120 Sliding"]}
		self.assertIn("22153", [l.get("profile_code") for l in montana["Sliding Right"]])
		self.assertNotIn("22153", [l.get("profile_code") for l in montana["Sliding Left"]])
		self.assertIn("22414", [l.get("profile_code") for l in montana["Frame"]])
		self.assertIn("10657", [l.get("profile_code") for a, _c, lines in RULES["Sliding 105/125"] if a == "Frame" for l in lines])

	def test_door_brushes_fly_screen_and_thermal_strips(self):
		def items(key, applies):
			return {l["item"][len("GE-ACC-"):]: l for a, _c, lines in RULES[key] if a == applies for l in lines if l["component_kind"] == "Accessory"}
		for key, leaf in (("Hinged 45 Door", "Door Leaf Left"), ("Hinged 45 Door", "Door Leaf Right"), ("TB 600 Door", "Door Leaf Left"), ("TB 600 Door", "Door Leaf Right")):
			self.assertIn("BRUSH-4MM", items(key, leaf))
		fly = items("Sliding 105/125", "Frame")["BRUSH-10MM"]
		self.assertEqual(fly["condition"], "fly_screen == 1")
		frame = next(c for a, c, _l in RULES["Sliding 105/125"] if a == "Frame")
		self.assertIn(("fly_screen", 0), frame)
		for applies in ("Frame", "Sliding Left", "Sliding Right"):
			self.assertIn("THERMAL-STRIP-TB105", items("TB 105 Sliding", applies))
		for key in ("Vortex 70", "Vortex 70 Kit B"):
			self.assertIn("GE-I-01", items(key, "Vertical Mullion"))
			self.assertIn("GE-I-02", items(key, "Horizontal Transom"))
			self.assertEqual({"GE-I-01", "GE-I-02"} <= set(items(key, "Frame")), True)
			for applies in ("Casement Left", "Casement Right", "Top Hung"):
				self.assertIn("CW70-RUB-4", items(key, applies))

	def test_transoms_are_cut_between_the_mullions(self):
		for key in ("Hinged 45", "TB 600", "Hinged 45 Door", "TB 600 Door"):
			lines = next(l for a, _c, l in RULES[key] if a == "Horizontal Transom")
			self.assertEqual([(l["length_formula"], l["qty_formula"]) for l in lines], [("(CW - (COLS - 1) * MULLION) / COLS", "(ROWS - 1) * COLS")], key)

	def test_tb105_sash_has_four_sash_pieces_for_its_four_cleats(self):
		for applies in ("Sliding Left", "Sliding Right"):
			lines = next(l for a, _c, l in RULES["TB 105 Sliding"] if a == applies)
			self.assertEqual(sum(int(x["qty_formula"]) for x in lines if x.get("profile_code") == "20519"), 4)
			self.assertEqual(next(x["qty_formula"] for x in lines if x.get("item") == "GE-ACC-CA-20519"), "4")

	def test_corrections_describe_the_old_line_and_the_current_line_has_the_new_values(self):
		from thinknxg_aluworks.setup.gulf_rules_data import CORRECTIONS
		self.assertEqual(len(CORRECTIONS), 14)
		for fix in CORRECTIONS:
			lines = next(l for a, _c, l in RULES[fix["system"]] if a == fix["applies_to"])
			same = {k: v for k, v in fix["match"].items() if k not in fix["set"]}  # the fields a correction leaves alone identify the line
			current = [l for l in lines if all(l.get(k) == v for k, v in same.items())]
			self.assertEqual(len(current), 1, fix)
			for field, value in fix["set"].items():
				self.assertEqual(current[0][field], value, fix)
			self.assertNotEqual({k: current[0].get(k) for k in fix["match"]}, fix["match"], fix)

	def test_montana_has_fixed_and_mullion_rules(self):
		applies = {a for a, _c, _l in RULES["Montana TB 120 Sliding"]}
		self.assertEqual(applies, {"Frame", "Sliding Left", "Sliding Right", "Fixed", "Vertical Mullion"})
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		self.assertEqual((by["20505"], by["22154"]), ("Mullion", "Bead"))

	def test_curtain_wall_rules(self):
		self.assertEqual({a for a, _c, _l in RULES["Curtain Wall 50"]}, {"Frame", "Vertical Mullion", "Horizontal Transom", "Fixed", "Casement Left", "Casement Right", "Top Hung"})
		self.assertEqual({a for a, _c, _l in RULES["Vortex 70"]}, {"Frame", "Vertical Mullion", "Horizontal Transom", "Fixed", "Casement Left", "Casement Right", "Top Hung"})
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		self.assertEqual((by["14015"], by["14128"], by["13510"]), ("Mullion", "Transom", "Transom"))

	def test_door_systems_have_leaf_rules(self):
		for key in ("Hinged 45 Door", "TB 600 Door"):
			self.assertEqual({a for a, _c, _l in RULES[key]}, {"Frame", "Vertical Mullion", "Horizontal Transom", "Door Leaf Left", "Door Leaf Right", "Fixed"})

	def test_casement_systems_have_the_full_set(self):
		for key in ("Hinged 45", "TB 600"):
			self.assertEqual({a for a, _c, _l in RULES[key]}, {"Frame", "Vertical Mullion", "Horizontal Transom", "Casement Left", "Casement Right", "Fixed"})

	def test_sliding_105_sashes_were_not_left_as_frame(self):
		by = {r["profile_code"]: r["profile_role"] for r in D.read_rows()}
		for code in ("11279", "13011", "13013"):
			self.assertEqual(by[code], "Sash")
		self.assertEqual(by["13012"], "Interlock")
		self.assertEqual(by["13009"], "Frame")
