import unittest

from thinknxg_aluworks.utils.extra_components import add_to_summary, extra_rows, is_extra, prepare


class TestExtraComponents(unittest.TestCase):
	def test_a_row_is_extra_when_flagged_or_when_it_has_no_element(self):
		self.assertTrue(is_extra({"is_extra": 1, "element": "Extra"}))
		self.assertTrue(is_extra({"element": ""}))
		self.assertFalse(is_extra({"element": "Frame"}))
		self.assertEqual(len(extra_rows([{"element": "Frame"}, {"is_extra": 1, "element": "Extra"}])), 1)

	def test_a_profile_takes_its_item_and_role_from_the_master(self):
		row, errors = prepare({"component_kind": "Profile", "profile": "P1", "length_mm": 1500, "qty": 2}, 1, profile={"profile_code": "C60-M01", "profile_role": "Mullion", "item": "IT-1"})
		self.assertEqual(errors, [])
		self.assertEqual((row["item"], row["profile_role"], row["description"], row["element"], row["calc_qty"], row["qty_edited"], row["is_extra"]), ("IT-1", "Mullion", "C60-M01", "Extra", 2, 0, 1))

	def test_glass_area_follows_the_size(self):
		row, errors = prepare({"component_kind": "Glass", "width_mm": 500, "height_mm": 400, "qty": 3}, 1)
		self.assertEqual((errors, row["area_sqm"]), ([], 0.2))

	def test_hardware_and_accessories(self):
		row, errors = prepare({"component_kind": "Hardware", "hardware": "H1", "qty": 1}, 1, hardware={"hardware_code": "HW-1", "item": "IT-9"})
		self.assertEqual((errors, row["item"], row["description"]), ([], "IT-9", "HW-1"))
		row, errors = prepare({"component_kind": "Accessory", "item": "ACC-1", "qty": 4}, 2)
		self.assertEqual((errors, row["item"], row["description"]), ([], "ACC-1", "ACC-1"))

	def test_incomplete_rows_are_reported(self):
		for bad in ({"component_kind": "Profile", "qty": 1, "length_mm": 10}, {"component_kind": "Profile", "profile": "P", "qty": 1},
					{"component_kind": "Glass", "qty": 1, "width_mm": 5}, {"component_kind": "Hardware", "qty": 1}, {"component_kind": "Accessory", "qty": 1},
					{"component_kind": "Accessory", "item": "A", "qty": 0}, {"qty": 1}, {"component_kind": "Cable", "qty": 1}):
			self.assertTrue(prepare(bad, 1)[1], bad)

	def test_the_summary_includes_the_extras(self):
		rows = [{"component_kind": "Profile", "length_mm": 1500, "qty": 2}, {"component_kind": "Glass", "area_sqm": 0.2, "qty": 1}, {"component_kind": "Accessory", "qty": 4}]
		out = add_to_summary({"total_components": 10, "profile_length_m": 5.0, "glass_area_sqm": 1.0}, rows)
		self.assertEqual((out["total_components"], out["profile_length_m"], out["glass_area_sqm"]), (13, 8.0, 1.2))
