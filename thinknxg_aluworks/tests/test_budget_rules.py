import unittest

from thinknxg_aluworks.budget import rules as R


class TestWorkflow(unittest.TestCase):
	def test_budget_workflow_path_and_roles(self):
		from thinknxg_aluworks.workflows import definitions as D

		T = "NXG Project Budget"
		self.assertEqual(D.next_state(T, "Draft", "Send for Review"), "Pending Review")
		self.assertEqual(D.next_state(T, "Pending Approval", "Approve"), "Approved")
		self.assertEqual(D.next_state(T, "Approved", "Close"), "Closed")
		self.assertIsNone(D.next_state(T, "Draft", "Approve"))
		self.assertIsNone(D.next_state(T, "Closed", "Revise"))
		self.assertIn("Project Manager", D.roles_for(T, "Draft", "Send for Review"))
		self.assertNotIn("Project Manager", D.roles_for(T, "Pending Review", "Send for Approval"))
		self.assertIn("Accounts User", D.roles_for(T, "Pending Review", "Send for Approval"))
		self.assertNotIn("Accounts User", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertIn("Management User", D.roles_for(T, "Pending Approval", "Approve"))

	def test_only_preparing_roles_start_a_budget_from_a_boq(self):
		self.assertTrue(R.may_prepare(["Project Manager"]))
		self.assertFalse(R.may_prepare(["Design Engineer"]))


class TestMaths(unittest.TestCase):
	def test_balance_and_percent(self):
		self.assertEqual(R.line_balance(1000, 300, 150), 550)
		self.assertEqual(R.line_balance(100, 80, 40), -20)
		self.assertEqual(R.percent_used(1000, 300, 500), 80)
		self.assertEqual(R.percent_used(0, 0, 0), 0)
		self.assertEqual(R.percent_used(0, 10, 0), 100)

	def test_totals(self):
		t = R.totals([{"budget_amount": 100, "committed_amount": 20, "actual_amount": 5}, {"budget_amount": 50}])
		self.assertEqual(t, {"total_budget": 150.0, "total_committed": 20.0, "total_actual": 5.0, "total_balance": 125.0})

	def test_grouping(self):
		rows = [{"item_group": "Profiles", "amount": 10}, {"item_group": "Glass", "amount": 5}, {"item_group": "Profiles", "amount": 2.5}, {"item_group": "", "amount": 1}]
		self.assertEqual(R.group_amounts(rows), {"Profiles": 12.5, "Glass": 5.0, "Other materials": 1.0})


class TestMerge(unittest.TestCase):
	def test_manual_lines_survive_and_boq_lines_follow_the_boq(self):
		existing = [
			{"source": "Manual", "description": "Site labour", "budget_amount": 500},
			{"source": "BOQ", "description": "Profiles", "budget_amount": 100},
			{"source": "BOQ", "description": "Glass", "budget_amount": 40},
			{"source": "BOQ", "description": "Sealant", "budget_amount": 10, "committed_amount": 4},
		]
		lines, changes = R.merge_lines(existing, {"Profiles": 120, "Hardware": 30})
		by = {l["description"]: l for l in lines}
		self.assertEqual(by["Site labour"]["budget_amount"], 500)
		self.assertEqual(by["Profiles"]["budget_amount"], 120)
		self.assertNotIn("Glass", by)  # nothing booked on it, so it goes
		self.assertEqual(by["Sealant"]["budget_amount"], 0)  # cost is booked, so it stays at zero
		self.assertEqual(by["Hardware"]["source"], "BOQ")
		self.assertEqual({c[0] for c in changes}, {"Profiles", "Glass", "Sealant", "Hardware"})

	def test_estimate_lines_merge_on_their_own(self):
		existing = [{"source": "BOQ", "description": "Profiles", "budget_amount": 100}, {"source": "Estimate", "description": "Labour", "budget_amount": 50}]
		lines, changes = R.merge_lines(existing, {"Labour": 60, "Transport": 5}, source="Estimate")
		by = {l["description"]: l for l in lines}
		self.assertEqual(by["Profiles"]["budget_amount"], 100)
		self.assertEqual((by["Labour"]["budget_amount"], by["Transport"]["source"]), (60, "Estimate"))
		self.assertEqual({c[0] for c in changes}, {"Labour", "Transport"})

	def test_estimate_lines_skip_zero_totals(self):
		got = R.estimate_lines({"total_fabrication": 10, "total_labour": 0, "total_installation": 5.554, "total_overhead": None})
		self.assertEqual([(g[0], g[3]) for g in got], [("Fabrication", 10.0), ("Installation", 5.55)])

	def test_nothing_changes_when_the_boq_is_unchanged(self):
		existing = [{"source": "BOQ", "description": "Profiles", "budget_amount": 100}]
		lines, changes = R.merge_lines(existing, {"Profiles": 100})
		self.assertEqual(changes, [])
		self.assertEqual(lines[0]["budget_amount"], 100)


class TestCosts(unittest.TestCase):
	def test_distribute_adds_up(self):
		self.assertEqual(R.distribute(100, [1, 1, 1]), [33.33, 33.33, 33.34])
		self.assertEqual(R.distribute(90, [60, 30]), [60.0, 30.0])
		self.assertEqual(R.distribute(50, [0, 0]), [50.0, 0.0])
		self.assertEqual(R.distribute(7, []), [])
		self.assertAlmostEqual(sum(R.distribute(1234.57, [3, 5, 7, 11])), 1234.57, places=2)

	def test_head_state(self):
		self.assertEqual(R.head_state(50, 80), "ok")
		self.assertEqual(R.head_state(80, 80), "warning")
		self.assertEqual(R.head_state(100, 80), "warning")
		self.assertEqual(R.head_state(100.5, 80), "over")
		self.assertEqual(R.head_state(95, 0), "ok")

	def test_purchase_check(self):
		self.assertEqual(R.check_purchase(1000, 100, 100, 80, "Block", False)[0], "ok")
		self.assertEqual(R.check_purchase(1000, 700, 150, 80, "Block", False)[0], "warn")
		self.assertEqual(R.check_purchase(1000, 900, 200, 80, "Warn", False)[0], "warn")
		self.assertEqual(R.check_purchase(1000, 900, 200, 80, "Block", False)[0], "block")
		self.assertEqual(R.check_purchase(1000, 900, 200, 80, "Block", True)[0], "warn")
		self.assertEqual(R.check_purchase(1000, 900, 0, 80, "Block", False)[0], "ok")
		self.assertEqual(R.check_purchase(0, 0, 10, 80, "Block", False)[0], "block")
