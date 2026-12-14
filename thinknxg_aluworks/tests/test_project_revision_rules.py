import unittest

from thinknxg_aluworks.revision import rules as R


class TestRevisionRules(unittest.TestCase):
	def test_workflow_path_and_roles(self):
		from thinknxg_aluworks.workflows import definitions as D

		T = "NXG Project Revision"
		self.assertEqual(D.next_state(T, "Draft", "Send for Approval"), "Pending Approval")
		self.assertEqual(D.next_state(T, "Pending Approval", "Approve"), "Approved")
		self.assertEqual(D.next_state(T, "Pending Approval", "Reject"), "Rejected")
		self.assertEqual(D.next_state(T, "Rejected", "Reopen"), "Draft")
		self.assertEqual(D.next_state(T, "Approved", "Close"), "Closed")
		self.assertIsNone(D.next_state(T, "Draft", "Approve"))
		self.assertIsNone(D.next_state(T, "Closed", "Cancel"))
		self.assertIsNone(D.next_state(T, "Cancelled", "Reopen"))
		self.assertIn("Management User", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertNotIn("Project Manager", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertIn("Project Manager", D.roles_for(T, "Draft", "Send for Approval"))
		self.assertNotIn("Sales User", D.roles_for(T, "Draft", "Send for Approval"))

	def test_numbering(self):
		self.assertEqual(R.next_number([]), 1)
		self.assertEqual(R.next_number([1, 2, 3]), 4)
		self.assertEqual(R.next_number([1, 3]), 4)  # a gap is never refilled
		self.assertEqual(R.next_number([None, 2]), 3)

	def test_current_revision_is_the_highest_approved(self):
		rows = [{"name": "A", "revision_no": 1, "status": "Approved"}, {"name": "B", "revision_no": 2, "status": "Approved"},
				{"name": "C", "revision_no": 3, "status": "Draft"}, {"name": "D", "revision_no": 4, "status": "Cancelled"}]
		self.assertEqual(R.current_revision(rows), "B")
		self.assertIsNone(R.current_revision([rows[2], rows[3]]))
		self.assertEqual(R.current_revision(rows[:1] + [dict(rows[1], status="Closed")]), "A")

	def test_posting_rules(self):
		self.assertEqual(R.posting_problem("Approved", "Purchase Order", "P1", "P1"), "")
		self.assertEqual(R.posting_problem("Approved", "Purchase Order", "P1", "P2"), "project")
		self.assertEqual(R.posting_problem("Draft", "Purchase Order", "P1", "P1"), "status")
		self.assertEqual(R.posting_problem("Closed", "Purchase Order", "P1", "P1"), "status")
		self.assertEqual(R.posting_problem("Closed", "Journal Entry", "P1", "P1"), "")
		self.assertEqual(R.posting_problem("Approved", "Purchase Order", "P1", None), "")
