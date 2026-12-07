import unittest
from datetime import date

from thinknxg_aluworks.aftersales import rules as R

TERMS = {"frame_years": 10, "glass_years": 5, "hardware_years": 2, "finish_years": 10, "installation_years": 1}


class TestCoverDates(unittest.TestCase):
	def test_ten_years_end_the_day_before_the_anniversary(self):
		self.assertEqual(R.cover_end(date(2026, 1, 1), 10), date(2035, 12, 31))

	def test_mid_year_start(self):
		self.assertEqual(R.cover_end(date(2026, 3, 15), 2), date(2028, 3, 14))

	def test_leap_day_start_clamps(self):
		self.assertEqual(R.cover_end(date(2024, 2, 29), 1), date(2025, 2, 27))

	def test_month_end_start_clamps(self):
		self.assertEqual(R.add_months(date(2026, 1, 31), 1), date(2026, 2, 28))

	def test_half_years(self):
		self.assertEqual(R.cover_end(date(2026, 1, 1), 1.5), date(2027, 6, 30))

	def test_zero_or_blank_is_no_cover(self):
		self.assertIsNone(R.cover_end(date(2026, 1, 1), 0))
		self.assertIsNone(R.cover_end(date(2026, 1, 1), None))

	def test_string_dates_are_accepted(self):
		self.assertEqual(R.cover_end("2026-01-01", 1), date(2026, 12, 31))

	def test_all_parts(self):
		d = R.cover_dates(date(2026, 1, 1), TERMS)
		self.assertEqual((d["Frame"], d["Glass"], d["Hardware"], d["Installation"]), (date(2035, 12, 31), date(2030, 12, 31), date(2027, 12, 31), date(2026, 12, 31)))

	def test_last_cover_is_the_latest(self):
		self.assertEqual(R.last_cover(R.cover_dates(date(2026, 1, 1), TERMS)), date(2035, 12, 31))
		self.assertIsNone(R.last_cover({"Frame": None}))


class TestStatus(unittest.TestCase):
	dates = R.cover_dates(date(2026, 1, 1), TERMS)

	def test_active_while_any_part_is_covered(self):
		self.assertEqual(R.status_for("Active", self.dates, date(2034, 1, 1)), "Active")

	def test_last_day_is_still_active(self):
		self.assertEqual(R.status_for("Active", self.dates, date(2035, 12, 31)), "Active")

	def test_expires_the_day_after(self):
		self.assertEqual(R.status_for("Active", self.dates, date(2036, 1, 1)), "Expired")

	def test_void_stays_void(self):
		self.assertEqual(R.status_for("Void", self.dates, date(2036, 1, 1)), "Void")
		self.assertEqual(R.status_for("Void", self.dates, date(2026, 6, 1)), "Void")

	def test_no_cover_at_all_is_expired(self):
		self.assertEqual(R.status_for("Active", {"Frame": None}, date(2026, 1, 1)), "Expired")


class TestPickTerms(unittest.TestCase):
	T = [{"name": "ALL"}, {"name": "SLIDER", "product_system": "Slider"}, {"name": "OLD", "product_system": "Casement", "disabled": 1}]

	def test_exact_system(self):
		self.assertEqual(R.pick_terms(self.T, "Slider")["name"], "SLIDER")

	def test_general_fallback(self):
		self.assertEqual(R.pick_terms(self.T, "Casement")["name"], "ALL")
		self.assertEqual(R.pick_terms(self.T, None)["name"], "ALL")

	def test_none(self):
		self.assertIsNone(R.pick_terms([], "Slider"))
		self.assertIsNone(R.pick_terms([self.T[1]], "Casement"))


class TestVerdict(unittest.TestCase):
	dates = R.cover_dates(date(2026, 1, 1), TERMS)

	def test_in_cover(self):
		v, note = R.verdict("Active", self.dates, "Glass", date(2028, 5, 1))
		self.assertEqual(v, R.IN_COVER)
		self.assertIn("2030-12-31", note)

	def test_on_the_last_day(self):
		self.assertEqual(R.verdict("Active", self.dates, "Hardware", date(2027, 12, 31))[0], R.IN_COVER)

	def test_after_the_last_day(self):
		v, note = R.verdict("Active", self.dates, "Hardware", date(2028, 1, 1))
		self.assertEqual(v, R.OUT_COVER)
		self.assertIn("ended", note)

	def test_part_with_no_cover(self):
		d = R.cover_dates(date(2026, 1, 1), {"frame_years": 10})
		self.assertEqual(R.verdict("Active", d, "Glass", date(2026, 2, 1))[0], R.OUT_COVER)

	def test_void_is_never_covered(self):
		v, note = R.verdict("Void", self.dates, "Frame", date(2026, 2, 1), "Customer modified it")
		self.assertEqual(v, R.OUT_COVER)
		self.assertIn("Customer modified it", note)

	def test_other_parts_are_not_covered_automatically(self):
		self.assertEqual(R.verdict("Active", self.dates, "Other", date(2026, 2, 1))[0], R.OUT_COVER)


class TestCharge(unittest.TestCase):
	def test_following_the_verdict_needs_no_reason(self):
		self.assertIsNone(R.charge_problem(R.OUT_COVER, 1, ""))
		self.assertIsNone(R.charge_problem(R.IN_COVER, 0, ""))

	def test_waiving_needs_a_reason(self):
		self.assertIsNotNone(R.charge_problem(R.OUT_COVER, 0, ""))
		self.assertIsNone(R.charge_problem(R.OUT_COVER, 0, "Goodwill"))

	def test_charging_in_warranty_needs_a_reason(self):
		self.assertIsNotNone(R.charge_problem(R.IN_COVER, 1, "  "))


class TestSteps(unittest.TestCase):
	def test_forward_steps(self):
		for a, b in (("Open", "Scheduled"), ("Scheduled", "In Progress"), ("In Progress", "Resolved"), ("Resolved", "Closed"), ("Open", "Cancelled")):
			self.assertIsNone(R.step_problem(a, b), (a, b))

	def test_closed_and_cancelled_are_final(self):
		self.assertIsNotNone(R.step_problem("Closed", "Open"))
		self.assertIsNotNone(R.step_problem("Cancelled", "Open"))

	def test_cannot_skip_closing(self):
		self.assertIsNotNone(R.step_problem("In Progress", "Closed"))

	def test_resolved_can_be_reopened_to_in_progress(self):
		self.assertIsNone(R.step_problem("Resolved", "In Progress"))


class TestResolveClose(unittest.TestCase):
	def test_resolve_needs_work_done(self):
		self.assertIsNotNone(R.resolve_problem([]))
		self.assertIsNotNone(R.resolve_problem([{"work_done": " "}]))
		self.assertIsNone(R.resolve_problem([{"work_done": "Replaced roller"}]))

	def test_close_needs_invoice_for_chargeable_work(self):
		self.assertIsNotNone(R.close_problem(1, 100, None))
		self.assertIsNone(R.close_problem(1, 100, "SINV-1"))
		self.assertIsNone(R.close_problem(1, 0, None))
		self.assertIsNone(R.close_problem(0, 0, None))

	def test_invoice_rules(self):
		self.assertIsNone(R.invoice_problem(1, 50, None, "Resolved", "SRV-ITEM"))
		self.assertIsNotNone(R.invoice_problem(0, 50, None, "Resolved", "SRV-ITEM"))
		self.assertIsNotNone(R.invoice_problem(1, 0, None, "Resolved", "SRV-ITEM"))
		self.assertIsNotNone(R.invoice_problem(1, 50, "SINV-1", "Resolved", "SRV-ITEM"))
		self.assertIsNotNone(R.invoice_problem(1, 50, None, "In Progress", "SRV-ITEM"))
		self.assertIsNotNone(R.invoice_problem(1, 50, None, "Resolved", None))
