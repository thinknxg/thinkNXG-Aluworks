import csv
import os
import unittest

from thinknxg_aluworks.setup import gulf_data as G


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
		systems = {s.strip() for r in self.rows for s in r["systems"].split(";")}
		self.assertEqual(systems, {"Curtain Wall 50", "Montana TB 120 Sliding", "Hinged 45", "Sliding 105/125", "TB 105 Sliding", "TB 600", "Vortex 70"})

	def test_known_catalogue_values(self):
		by = {r["profile_code"]: r for r in self.rows}
		for code, weight in (("20501", 2.488), ("20519", 1.238), ("13009", 1.676), ("13527", 3.971)):
			self.assertAlmostEqual(float(by[code]["weight_per_metre_kg"]), weight, places=3)
		self.assertIn("15647 + 15648", by["20501"]["child_profiles"])

	def test_description_fits_the_field(self):
		self.assertTrue(all(len(G.description(r)) <= 140 for r in self.rows))
