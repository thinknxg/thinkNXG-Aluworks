import unittest

from thinknxg_aluworks.utils import validators as v


class TestSettings(unittest.TestCase):
	def test_ok(self):
		self.assertEqual(v.settings_errors({"default_kerf_mm": 3, "default_wastage_wood": 10}), [])

	def test_negative_and_range(self):
		errors = v.settings_errors({"default_kerf_mm": -1, "default_wastage_aluminium": 120})
		self.assertEqual(len(errors), 2)


class TestProductSystemSeries(unittest.TestCase):
	def test_thermal_break(self):
		self.assertTrue(v.product_system_errors({"thermal_break": 1, "material_technology": "uPVC"}))
		self.assertFalse(v.product_system_errors({"thermal_break": 1, "material_technology": "Aluminium"}))
		self.assertFalse(v.product_system_errors({"thermal_break": 1, "material_technology": ""}))

	def test_series_limits(self):
		self.assertTrue(v.series_errors({"min_width_mm": 3000, "max_width_mm": 600}))
		self.assertFalse(v.series_errors({"min_width_mm": 600, "max_width_mm": 3000}))
		self.assertFalse(v.series_errors({"min_width_mm": 600}))  # no max = no limit


class TestProfile(unittest.TestCase):
	base = {"profile_code": "A1", "material_technology": "Aluminium", "weight_per_metre_kg": 1.2, "standard_length_mm": 6000}

	def test_ok_and_derived(self):
		self.assertEqual(v.profile_errors(self.base), [])
		derived = v.profile_derived(self.base)
		self.assertEqual(derived["weight_per_bar_kg"], 7.2)
		self.assertEqual(derived["unique_key"], "-|a1|-")

	def test_unique_key_includes_series_and_finish(self):
		key = v.profile_unique_key({**self.base, "product_series": "SYS-S1", "colour_finish": "White"})
		self.assertEqual(key, "sys-s1|a1|white")

	def test_weight_required_for_extrusions_not_wood(self):
		self.assertTrue(v.profile_errors({**self.base, "weight_per_metre_kg": 0}))
		self.assertFalse(v.profile_errors({**self.base, "material_technology": "Wood", "weight_per_metre_kg": 0}))

	def test_bar_length(self):
		self.assertTrue(v.profile_errors({**self.base, "standard_length_mm": 0}))

	def test_reinforcement_rules(self):
		upvc = {**self.base, "material_technology": "uPVC", "reinforcement_required": 1}
		self.assertTrue(v.profile_errors(upvc))  # no reinforcement profile
		self.assertFalse(v.profile_errors({**upvc, "reinforcement_profile": "PRF-00009"}, name="PRF-00001"))
		self.assertTrue(v.profile_errors({**upvc, "reinforcement_profile": "PRF-00001"}, name="PRF-00001"))
		self.assertTrue(v.profile_errors({**self.base, "reinforcement_required": 1, "reinforcement_profile": "X"}))

	def test_moisture(self):
		self.assertTrue(v.profile_errors({**self.base, "moisture_content_percent": 101}))


class TestHardware(unittest.TestCase):
	def test_key_and_errors(self):
		self.assertEqual(v.hardware_derived({"hardware_code": " H-1 "})["unique_key"], "h-1|-")
		self.assertTrue(v.hardware_errors({"hardware_code": ""}))
		self.assertTrue(v.hardware_errors({"hardware_code": "H", "max_sash_weight_kg": -1}))


class TestGlassSpec(unittest.TestCase):
	def test_igu(self):
		d, e = v.glass_validate({"glass_type": "Double Glazing (IGU)", "composition": "6T+12A+6T", "thickness_mm": 1})
		self.assertEqual(e, [])
		self.assertEqual((d["thickness_mm"], d["pane_count"], d["weight_kg_per_sqm"], d["is_tempered"]), (24.0, 2, 30.0, 1))

	def test_igu_needs_composition_and_pane_match(self):
		self.assertTrue(v.glass_validate({"glass_type": "Double Glazing (IGU)", "thickness_mm": 24})[1])
		self.assertTrue(v.glass_validate({"glass_type": "Triple Glazing (IGU)", "composition": "6T+12A+6T"})[1])
		self.assertTrue(v.glass_validate({"glass_type": "Double Glazing (IGU)", "composition": "4+12A+4+12A+4"})[1])

	def test_single_glass(self):
		d, e = v.glass_validate({"glass_type": "Clear", "thickness_mm": 6})
		self.assertEqual((e, d["weight_kg_per_sqm"]), ([], 15.0))
		self.assertTrue(v.glass_validate({"glass_type": "Clear", "thickness_mm": 0})[1])

	def test_type_flags(self):
		self.assertEqual(v.glass_validate({"glass_type": "Toughened", "thickness_mm": 8})[0]["is_tempered"], 1)
		self.assertEqual(v.glass_validate({"glass_type": "Laminated", "thickness_mm": 6.38})[0]["is_laminated"], 1)

	def test_bad_composition_reported(self):
		self.assertTrue(v.glass_validate({"glass_type": "Clear", "composition": "6Q", "thickness_mm": 6})[1])


if __name__ == "__main__":
	unittest.main()
