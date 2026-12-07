import unittest

from thinknxg_aluworks.utils import units


class TestUnits(unittest.TestCase):
	def test_to_mm(self):
		self.assertEqual(units.to_mm(1, "in"), 25.4)
		self.assertEqual(units.to_mm(10, "cm"), 100.0)
		self.assertEqual(units.to_mm(1.2, "m"), 1200.0)
		self.assertEqual(units.to_mm(5, "ft"), 1524.0)
		self.assertEqual(units.to_mm(900), 900.0)

	def test_from_mm(self):
		self.assertEqual(units.from_mm(2540, "in"), 100.0)
		self.assertEqual(units.from_mm(1524, "ft"), 5.0)

	def test_convert_no_intermediate_rounding(self):
		self.assertEqual(units.convert(36, "in", "cm"), 91.44)
		self.assertEqual(units.convert(91.44, "cm", "in"), 36.0)
		self.assertEqual(units.convert(1000, "mm", "m"), 1.0)

	def test_aliases(self):
		self.assertEqual(units.normalize_unit("Inches"), "in")
		self.assertEqual(units.normalize_unit(" MM "), "mm")
		self.assertEqual(units.normalize_unit('"'), "in")

	def test_rejects_bad_input(self):
		for bad in (float("nan"), float("inf"), "abc", None):
			with self.assertRaises(units.UnitError):
				units.to_mm(bad, "mm")
		with self.assertRaises(units.UnitError):
			units.to_mm(1, "yard")
		with self.assertRaises(units.UnitError):
			units.normalize_unit(None)


if __name__ == "__main__":
	unittest.main()
