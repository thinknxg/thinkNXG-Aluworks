import unittest

from thinknxg_aluworks.budget import revision_rules as R


class TestBudgetRevisionRules(unittest.TestCase):
	def test_workflow_path_and_roles(self):
		from thinknxg_aluworks.workflows import definitions as D

		T = "NXG Budget Revision Request"
		self.assertEqual(D.next_state(T, "Draft", "Send for Approval"), "Pending Approval")
		self.assertEqual(D.next_state(T, "Pending Approval", "Approve"), "Applied")
		self.assertIsNone(D.next_state(T, "Applied", "Cancel"))
		self.assertIn("Management User", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertNotIn("Accounts User", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertIn("Accounts User", D.roles_for(T, "Draft", "Send for Approval"))
		self.assertNotIn("Sales User", D.roles_for(T, "Draft", "Send for Approval"))

	def test_line_figures(self):
		self.assertEqual(R.line_figures(1000, 1250), {"change_amount": 250.0, "change_percent": 25.0, "change_type": "Increased"})
		self.assertEqual(R.line_figures(1000, 900)["change_type"], "Decreased")
		self.assertEqual(R.line_figures(1000, 1000)["change_type"], "Unchanged")
		self.assertEqual(R.line_figures(0, 500, is_new=True), {"change_amount": 500.0, "change_percent": 100.0, "change_type": "Added"})

	def test_a_target_cannot_fall_below_spend_or_below_zero(self):
		self.assertEqual(R.line_problem(100, 40, 50), "")
		self.assertEqual(R.line_problem(90, 40, 50), "")
		self.assertEqual(R.line_problem(89, 40, 50), "below_spend")
		self.assertEqual(R.line_problem(-1, 0, 0), "negative")
		# an overspent line may stay as it is or be raised, but not cut
		self.assertEqual(R.line_problem(80, 60, 40, current=80), "")
		self.assertEqual(R.line_problem(90, 60, 40, current=80), "")
		self.assertEqual(R.line_problem(70, 60, 40, current=80), "below_spend")

	def test_summary_and_type(self):
		rows = [{"current_amount": 1000, "revised_amount": 1200}, {"current_amount": 500, "revised_amount": 400}, {"current_amount": 0, "revised_amount": 100}]
		s = R.summarise(rows)
		self.assertEqual((s["current_total"], s["revised_total"], s["net_change"]), (1500.0, 1700.0, 200.0))
		self.assertEqual((s["total_increase"], s["total_decrease"], s["revision_type"], s["net_change_percent"]), (300.0, 100.0, "Increase", 13.33))
		self.assertEqual(R.summarise([{"current_amount": 100, "revised_amount": 150}, {"current_amount": 100, "revised_amount": 50}])["revision_type"], "Reallocation")
		self.assertEqual(R.summarise([{"current_amount": 100, "revised_amount": 100}])["revision_type"], "No Change")
		self.assertEqual(R.summarise([{"current_amount": 100, "revised_amount": 80}])["revision_type"], "Decrease")

	def test_a_reallocation_must_net_zero(self):
		self.assertEqual(R.reason_problem("Reallocation", "Increase"), "reallocation_not_zero")
		self.assertEqual(R.reason_problem("Reallocation", "Reallocation"), "")
		self.assertEqual(R.reason_problem("Price Escalation", "Increase"), "")

	def test_original_amounts_come_from_the_first_revision_that_touched_the_line(self):
		lines = [{"name": "a", "budget_amount": 1500}, {"name": "b", "budget_amount": 700}, {"name": "c", "budget_amount": 100}, {"name": "d", "budget_amount": 40}]
		applied = [
			{"order": 2, "rows": [{"budget_line": "a", "current_amount": 1200}]},
			{"order": 1, "rows": [{"budget_line": "a", "current_amount": 1000}, {"budget_line": "c", "current_amount": 0, "is_new": True}]},
		]
		out = R.original_amounts(lines, applied)
		self.assertEqual(out, {"a": 1000.0, "b": 700.0, "c": 0.0, "d": 40.0})
