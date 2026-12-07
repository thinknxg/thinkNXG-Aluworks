import unittest

from thinknxg_aluworks.utils import enquiry_rules as R


class TestEnquiryRules(unittest.TestCase):
	base = {"mobile_no": "+96890000000", "enquiry_date": "2026-12-01", "status": "Open"}

	def test_transitions(self):
		self.assertTrue(R.transition_allowed("Open", "Quoted"))
		self.assertTrue(R.transition_allowed("Lost", "Open"))
		self.assertFalse(R.transition_allowed("Lost", "Won"))
		self.assertFalse(R.transition_allowed("Won", "Open"))
		self.assertFalse(R.transition_allowed("Open", "Nonsense"))
		self.assertTrue(R.transition_allowed(None, "Open"))

	def test_contact_required(self):
		self.assertTrue(R.enquiry_errors({"enquiry_date": "2026-12-01", "status": "Open"}))
		self.assertEqual(R.enquiry_errors(self.base), [])
		self.assertEqual(R.enquiry_errors({"email_id": "a@b.co", "status": "Open"}), [])

	def test_dates_value_lost_reason(self):
		self.assertTrue(R.enquiry_errors({**self.base, "expected_order_date": "2026-11-30"}))
		self.assertEqual(R.enquiry_errors({**self.base, "expected_order_date": "2026-12-01"}), [])
		self.assertTrue(R.enquiry_errors({**self.base, "estimated_project_value": -1}))
		self.assertTrue(R.enquiry_errors({**self.base, "status": "Lost"}))
		self.assertEqual(R.enquiry_errors({**self.base, "status": "Lost", "lost_reason": "Price"}), [])

	def test_follow_up_row_dates(self):
		v = {**self.base, "follow_ups": [{"follow_up_date": "2026-12-05", "next_follow_up_date": "2026-12-01"}]}
		self.assertTrue(R.enquiry_errors(v))

	def test_follow_up_summary(self):
		rows = [
			{"follow_up_date": "2026-12-01", "next_follow_up_date": "2026-12-05"},
			{"follow_up_date": "2026-12-10", "next_follow_up_date": "2026-12-15"},
		]
		out = R.follow_up_summary({"follow_ups": rows, "status": "Open"})
		self.assertEqual(out["last_contacted_on"], "2026-12-10")
		self.assertEqual(out["next_follow_up_date"], "2026-12-15")
		self.assertIsNone(R.follow_up_summary({"follow_ups": rows, "status": "Won"})["next_follow_up_date"])
		keep = R.follow_up_summary({"follow_ups": [{"follow_up_date": "2026-12-01"}], "next_follow_up_date": "2026-12-20", "status": "Open"})
		self.assertEqual(keep["next_follow_up_date"], "2026-12-20")

	def test_reminder_due(self):
		self.assertTrue(R.reminder_due("Open", "2026-12-07", "2026-12-07"))
		self.assertTrue(R.reminder_due("Quoted", "2026-12-01", "2026-12-07"))
		self.assertFalse(R.reminder_due("Open", "2026-12-08", "2026-12-07"))
		self.assertFalse(R.reminder_due("Won", "2026-12-01", "2026-12-07"))
		self.assertFalse(R.reminder_due("On Hold", "2026-12-01", "2026-12-07"))
		self.assertFalse(R.reminder_due("Open", None, "2026-12-07"))

	def test_conversion_table(self):
		rows = [
			{"enquiry_date": "2026-11-03", "status": "Won", "material_type": "Aluminium", "estimated_project_value": 100},
			{"enquiry_date": "2026-11-20", "status": "Lost", "material_type": "uPVC", "estimated_project_value": 50},
			{"enquiry_date": "2026-11-21", "status": "Open", "material_type": "Aluminium", "estimated_project_value": 30},
			{"enquiry_date": "2026-12-02", "status": "Won", "material_type": "Aluminium", "estimated_project_value": 70},
		]
		by_month = {r["group"]: r for r in R.conversion_table(rows, "Month")}
		self.assertEqual(by_month["2026-11"]["total"], 3)
		self.assertEqual(by_month["2026-11"]["conversion_pct"], 33.3)
		self.assertEqual(by_month["2026-11"]["win_rate_pct"], 50.0)
		self.assertEqual(by_month["2026-12"]["won_value"], 70)
		by_mat = {r["group"]: r for r in R.conversion_table(rows, "Material Type")}
		self.assertEqual(by_mat["Aluminium"]["total"], 3)
		self.assertEqual(by_mat["uPVC"]["win_rate_pct"], 0.0)
		self.assertEqual(R.conversion_table([{"status": "Open"}], "Enquiry Source")[0]["group"], "Not Set")
		with self.assertRaises(ValueError):
			R.conversion_table(rows, "Colour")


if __name__ == "__main__":
	unittest.main()
