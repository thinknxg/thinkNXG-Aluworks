import unittest

from thinknxg_aluworks.revision import pnl_rules as R


def gl(root, debit=0, credit=0, **kw):
	return {"root_type": root, "debit": debit, "credit": credit, **kw}


class TestPnlRules(unittest.TestCase):
	def test_income_and_expense_by_revision_with_unattributed(self):
		entries = [gl("Income", credit=1000, project_revision="PRV-1"), gl("Expense", debit=400, project_revision="PRV-1"),
				   gl("Income", credit=500), gl("Expense", debit=200), gl("Expense", credit=50, project_revision="PRV-1"), gl("Asset", debit=999)]
		rows = R.group_rows(entries, "Project Revision")
		self.assertEqual([r["group"] for r in rows], ["PRV-1", R.UNATTRIBUTED])
		self.assertEqual((rows[0]["income"], rows[0]["expense"], rows[0]["profit"], rows[0]["margin"]), (1000.0, 350.0, 650.0, 65.0))
		self.assertEqual((rows[1]["income"], rows[1]["expense"], rows[1]["profit"]), (500.0, 200.0, 300.0))

	def test_groups_add_up_to_the_whole_whatever_the_grouping(self):
		entries = [gl("Income", credit=300, project="P1", cost_center="CC1"), gl("Expense", debit=120, project="P1", cost_center="CC2"), gl("Expense", debit=30, cost_center="CC2")]
		whole = R.totals(R.group_rows(entries, "Account"))
		for g in ("Project", "Cost Center", "Budget Head", "Branch"):
			self.assertEqual(R.totals(R.group_rows(entries, g)), whole)
		self.assertEqual(whole["profit"], 150.0)

	def test_margin_with_no_income(self):
		rows = R.group_rows([gl("Expense", debit=10, project="P")], "Project")
		self.assertEqual((rows[0]["profit"], rows[0]["margin"]), (-10.0, 0.0))

	def test_budget_figures(self):
		self.assertEqual(R.budget_figures(1000, 1200, 300, 500), {"available": 400.0, "revision_variance": 200.0, "percent_used": 66.67})
		self.assertEqual(R.budget_figures(0, 0, 0, 0)["percent_used"], 0.0)
