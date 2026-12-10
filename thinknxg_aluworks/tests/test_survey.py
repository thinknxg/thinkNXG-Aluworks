import unittest

from thinknxg_aluworks.utils import survey as S


def row(**kw):
	base = {"floor": "1", "opening_ref": "W1", "unit": "mm", "width": 1200, "height": 1500, "quantity": 2}
	base.update(kw)
	return base


class TestSurvey(unittest.TestCase):
	def test_opening_numbers_restart_for_each_series_and_category(self):
		rows = [
			{"opening_series": "MW01", "product_category": "Window"}, {"opening_series": "MW01", "product_category": "Window"},
			{"opening_series": "MW01", "product_category": "Door"}, {"opening_series": "MW02", "product_category": "Window"},
			{"opening_series": "MW02", "product_category": "Door"},
		]
		for i, number in S.assign_opening_refs(rows):
			rows[i]["opening_ref"] = number
		self.assertEqual([r["opening_ref"] for r in rows], ["MW01-W-01", "MW01-W-02", "MW01-D-01", "MW02-W-01", "MW02-D-01"])

	def test_numbers_are_stable_and_continue_after_existing_openings(self):
		rows = [{"opening_series": "MW01", "product_category": "Window", "opening_ref": "MW01-W-01"},
				{"opening_series": "MW01", "product_category": "Window"}]
		self.assertEqual(S.assign_opening_refs(rows), [(1, "MW01-W-02")])
		self.assertEqual(S.assign_opening_refs(rows[1:], taken=["MW01-W-01", "MW01-W-07"]), [(0, "MW01-W-08")])
		self.assertEqual(S.assign_opening_refs(rows[:1]), [])

	def test_changed_category_or_repeated_number_is_renumbered(self):
		rows = [{"opening_series": "MW01", "product_category": "Door", "opening_ref": "MW01-W-01"},
				{"opening_series": "MW01", "product_category": "Window", "opening_ref": "MW01-W-01"},
				{"opening_series": "MW01", "product_category": "Window", "opening_ref": "MW01-W-01"}]
		self.assertEqual(S.assign_opening_refs(rows), [(0, "MW01-D-01"), (2, "MW01-W-02")])

	def test_rows_without_a_series_keep_their_typed_reference(self):
		rows = [{"product_category": "Window", "opening_ref": "W1"}, {"opening_series": "", "product_category": "Window"}]
		self.assertEqual(S.assign_opening_refs(rows), [])
		self.assertTrue(S.row_errors({"floor": "1", "width": 1, "height": 1, "quantity": 1, "unit": "mm", "opening_ref": ""}, 1))

	def test_units_normalised_to_mm(self):
		self.assertEqual(S.row_derived(row())["area_sqm"], 1.8)
		d = S.row_derived(row(unit="cm", width=120, height=150))
		self.assertEqual((d["width_mm"], d["height_mm"]), (1200.0, 1500.0))
		d = S.row_derived(row(unit="in", width=48, height=60))
		self.assertEqual((d["width_mm"], d["height_mm"]), (1219.2, 1524.0))

	def test_row_errors(self):
		self.assertEqual(S.row_errors(row(), 1), [])
		self.assertTrue(S.row_errors(row(floor=""), 1))
		self.assertTrue(S.row_errors(row(opening_ref=" "), 1))
		self.assertTrue(S.row_errors(row(width=0), 1))
		self.assertTrue(S.row_errors(row(quantity=0), 1))
		self.assertTrue(S.row_errors(row(unit="yard"), 1))
		self.assertTrue(S.row_errors(row(wall_thickness_mm=-5), 1))

	def test_lintel_above_sill(self):
		self.assertTrue(S.row_errors(row(sill_level_mm=900, lintel_level_mm=800), 1))
		self.assertTrue(S.row_errors(row(sill_level_mm=900, lintel_level_mm=900), 1))
		self.assertEqual(S.row_errors(row(sill_level_mm=900, lintel_level_mm=2100), 1), [])
		self.assertEqual(S.row_errors(row(sill_level_mm=0, lintel_level_mm=0), 1), [])
		self.assertEqual(S.row_errors(row(sill_level_mm=0, lintel_level_mm=2100), 1), [])

	def test_opening_key_is_stable(self):
		a = S.opening_key("ENQ-1", row(building="Tower A", room="Living"))
		b = S.opening_key("ENQ-1", row(building=" tower  a ", room="LIVING", opening_ref="w1"))
		self.assertEqual(a, b)
		self.assertNotEqual(a, S.opening_key("ENQ-2", row(building="Tower A", room="Living")))

	def test_duplicates_and_survey_errors(self):
		rows = [row(), row(opening_ref="W2"), row(opening_ref="w1")]
		self.assertEqual(S.duplicate_openings("E", rows), [(1, 3)])
		errs = S.survey_errors({"enquiry": "E", "measurements": rows})
		self.assertEqual(len(errs), 1)
		self.assertTrue(S.survey_errors({"enquiry": "E", "measurements": []}))

	def test_customer_approval_needs_details(self):
		base = {"enquiry": "E", "measurements": [row()], "customer_approval": 1}
		self.assertEqual(len(S.survey_errors(base)), 2)
		ok = {**base, "customer_approved_by": "Mr Ali", "customer_approval_date": "2026-12-07"}
		self.assertEqual(S.survey_errors(ok), [])

	def test_series_warnings(self):
		limits = {"min_width_mm": 400, "max_width_mm": 3000, "min_height_mm": 400, "max_height_mm": 2400}
		self.assertEqual(S.series_warnings(row(), limits), [])
		self.assertEqual(len(S.series_warnings(row(width=3500), limits)), 1)
		self.assertEqual(S.series_warnings(row(width=3500), None), [])

	def test_totals(self):
		t = S.totals([row(), row(opening_ref="W2", quantity=1, width=1000, height=1000)])
		self.assertEqual(t["total_openings"], 3)
		self.assertEqual(t["total_area_sqm"], 4.6)

	def test_floor_order_and_summary(self):
		floors = ["Roof", "2", "Ground Floor", "B1", "1st Floor", "Basement 2", "Mezzanine", "Podium"]
		ordered = sorted(floors, key=S.floor_sort_key)
		self.assertEqual(ordered, ["Basement 2", "B1", "Ground Floor", "Mezzanine", "1st Floor", "2", "Podium", "Roof"])
		rows = [
			{"floor": "2", "quantity": 2, "area_sqm": 1.5}, {"floor": "Ground", "quantity": 1, "area_sqm": 2.0},
			{"floor": "2", "quantity": 1, "area_sqm": 1.0},
		]
		out = S.floor_summary(rows)
		self.assertEqual([b["floor"] for b in out], ["Ground", "2"])
		self.assertEqual(out[1], {"floor": "2", "lines": 2, "openings": 3, "area_sqm": 4.0})


if __name__ == "__main__":
	unittest.main()
