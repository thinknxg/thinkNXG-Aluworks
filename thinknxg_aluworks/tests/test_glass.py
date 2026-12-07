import unittest

from thinknxg_aluworks.utils.glass import GlassCompositionError, glass_weight_kg_per_sqm, parse_composition


class TestGlass(unittest.TestCase):
	def test_igu(self):
		c = parse_composition("6T+12A+6T")
		self.assertEqual((c.total_thickness_mm, c.pane_thickness_mm, c.pane_count, c.gap_count), (24.0, 12.0, 2, 1))
		self.assertTrue(c.has_toughened)
		self.assertFalse(c.has_laminated)

	def test_triple_with_argon(self):
		c = parse_composition("4+16AR+4+16AR+4T")
		self.assertEqual((c.total_thickness_mm, c.pane_count, c.gap_count), (44.0, 3, 2))

	def test_laminated_single_token(self):
		c = parse_composition("6.38L")
		self.assertEqual((c.total_thickness_mm, c.pane_count), (6.38, 1))
		self.assertTrue(c.has_laminated)

	def test_case_and_spaces(self):
		self.assertEqual(parse_composition(" 6t + 12a + 6t ").total_thickness_mm, 24.0)

	def test_invalid(self):
		for bad in ("", "abc", "6X", "12A", "6T+12A", "12A+6T", "0T", "6T++6T"):
			with self.subTest(bad=bad):
				with self.assertRaises(GlassCompositionError):
					parse_composition(bad)

	def test_weight(self):
		self.assertEqual(glass_weight_kg_per_sqm(6), 15.0)
		self.assertEqual(glass_weight_kg_per_sqm(12), 30.0)


if __name__ == "__main__":
	unittest.main()
