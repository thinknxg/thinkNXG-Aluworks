import unittest

from thinknxg_aluworks.budget import variance as V


class TestVariance(unittest.TestCase):
	def test_original_budget_is_the_total_before_the_first_revision(self):
		revs = [{"revision_no": 2, "total_before": 1200}, {"revision_no": 1, "total_before": 1000}]
		self.assertEqual(V.original_budget(1500, revs), 1000)
		self.assertEqual(V.original_budget(1500, []), 1500)
		self.assertEqual(V.original_budget(1500, None), 1500)

	def test_variance_is_revised_minus_actual(self):
		self.assertEqual(V.variance(1000, 400), 600)
		self.assertEqual(V.variance(1000, 1250), -250)
		self.assertEqual(V.variance_percent(1000, 250), 75.0)
		self.assertEqual(V.variance_percent(1000, 1250), -25.0)
		self.assertEqual(V.variance_percent(0, 50), 0.0)

	def test_estimate_to_complete(self):
		# 200 committed, 300 of budget uncommitted and unspent (1000 - 500 - 200), half the work left
		self.assertEqual(V.estimate_to_complete(1000, 200, 500, 50), 350.0)
		self.assertEqual(V.estimate_to_complete(1000, 200, 500, 100), 200.0)
		self.assertEqual(V.estimate_to_complete(1000, 200, 500, 0), 500.0)
		# nothing left of the budget: only the commitments remain
		self.assertEqual(V.estimate_to_complete(1000, 300, 900, 10), 300.0)
		self.assertEqual(V.estimate_to_complete(1000, 0, 0, 150), 0.0)

	def test_alert_takes_the_worst_condition(self):
		self.assertEqual(V.alert(1000, 1100, 0, 1100), V.OVER)
		self.assertEqual(V.alert(1000, 900, 0, 1100), V.FORECAST)
		self.assertEqual(V.alert(1000, 500, 350, 900, 80), V.NEAR)
		self.assertEqual(V.alert(1000, 100, 100, 500, 80), V.ON_TRACK)
		self.assertEqual(V.alert(1000, 1000, 0, 1000), V.NEAR)
		self.assertTrue(V.needs_attention(V.NEAR) and not V.needs_attention(V.ON_TRACK))

	def test_summarise_adds_the_lines_and_flags_the_row(self):
		parts = [V.line_metrics({"budget_amount": 600, "committed_amount": 100, "actual_amount": 400}, 50),
				 V.line_metrics({"budget_amount": 400, "committed_amount": 0, "actual_amount": 450}, 50)]
		row = V.summarise(parts)
		self.assertEqual((row["revised_budget"], row["actual"], row["committed"]), (1000, 850, 100))
		self.assertEqual(row["variance"], 150)
		self.assertEqual(row["overrun"], 0)
		self.assertEqual(row["estimate_to_complete"], 100 + 50)
		self.assertEqual(row["forecast"], 1000.0)
		self.assertEqual(row["alert"], V.NEAR)
		over = V.summarise([V.line_metrics({"budget_amount": 100, "committed_amount": 0, "actual_amount": 130}, 100)])
		self.assertEqual((over["alert"], over["overrun"], over["over_budget"], over["needs_attention"]), (V.OVER, 30, 1, 1))

	def test_cumulative_and_month_key(self):
		rows = V.cumulative([{"actual": 10}, {"actual": 5.5}, {"actual": 4.5}])
		self.assertEqual([r["cumulative_actual"] for r in rows], [10, 15.5, 20])
		self.assertEqual(V.month_key("2026-03-14"), "2026-03")
