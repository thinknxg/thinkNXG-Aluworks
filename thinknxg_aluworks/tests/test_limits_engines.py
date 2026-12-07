import unittest

from thinknxg_aluworks.utils.engines import ENGINE_KEYS, TECHNOLOGIES, engine_key_for
from thinknxg_aluworks.utils.limits import dimension_violations


class TestLimits(unittest.TestCase):
	limits = {"min_width_mm": 600, "max_width_mm": 3000, "min_height_mm": 600, "max_height_mm": 2400}

	def test_within(self):
		self.assertEqual(dimension_violations(1200, 1200, self.limits), [])

	def test_violations(self):
		self.assertEqual(len(dimension_violations(500, 3000, self.limits)), 2)

	def test_non_positive(self):
		self.assertTrue(dimension_violations(0, 1000, self.limits))

	def test_zero_means_no_limit(self):
		self.assertEqual(dimension_violations(99999, 99999, {}), [])


class TestEngines(unittest.TestCase):
	def test_keys(self):
		self.assertEqual(TECHNOLOGIES, ("Aluminium", "uPVC", "Wood"))
		self.assertEqual([engine_key_for(t) for t in TECHNOLOGIES], ["aluminium", "upvc", "wood"])
		self.assertEqual(len(set(ENGINE_KEYS.values())), 3)

	def test_unknown(self):
		with self.assertRaises(ValueError):
			engine_key_for("Steel")


if __name__ == "__main__":
	unittest.main()
