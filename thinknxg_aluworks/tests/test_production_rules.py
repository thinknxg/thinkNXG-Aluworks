import unittest

from thinknxg_aluworks.production import rules as R


def rows(*pairs):
	return [{"quantity": q, "stage": s} for q, s in pairs]


class TestProgress(unittest.TestCase):
	def test_weighted_by_quantity(self):
		self.assertEqual(R.progress_percent(rows((2, "Ready"), (2, "Pending"))), 50.0)
		self.assertEqual(R.progress_percent(rows((1, "Cutting"), (3, "Glazing"))), 62.5)

	def test_nothing_started_and_nothing_to_do(self):
		self.assertEqual(R.progress_percent(rows((2, "Pending"))), 0.0)
		self.assertEqual(R.progress_percent([]), 0.0)
		self.assertEqual(R.progress_percent(rows((0, "Ready"))), 0.0)

	def test_unknown_stage_counts_as_not_started(self):
		self.assertEqual(R.progress_percent(rows((1, "Whatever"))), 0.0)


class TestStatus(unittest.TestCase):
	def test_released_order_follows_its_openings(self):
		self.assertEqual(R.status_for("Released", rows((1, "Pending"), (1, "Pending"))), "Released")
		self.assertEqual(R.status_for("Released", rows((1, "Cutting"), (1, "Pending"))), "In Progress")
		self.assertEqual(R.status_for("In Progress", rows((1, "Ready"), (1, "Ready"))), "Completed")

	def test_completed_order_reopens_when_an_opening_moves_back(self):
		self.assertEqual(R.status_for("Completed", rows((1, "Ready"), (1, "Glazing"))), "In Progress")
		self.assertEqual(R.status_for("In Progress", rows((1, "Pending"), (1, "Pending"))), "Released")

	def test_other_statuses_are_left_alone(self):
		for s in ("Draft", "Planned", "Cancelled"):
			self.assertEqual(R.status_for(s, rows((1, "Ready"))), s)


class TestStageMoves(unittest.TestCase):
	def test_operator_moves_one_step_forward(self):
		self.assertIsNone(R.stage_change_problem("Pending", "Cutting", False))
		self.assertIsNone(R.stage_change_problem("Glazing", "Ready", False))

	def test_operator_cannot_skip_or_go_back(self):
		self.assertIn("Cutting", R.stage_change_problem("Pending", "Fabrication", False))
		self.assertIsNotNone(R.stage_change_problem("Glazing", "Cutting", False))
		self.assertIsNotNone(R.stage_change_problem("Ready", "Pending", False))

	def test_supervisor_may_move_anywhere(self):
		self.assertIsNone(R.stage_change_problem("Pending", "Glazing", True))
		self.assertIsNone(R.stage_change_problem("Ready", "Pending", True))

	def test_same_stage_and_unknown_stage_are_refused(self):
		self.assertIsNotNone(R.stage_change_problem("Cutting", "Cutting", True))
		self.assertIsNotNone(R.stage_change_problem("Cutting", "Painting", True))

	def test_started(self):
		self.assertFalse(R.started(rows((1, "Pending"))))
		self.assertTrue(R.started(rows((1, "Pending"), (1, "Cutting"))))
		self.assertFalse(R.started([]))


class TestNoDocumentLock(unittest.TestCase):
	def test_services_use_row_locks_not_document_locks(self):
		# Document.lock() makes the same document's save() raise "Document Queued", so the services lock the database row instead.
		import os

		root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
		for rel in ("production/service.py", "cutting/service.py", "procurement/service.py"):
			with open(os.path.join(root, rel), encoding="utf-8") as fh:
				self.assertNotIn(".lock()", fh.read(), rel)


class TestFinishedGoods(unittest.TestCase):
	def test_item_code_is_clean_and_stable(self):
		self.assertEqual(R.finished_item_code("SAL-ORD-2026-00012", "W 01/A"), "FG-SAL-ORD-2026-00012-W-01-A")
		self.assertEqual(R.finished_item_code("SO-1", "W1"), R.finished_item_code("SO-1", "W1"))
		self.assertLessEqual(len(R.finished_item_code("S" * 200, "W")), 140)

	def test_allocation_adds_up_exactly(self):
		for total, weights in [(100, [1, 1, 1]), (7.5, [3.2, 1.1, 9.9, 0.4]), (0.1, [1, 2, 3, 4, 5, 6, 7]), (123456.789, [2.5, 2.5, 5])]:
			parts = R.allocate(total, weights)
			self.assertAlmostEqual(sum(parts), total, places=6)
			self.assertEqual(len(parts), len(weights))

	def test_allocation_follows_the_weights(self):
		self.assertEqual(R.allocate(100, [1, 3]), [25.0, 75.0])
		self.assertEqual(R.allocate(10, [0, 0]), [5.0, 5.0])
		self.assertEqual(R.allocate(10, []), [])

	def test_materials_are_split_per_opening_without_zero_rows(self):
		shares = R.allocate_materials([("PRF", "Nos", 10), ("GLS", "Square Meter", 6.0), ("HW", "Nos", 1)], [1, 1, 2])
		self.assertEqual(len(shares), 3)
		for item, qty in (("PRF", 10), ("GLS", 6.0), ("HW", 1)):
			self.assertAlmostEqual(sum(q for s in shares for i, _u, q in s if i == item), qty, places=6)
		self.assertTrue(all(q > 0 for s in shares for _i, _u, q in s))
