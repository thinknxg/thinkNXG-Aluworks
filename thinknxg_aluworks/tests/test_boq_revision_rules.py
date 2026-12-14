import unittest

from thinknxg_aluworks.boq import revision_rules as R


class TestBoqRevisionRules(unittest.TestCase):
	def test_workflow_path_and_roles(self):
		from thinknxg_aluworks.workflows import definitions as D

		T = "NXG BOQ Revision Request"
		self.assertEqual(D.next_state(T, "Draft", "Send for Approval"), "Pending Approval")
		self.assertEqual(D.next_state(T, "Pending Approval", "Approve"), "Applied")
		self.assertEqual(D.next_state(T, "Pending Approval", "Reject"), "Rejected")
		self.assertIsNone(D.next_state(T, "Applied", "Cancel"))
		self.assertIsNone(D.next_state(T, "Draft", "Approve"))
		self.assertIn("Management User", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertIn("Purchase Manager", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertNotIn("Project Manager", D.roles_for(T, "Pending Approval", "Approve"))
		self.assertIn("Project Manager", D.roles_for(T, "Draft", "Send for Approval"))
		self.assertNotIn("Sales User", D.roles_for(T, "Draft", "Send for Approval"))

	def test_classify_matches_on_the_row_name_not_the_position(self):
		base = {"boq_row": "a1", "old_qty": 5, "new_qty": 5, "old_rate": 10, "new_rate": 10}
		self.assertEqual(R.classify(base), "Unchanged")
		self.assertEqual(R.classify(dict(base, new_qty=6)), "Modified")
		self.assertEqual(R.classify(dict(base, new_rate=11)), "Modified")
		self.assertEqual(R.classify(dict(base, remove=1)), "Removed")
		self.assertEqual(R.classify(dict(base, boq_row=None)), "Added")

	def test_figures(self):
		f = R.row_figures({"boq_row": "a", "old_qty": 5, "new_qty": 8, "old_rate": 10, "new_rate": 12, "old_amount": 50, "change_type": "Modified"})
		self.assertEqual((f["new_amount"], f["qty_variance"], f["rate_variance"], f["amount_variance"]), (96.0, 3.0, 2.0, 46.0))
		g = R.row_figures({"boq_row": "a", "old_qty": 5, "new_qty": 5, "old_rate": 10, "new_rate": 10, "old_amount": 50, "change_type": "Removed"})
		self.assertEqual((g["new_amount"], g["amount_variance"], g["qty_variance"]), (0.0, -50.0, -5.0))

	def test_summary(self):
		rows = [
			{"change_type": "Modified", "old_amount": 50, "new_amount": 96},
			{"change_type": "Removed", "old_amount": 30, "new_amount": 0},
			{"change_type": "Added", "old_amount": 0, "new_amount": 20},
			{"change_type": "Unchanged", "old_amount": 100, "new_amount": 100},
		]
		s = R.summarise(rows)
		self.assertEqual((s["previous_total"], s["revised_total"], s["net_variation"]), (180.0, 216.0, 36.0))
		self.assertEqual((s["positive_variation"], s["negative_variation"]), (66.0, 30.0))
		self.assertEqual(s["variation_percent"], 20.0)
		self.assertEqual((s["added_count"], s["modified_count"], s["removed_count"], s["unchanged_count"]), (1, 1, 1, 1))
		self.assertEqual(R.summarise([])["variation_percent"], 0.0)

	def test_quantity_split_keeps_the_shortage_until_the_quantity_falls_below_it(self):
		self.assertEqual(R.split_quantity(10, 14), (10.0, 4.0, 14.0))
		self.assertEqual(R.split_quantity(10, 10), (10.0, 0.0, 10.0))
		self.assertEqual(R.split_quantity(10, 6), (6.0, 0.0, 6.0))
		self.assertEqual(R.split_quantity(10, 12.2, whole_uom=True), (10.0, 3.0, 13.0))
		self.assertEqual(R.split_quantity(0, 7.5), (0.0, 7.5, 7.5))

	def test_removal_is_refused_once_material_is_requested(self):
		self.assertTrue(R.removal_problem(2))
		self.assertFalse(R.removal_problem(0))
