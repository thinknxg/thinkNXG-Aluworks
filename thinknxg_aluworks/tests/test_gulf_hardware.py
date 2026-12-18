import unittest

from thinknxg_aluworks.setup import gulf_hardware_data as H
from thinknxg_aluworks.setup.gulf_accessories_data import BY_REF


class TestGulfHardware(unittest.TestCase):
	def test_every_hardware_accessory_has_a_master_definition(self):
		kinds = {ref for ref, _n, _u, kind in BY_REF.values() if kind == "Hardware"}
		self.assertEqual({h[0] for h in H.HARDWARE}, kinds)
		self.assertEqual(len(H.HARDWARE), len(set(h[0] for h in H.HARDWARE)))

	def test_types_are_valid_hardware_types(self):
		allowed = {"Handle", "Lock", "Multipoint Lock", "Roller", "Hinge", "Stay", "Operator", "Cleat", "Stopper", "Brush Seal", "Screw", "Corner Cleat", "Drain Cap", "Track Cap", "Accessory", "Other"}
		for _ref, _name, hw_type, usage in H.HARDWARE:
			self.assertIn(hw_type, allowed)
			self.assertIn(usage, {"Per Opening", "Per Sash", "Per Panel", "Per Fixed Panel", "Per Metre Perimeter", "Per Metre Sash Perimeter"})

	def test_ratings_only_for_known_pieces_and_never_negative(self):
		self.assertTrue(set(H.RATINGS) <= {h[0] for h in H.HARDWARE})
		self.assertTrue(all(v > 0 for v in H.RATINGS.values()))

	def test_rollers_hinges_and_stays_are_typed(self):
		by = {h[0]: h[2] for h in H.HARDWARE}
		self.assertEqual((by["GUXSDR0100"], by["HI-45"], by["GE-STAY-ARM"], by["GUXBSM0100"]), ("Roller", "Hinge", "Stay", "Lock"))
