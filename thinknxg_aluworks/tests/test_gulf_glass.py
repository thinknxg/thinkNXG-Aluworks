import unittest

from thinknxg_aluworks.setup import gulf_glass_data as G
from thinknxg_aluworks.setup.gulf_data import SYSTEM_BY_KEY
from thinknxg_aluworks.utils.glass import parse_composition


class TestGulfGlass(unittest.TestCase):
	def test_names_are_unique_and_prefixed(self):
		self.assertEqual(len(G.NAMES), len(set(G.NAMES)))
		self.assertTrue(all(n.startswith("GE ") for n in G.NAMES))

	def test_every_composition_is_valid_for_its_type(self):
		for name, kind, comp, thickness, spacer, gas, _il in G.SPECS:
			if comp:
				parsed = parse_composition(comp)
				if kind == "Double Glazing (IGU)":
					self.assertEqual(parsed.pane_count, 2, name)
					self.assertEqual(parsed.gap_count, 1, name)
					self.assertEqual(gas, "Argon" if "AR" in comp.upper() else "Air", name)
				if kind == "Toughened":
					self.assertTrue(parsed.has_toughened, name)
				if kind == "Laminated":
					self.assertTrue(parsed.has_laminated, name)
			else:
				self.assertGreater(thickness, 0, name)

	def test_item_codes_are_unique_and_readable(self):
		codes = [G.item_code(n) for n in G.NAMES]
		self.assertEqual(len(codes), len(set(codes)))
		self.assertEqual(G.item_code("GE IGU 4T+20A+8T"), "GE-GL-IGU-4T-20A-8T")
		self.assertEqual(G.item_code("GE Laminated 6.38 mm"), "GE-GL-LAMINATED-6-38-MM")
		self.assertTrue(all(len(c) <= 40 for c in codes))
		self.assertEqual(G.SHEET_MM, (6000, 3210))

	def test_limits_cover_every_gulf_system(self):
		self.assertEqual(set(G.LIMITS), set(SYSTEM_BY_KEY))

	def test_every_system_has_specifications_including_a_double_glazed_unit(self):
		for key in G.LIMITS:
			fitting = G.specs_for(key)
			self.assertGreaterEqual(len(fitting), 3, key)
			self.assertTrue(any(s[1] == "Double Glazing (IGU)" for s in fitting), key)

	def test_catalogue_thickness_limits(self):
		self.assertEqual(G.LIMITS["Hinged 45"], (4, 28))
		self.assertEqual(G.LIMITS["TB 600"], (18, 38))
		self.assertEqual(G.LIMITS["Curtain Wall 50"], (6, 32))
		self.assertEqual({G.total_thickness(s) for s in G.specs_for("TB 105 Sliding") if s[1] == "Double Glazing (IGU)"}, {24})
		names = lambda key: [s[0] for s in G.specs_for(key)]
		# the Curtain Wall 50 catalogue example: 4 mm + 20 mm air + 8 mm = 32 mm
		self.assertIn("GE IGU 4T+20A+8T", names("Curtain Wall 50"))
		self.assertNotIn("GE IGU 8T+20A+8T", names("Curtain Wall 50"))
		self.assertIn("GE IGU 8T+20A+8T", names("TB 600"))
		self.assertNotIn("GE IGU 6T+16A+6T", names("TB 105 Sliding"))
