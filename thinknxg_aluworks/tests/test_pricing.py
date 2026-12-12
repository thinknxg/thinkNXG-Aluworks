import unittest

from thinknxg_aluworks.quotation import pricing as P

ITEMS = [
	{"quantity": 2, "list_rate": 100.0, "discount_percent": 0, "unit_cost": 70.0},
	{"quantity": 1, "list_rate": 50.0, "discount_percent": 10, "unit_cost": 30.0},
]


class TestPricing(unittest.TestCase):
	def test_line_and_totals(self):
		lines, t = P.price_quotation(ITEMS, 0)
		self.assertEqual([l["net_rate"] for l in lines], [100.0, 45.0])
		self.assertEqual([l["amount"] for l in lines], [200.0, 45.0])
		self.assertEqual(t["total_list"], 250.0)
		self.assertEqual(t["net_total"], 245.0)
		self.assertEqual(t["line_discount_total"], 5.0)
		self.assertEqual(t["total_after_discount"], 245.0)
		self.assertEqual(t["total_cost"], 170.0)
		self.assertAlmostEqual(t["margin_percent"], 30.61, places=2)
		self.assertAlmostEqual(t["effective_discount_percent"], 2.0)

	def test_overall_discount_is_on_net_total(self):
		_, t = P.price_quotation(ITEMS, 10)
		self.assertEqual(t["additional_discount_amount"], 24.5)
		self.assertEqual(t["total_after_discount"], 220.5)
		self.assertAlmostEqual(t["effective_discount_percent"], 11.8, places=2)

	def test_rounding_to_three_places(self):
		_, t = P.price_quotation([{"quantity": 3, "list_rate": 10.3333, "discount_percent": 7.5, "unit_cost": 5}], 0)
		self.assertEqual(t["net_total"], round(round(10.3333 * 0.925, 3) * 3, 3))

	def test_empty_and_zero_totals_do_not_divide_by_zero(self):
		_, t = P.price_quotation([], 0)
		self.assertEqual((t["margin_percent"], t["effective_discount_percent"]), (0.0, 0.0))

	def test_no_approval_within_limits(self):
		_, t = P.price_quotation(ITEMS, 0)
		self.assertEqual(P.approval_reasons(t, ITEMS, 10, 10), [])

	def test_total_discount_above_limit(self):
		_, t = P.price_quotation(ITEMS, 10)
		self.assertIn("The total discount is above the limit", P.approval_reasons(t, ITEMS, 5, 10))
		self.assertNotIn("The margin is below the minimum", P.approval_reasons(t, ITEMS, 5, 10))

	def test_single_line_discount_above_limit(self):
		items = [{**ITEMS[0], "discount_percent": 8}, ITEMS[1]]
		_, t = P.price_quotation(items, 0)
		self.assertIn("A line discount is above the limit", P.approval_reasons(t, items, 5, 10))
		self.assertNotIn("A line discount is above the limit", P.approval_reasons(t, items, 10, 10))

	def test_margin_below_minimum(self):
		_, t = P.price_quotation(ITEMS, 0)
		self.assertIn("The margin is below the minimum", P.approval_reasons(t, ITEMS, 5, 40))

	def test_below_cost_always_needs_approval_and_hides_figures(self):
		items = [{"quantity": 1, "list_rate": 100.0, "discount_percent": 0, "unit_cost": 120.0}]
		_, t = P.price_quotation(items, 0)
		reasons = P.approval_reasons(t, items, 100, 0)
		self.assertEqual(reasons, ["The price is below cost"])
		self.assertFalse([r for r in reasons if any(c.isdigit() for c in r)])

	def test_errors(self):
		self.assertTrue(P.quotation_errors({"items": []}))
		self.assertTrue(P.quotation_errors({"items": [{"discount_percent": 120}]}))
		self.assertTrue(P.quotation_errors({"items": [{}], "additional_discount_percent": -1}))
		self.assertEqual(P.quotation_errors({"items": [{"discount_percent": 5}], "additional_discount_percent": 5}), [])

	def test_sync_keeps_discounts_and_follows_estimate(self):
		est = [
			{"project_opening": "O1", "opening_ref": "W1", "location": "1 / Hall", "quantity": 2, "unit_selling": 90, "unit_cost": 60, "width_mm": 1800, "height_mm": 1200, "technology": "Aluminium"},
			{"project_opening": "O2", "opening_ref": "W2", "quantity": 1, "unit_selling": 40, "unit_cost": 25, "width_mm": 900, "height_mm": 900},
		]
		rows = P.sync_with_estimate([{"project_opening": "O1", "discount_percent": 4}, {"project_opening": "GONE", "discount_percent": 9}], est)
		self.assertEqual([r["project_opening"] for r in rows], ["O1", "O2"])
		self.assertEqual([r["discount_percent"] for r in rows], [4.0, 0.0])
		self.assertEqual(rows[0]["list_rate"], 90)
		self.assertIn("1800 x 1200 mm", rows[0]["description"])

	def test_sync_keeps_an_edited_description_and_prefers_the_estimate_text(self):
		est = [
			{"project_opening": "O1", "opening_ref": "W1", "quantity": 1, "unit_selling": 90, "unit_cost": 60, "description": "Sliding window, lounge"},
			{"project_opening": "O2", "opening_ref": "W2", "quantity": 1, "unit_selling": 40, "unit_cost": 25, "width_mm": 900, "height_mm": 900},
		]
		rows = P.sync_with_estimate([{"project_opening": "O2", "description": "Fixed pane, stair"}], est)
		self.assertEqual([r["description"] for r in rows], ["Sliding window, lounge", "Fixed pane, stair"])
		self.assertEqual(P.sync_with_estimate([], est)[1]["description"], "W2 - 900 x 900 mm")
