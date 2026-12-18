import unittest

from thinknxg_aluworks.setup import gulf_data as G

CATEGORIES = {"Window", "Door", "Partition", "Curtain Wall", "Structural Glazing", "Shopfront", "Louver", "Railing", "Shower Enclosure", "Custom Fabrication"}
OPERATIONS = {"Sliding", "Casement", "Tilt and Turn", "Fixed", "Folding", "Lift and Slide", "French", "Panel", "Flush", "Multi-Track", "Combination", "Not Applicable"}


class TestGulfExtrusionsData(unittest.TestCase):
	def setUp(self):
		self.rows = G.read_rows()

	def test_codes_are_unique_and_look_like_die_numbers(self):
		codes = [r["profile_code"] for r in self.rows]
		self.assertEqual(len(codes), len(set(codes)))
		self.assertTrue(all(c.isdigit() and 4 <= len(c) <= 6 for c in codes))
		self.assertGreaterEqual(len(codes), 450)

	def test_weights_are_plausible_for_aluminium_extrusions(self):
		weights = [float(r["weight_per_metre_kg"]) for r in self.rows]
		self.assertTrue(all(0.05 < w < 10 for w in weights))

	def test_roles_are_valid_and_every_system_is_present(self):
		self.assertTrue(all(r["profile_role"] in G.ROLES for r in self.rows))
		systems = {k for r in self.rows for k in G.row_systems(r)}
		self.assertEqual(systems, set(G.ORDER))
		in_catalogue = {k.strip() for r in self.rows for k in r["systems"].split(";")}
		self.assertEqual(in_catalogue, set(G.ORDER) - set(G.DOOR_CODES))
		codes = {r["profile_code"] for r in self.rows}
		for key, door_codes in G.DOOR_CODES.items():
			self.assertTrue(set(door_codes) <= codes, key)

	def test_every_system_is_defined_with_valid_choices(self):
		self.assertEqual(len(G.ORDER), len(set(G.ORDER)))
		self.assertEqual(len({s["system_name"] for s in G.SYSTEMS}), len(G.SYSTEMS))
		self.assertEqual(len({s["series_code"] for s in G.SYSTEMS}), len(G.SYSTEMS))
		for s in G.SYSTEMS:
			self.assertIn(s["category"], CATEGORIES)
			self.assertIn(s["operation"], OPERATIONS)
			self.assertNotIn("/", s["system_name"])  # the series name is built from it

	def test_known_catalogue_values(self):
		by = {r["profile_code"]: r for r in self.rows}
		for code, weight in (("20501", 2.488), ("20519", 1.238), ("13009", 1.676), ("13527", 3.971)):
			self.assertAlmostEqual(float(by[code]["weight_per_metre_kg"]), weight, places=3)
		self.assertIn("15647 + 15648", by["20501"]["child_profiles"])

	def test_shared_profiles_belong_to_several_systems(self):
		shared = [r for r in self.rows if len(G.row_systems(r)) > 1]
		self.assertTrue(shared)
		self.assertEqual(G.row_systems({"profile_code": "00000", "systems": "TB 105 Sliding; Montana TB 120 Sliding"}), ["TB 105 Sliding", "Montana TB 120 Sliding"])

	def test_most_profiles_have_a_catalogue_role(self):
		other_unchecked = [r for r in self.rows if r["profile_role"] == "Other" and r["needs_review"] == "1"]
		self.assertLess(len(other_unchecked), 30)
		roles = {r["profile_role"] for r in self.rows}
		self.assertTrue({"Frame", "Sash", "Mullion", "Transom", "Bead", "Adapter", "Reinforcement"} <= roles)
		by = {r["profile_code"]: r for r in self.rows}
		for code, role in (("20518", "Frame"), ("20519", "Sash"), ("18167", "Mullion"), ("19220", "Transom"), ("18009", "Reinforcement"), ("25592", "Interlock")):
			self.assertEqual(by[code]["profile_role"], role)

	def test_item_codes_and_descriptions(self):
		self.assertEqual(G.item_code("20501"), "GE-20501")
		self.assertTrue(all(len(G.description(r)) <= 140 for r in self.rows))
