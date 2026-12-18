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
		accessories = {"22193", "22159", "10692", "10077", "09006", "11388", "11472", "11069"}  # clips, adaptor, thresholds, pressure plates and caps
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
