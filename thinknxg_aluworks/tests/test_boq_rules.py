import unittest

from thinknxg_aluworks.boq import rules as R


class TestQuantities(unittest.TestCase):
	def test_fetchable_is_shortage_less_requested(self):
		self.assertEqual(R.fetchable(10, 4), 6)
		self.assertEqual(R.fetchable(10, 10), 0)
		self.assertEqual(R.fetchable(3, 8), 0)
		self.assertEqual(R.fetchable(None, None), 0)

	def test_row_quantity_adds_the_extra(self):
		self.assertEqual(R.row_qty(6, 1.5), 7.5)
		self.assertEqual(R.row_qty(0, 4), 4)

	def test_whole_units_round_up(self):
		self.assertEqual(R.whole(2.2, True), 3)
		self.assertEqual(R.whole(2.0, True), 2)
		self.assertEqual(R.whole(2.2346, False), 2.235)

	def test_amount(self):
		self.assertEqual(R.row_amount(7.5, 12.34), 92.55)
		self.assertEqual(R.row_amount(7, None), 0)


class TestSourceType(unittest.TestCase):
	def test_types(self):
		self.assertEqual(R.source_type(5, 0, True), "Material Requirement")
		self.assertEqual(R.source_type(5, 2, True), "Mixed")
		self.assertEqual(R.source_type(0, 2, False), "Manual Addition")
		self.assertEqual(R.source_type(0, 2, True), "Manual Addition")


class TestRates(unittest.TestCase):
	def test_order_of_sources(self):
		self.assertEqual(R.pick_rate({"Valuation Rate": 5, "Item Price": 7}), (5.0, "Valuation Rate"))
		self.assertEqual(R.pick_rate({"Last Purchase Rate": 9, "Valuation Rate": 5}), (9.0, "Last Purchase Rate"))
		self.assertEqual(R.pick_rate({"Cost Sheet": 3}), (3.0, "Cost Sheet"))
		self.assertEqual(R.pick_rate({}), (0.0, ""))
		self.assertEqual(R.pick_rate({"Last Purchase Rate": 0, "Item Price": 2}), (2.0, "Item Price"))

	def test_typed_rate_is_kept_and_marked_manual(self):
		looked = (9.0, "Last Purchase Rate")
		self.assertEqual(R.row_rate(0, "", None, None, looked), looked)
		self.assertEqual(R.row_rate(4, "", None, None, looked), (4.0, "Manual"))
		self.assertEqual(R.row_rate(4, "Manual", 4, "Manual", looked), (4.0, "Manual"))
		self.assertEqual(R.row_rate(9, "Last Purchase Rate", 9, "Last Purchase Rate", looked), (9.0, "Last Purchase Rate"))
		self.assertEqual(R.row_rate(6, "Last Purchase Rate", 9, "Last Purchase Rate", looked), (6.0, "Manual"))


class TestTotals(unittest.TestCase):
	def test_totals_and_unpriced(self):
		rows = [{"boq_qty": 2, "amount": 20, "rate": 10}, {"boq_qty": 3, "amount": 0, "rate": 0}, {"boq_qty": 0, "amount": 0, "rate": 0}]
		t = R.totals(rows)
		self.assertEqual(t, {"total_items": 3, "total_qty": 5.0, "total_amount": 20.0, "unpriced_items": 1})


class TestRefreshDiff(unittest.TestCase):
	def test_new_changed_removed(self):
		sources = {("R", "a"): 5, ("R", "b"): 3, ("R", "c"): 2}
		latest = {("R", "a"): 5, ("R", "b"): 1, ("R", "c"): 0, ("R", "d"): 4, ("R", "e"): 0}
		got = {d["key"]: d for d in R.refresh_diff(sources, latest)}
		self.assertNotIn(("R", "a"), got)
		self.assertEqual(got[("R", "b")], {"key": ("R", "b"), "status": "changed", "old": 3.0, "new": 1.0})
		self.assertEqual(got[("R", "c")]["status"], "removed")
		self.assertEqual(got[("R", "d")]["status"], "new")
		self.assertNotIn(("R", "e"), got)

	def test_a_row_that_vanished_is_removed(self):
		got = R.refresh_diff({("R", "x"): 2}, {})
		self.assertEqual(got[0]["status"], "removed")


class TestWorkflow(unittest.TestCase):
	def test_transitions(self):
		self.assertEqual(R.next_status("Draft", "submit_review"), "Pending Review")
		self.assertEqual(R.next_status("Pending Approval", "approve"), "Approved")
		self.assertIsNone(R.next_status("Draft", "approve"))
		self.assertIsNone(R.next_status("Approved", "reject"))
		self.assertEqual(R.next_status("Approved", "revise"), "Draft")
		self.assertIsNone(R.next_status("Material Request Created", "cancel"))

	def test_roles(self):
		self.assertTrue(R.may("submit_review", ["Design Engineer"]))
		self.assertFalse(R.may("send_approval", ["Design Engineer"]))
		self.assertTrue(R.may("send_approval", ["Project Manager"]))
		self.assertFalse(R.may("approve", ["Project Manager"], 100, 1000))
		self.assertTrue(R.may("approve", ["Management User"], 10 ** 9, 0))
		self.assertTrue(R.may("create_mr", ["Purchase Manager"]))
		self.assertFalse(R.may("create_mr", ["Design Engineer"]))
		self.assertTrue(R.may("approve", ["System Manager"], 10 ** 9))

	def test_purchase_manager_limit(self):
		self.assertTrue(R.may("approve", ["Purchase Manager"], 900, 1000))
		self.assertTrue(R.may("approve", ["Purchase Manager"], 1000, 1000))
		self.assertFalse(R.may("approve", ["Purchase Manager"], 1000.01, 1000))
		self.assertFalse(R.may("approve", ["Purchase Manager"], 1, 0))


class TestProcurement(unittest.TestCase):
	def test_to_request_counts_live_requests_only(self):
		self.assertEqual(R.to_request(10, 4), 6)
		self.assertEqual(R.to_request(10, 0), 10)
		self.assertEqual(R.to_request(10, 12), 0)

	def test_row_status(self):
		self.assertEqual(R.procurement_status(10, 0, 0, 0), "Not Requested")
		self.assertEqual(R.procurement_status(10, 10, 0, 0), "Requested")
		self.assertEqual(R.procurement_status(10, 10, 10, 0), "Ordered")
		self.assertEqual(R.procurement_status(10, 10, 10, 4), "Partially Received")
		self.assertEqual(R.procurement_status(10, 10, 10, 10), "Received")

	def test_a_rounding_difference_on_the_order_does_not_stop_completion(self):
		self.assertEqual(R.procurement_status(3.625, 3.625, 3.62, 3.62), "Received")
		self.assertEqual(R.boq_status("Partially Procured", [{"boq_qty": 3.625, "requested_qty": 3.625, "received_qty": 3.62}]), "Completed")
		self.assertEqual(R.procurement_status(3.625, 3.625, 3.6, 3.6), "Partially Received")

	def test_boq_status_follows_the_rows(self):
		rows = [{"boq_qty": 10, "requested_qty": 0, "received_qty": 0}]
		self.assertEqual(R.boq_status("Approved", rows), "Approved")
		rows[0]["requested_qty"] = 10
		self.assertEqual(R.boq_status("Approved", rows), "Material Request Created")
		rows[0]["received_qty"] = 3
		self.assertEqual(R.boq_status("Material Request Created", rows), "Partially Procured")
		rows[0]["received_qty"] = 10
		self.assertEqual(R.boq_status("Partially Procured", rows), "Completed")
		rows[0]["received_qty"] = 0
		rows[0]["requested_qty"] = 0
		self.assertEqual(R.boq_status("Material Request Created", rows), "Approved")

	def test_workflow_states_are_not_touched_by_procurement(self):
		rows = [{"boq_qty": 10, "requested_qty": 10, "received_qty": 10}]
		for status in ("Draft", "Pending Review", "Rejected", "Cancelled"):
			self.assertEqual(R.boq_status(status, rows), status)
