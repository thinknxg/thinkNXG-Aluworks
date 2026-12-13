import unittest

from thinknxg_aluworks.boq import reconcile_rules as R


class TestReconcileRules(unittest.TestCase):
	def test_an_increase_is_to_be_requested_only_for_the_difference(self):
		f = R.reconcile(14, 10, 10, 4, 2, rate=5)
		self.assertEqual((f["to_request"], f["over_requested"], f["status"]), (4.0, 0.0, R.ADDITIONAL))
		self.assertEqual((f["open_order"], f["remaining_to_receive"], f["in_stock_unused"]), (6.0, 10.0, 2.0))

	def test_a_reduction_below_the_request_is_over_requested_with_its_value(self):
		f = R.reconcile(6, 10, 0, 0, 0, rate=5)
		self.assertEqual((f["over_requested"], f["value_at_risk"], f["status"]), (4.0, 20.0, R.OVER_REQUESTED))

	def test_a_reduction_below_the_order_is_over_ordered(self):
		f = R.reconcile(6, 10, 10, 0, 0, rate=5)
		self.assertEqual((f["over_ordered"], f["status"]), (4.0, R.OVER_ORDERED))

	def test_a_reduction_below_what_arrived_is_surplus_stock(self):
		f = R.reconcile(6, 10, 10, 10, 3, rate=5)
		self.assertEqual((f["surplus_received"], f["in_stock_unused"], f["value_at_risk"], f["status"]), (4.0, 7.0, 20.0, R.SURPLUS))

	def test_a_matching_row_is_covered_and_rounding_does_not_raise_a_flag(self):
		self.assertEqual(R.reconcile(10, 10, 10, 10, 10)["status"], R.COVERED)
		self.assertEqual(R.reconcile(3.625, 3.62, 3.62, 3.62, 0)["status"], R.COVERED)

	def test_a_removed_row_with_no_procurement_is_removed(self):
		self.assertEqual(R.reconcile(0, 0, 0, 0, 0)["status"], R.REMOVED)

	def test_most_serious_status_wins(self):
		self.assertEqual(R.reconcile(2, 10, 10, 10, 0)["status"], R.SURPLUS)

	def test_revision_change_and_totals(self):
		self.assertEqual(R.revision_change([4, -1.5]), 2.5)
		rows = [R.reconcile(6, 10, 0, 0, 0, 5), R.reconcile(10, 10, 10, 10, 0, 5), R.reconcile(14, 10, 0, 0, 0, 5)]
		t = R.totals(rows)
		self.assertEqual((t["value_at_risk"], t["exceptions"]), (20.0, 2))
