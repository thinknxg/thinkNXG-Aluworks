import unittest

from thinknxg_aluworks.revision import rules as R


class TestRevisionRules(unittest.TestCase):
	def test_transitions(self):
		self.assertEqual(R.next_status("Draft", "submit_approval"), "Pending Approval")
		self.assertEqual(R.next_status("Pending Approval", "approve"), "Approved")
		self.assertEqual(R.next_status("Pending Approval", "reject"), "Rejected")
		self.assertEqual(R.next_status("Rejected", "reopen"), "Draft")
		self.assertEqual(R.next_status("Approved", "close"), "Closed")
		self.assertIsNone(R.next_status("Draft", "approve"))
		self.assertIsNone(R.next_status("Closed", "cancel"))
		self.assertIsNone(R.next_status("Cancelled", "reopen"))

	def test_roles(self):
		self.assertTrue(R.may("approve", ["Management User"]))
		self.assertFalse(R.may("approve", ["Project Manager"]))
		self.assertTrue(R.may("submit_approval", ["Project Manager"]))
		self.assertFalse(R.may("submit_approval", ["Sales User"]))
		self.assertTrue(R.may("approve", ["System Manager"]))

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
