import unittest

from thinknxg_aluworks.delivery import rules as R


def line(o, q, ref=None):
	return {"project_opening": o, "opening_ref": ref or o, "quantity": q}


class TestRemaining(unittest.TestCase):
	def test_subtracts_what_went(self):
		self.assertEqual(R.remaining({"A": 5, "B": 2}, {"A": 3}), {"A": 2, "B": 2})

	def test_never_negative(self):
		self.assertEqual(R.remaining({"A": 1}, {"A": 4}), {"A": 0})


class TestDispatchProblems(unittest.TestCase):
	ordered = {"A": 4, "B": 2}

	def check(self, lines, sent=None, stages=None, qc=None, require=True, final=True):
		return R.dispatch_problems(lines, self.ordered, sent or {}, stages if stages is not None else {"A": "Ready", "B": "Ready"}, qc if qc is not None else {"A": "Passed", "B": "Passed"}, require, final)

	def test_a_clean_load_has_no_problems(self):
		self.assertEqual(self.check([line("A", 4), line("B", 1)]), [])

	def test_partial_delivery_is_allowed(self):
		self.assertEqual(self.check([line("A", 2)]), [])

	def test_cannot_exceed_what_is_left(self):
		p = self.check([line("A", 3)], sent={"A": 2})
		self.assertEqual(len(p), 1)
		self.assertIn("only 2 left", p[0])

	def test_zero_quantity(self):
		self.assertTrue(any("more than 0" in p for p in self.check([line("A", 0)])))

	def test_unknown_opening(self):
		self.assertTrue(any("not an opening" in p for p in self.check([line("Z", 1)])))

	def test_duplicate_opening(self):
		self.assertTrue(any("twice" in p for p in self.check([line("A", 1), line("A", 1)])))

	def test_not_ready_is_refused(self):
		p = self.check([line("A", 1)], stages={"A": "Glazing"})
		self.assertTrue(any("not Ready" in x for x in p))

	def test_failed_or_missing_qc_is_refused_when_required(self):
		self.assertTrue(any("final inspection" in x for x in self.check([line("A", 1)], qc={"A": "Failed"})))
		self.assertTrue(any("final inspection" in x for x in self.check([line("A", 1)], qc={})))

	def test_qc_is_not_needed_when_the_setting_is_off(self):
		self.assertEqual(self.check([line("A", 1)], qc={}, require=False), [])

	def test_draft_check_skips_stage_and_qc(self):
		self.assertEqual(self.check([line("A", 1)], stages={}, qc={}, final=False), [])

	def test_empty_note(self):
		self.assertEqual(self.check([]), ["Load at least one opening"])

	def test_fully_sent_opening_cannot_go_again(self):
		self.assertTrue(any("only 0 left" in p for p in self.check([line("B", 1)], sent={"B": 2})))


class TestInstallProblems(unittest.TestCase):
	ordered = {"A": 2, "B": 1}

	def check(self, ops, delivered, busy=None):
		return R.install_problems(ops, self.ordered, delivered, busy or {})

	def test_fully_delivered_is_fine(self):
		self.assertEqual(self.check([line("A", 2)], {"A": 2}), [])

	def test_part_delivered_is_refused(self):
		p = self.check([line("A", 2)], {"A": 1})
		self.assertIn("1 of 2", p[0])

	def test_never_delivered_is_refused(self):
		self.assertEqual(len(self.check([line("B", 1)], {})), 1)

	def test_busy_opening_is_refused_with_the_job_name(self):
		p = self.check([line("A", 2)], {"A": 2}, busy={"A": "INS-00001"})
		self.assertIn("INS-00001", p[0])

	def test_duplicate_and_unknown(self):
		self.assertTrue(any("twice" in p for p in self.check([line("A", 2), line("A", 2)], {"A": 2})))
		self.assertTrue(any("not an opening" in p for p in self.check([line("Z", 1)], {})))

	def test_empty_job(self):
		self.assertEqual(self.check([], {}), ["Add at least one opening"])


class TestProgress(unittest.TestCase):
	def o(self, q, s):
		return {"quantity": q, "status": s}

	def test_weighted_by_quantity(self):
		self.assertEqual(R.install_progress([self.o(1, "Installed"), self.o(3, "Pending")]), 25.0)

	def test_in_progress_counts_half(self):
		self.assertEqual(R.install_progress([self.o(2, "In Progress")]), 50.0)

	def test_all_installed(self):
		self.assertEqual(R.install_progress([self.o(2, "Installed"), self.o(1, "Installed")]), 100.0)

	def test_empty_or_zero_quantity(self):
		self.assertEqual(R.install_progress([]), 0.0)
		self.assertEqual(R.install_progress([self.o(0, "Installed")]), 0.0)


class TestJobStatus(unittest.TestCase):
	def s(self, *states):
		return [{"status": x} for x in states]

	def test_all_pending_is_scheduled(self):
		self.assertEqual(R.job_status("Scheduled", self.s("Pending", "Pending"), 0), "Scheduled")

	def test_any_started_is_in_progress(self):
		self.assertEqual(R.job_status("Scheduled", self.s("Installed", "Pending"), 0), "In Progress")
		self.assertEqual(R.job_status("Scheduled", self.s("In Progress"), 0), "In Progress")

	def test_all_installed_with_open_snags_is_snagging(self):
		self.assertEqual(R.job_status("In Progress", self.s("Installed"), 2), "Snagging")

	def test_all_installed_clean_is_handover_pending(self):
		self.assertEqual(R.job_status("Snagging", self.s("Installed", "Installed"), 0), "Handover Pending")

	def test_completed_and_cancelled_are_sticky(self):
		self.assertEqual(R.job_status("Completed", self.s("Pending"), 3), "Completed")
		self.assertEqual(R.job_status("Cancelled", self.s("Installed"), 0), "Cancelled")

	def test_moving_an_opening_back_leaves_handover_pending(self):
		self.assertEqual(R.job_status("Handover Pending", self.s("Installed", "In Progress"), 0), "In Progress")


class TestHandover(unittest.TestCase):
	def test_needs_everything_installed(self):
		self.assertIsNotNone(R.handover_problem([{"status": "Installed"}, {"status": "Pending"}], 0))
		self.assertIsNotNone(R.handover_problem([], 0))

	def test_needs_no_open_snags(self):
		self.assertIn("2 snag", R.handover_problem([{"status": "Installed"}], 2))

	def test_clean_job_can_be_handed_over(self):
		self.assertIsNone(R.handover_problem([{"status": "Installed"}], 0))


class TestSnagSteps(unittest.TestCase):
	def test_allowed(self):
		for a, b in (("Open", "Fixed"), ("Fixed", "Closed"), ("Fixed", "Open"), ("Open", "Closed")):
			self.assertIsNone(R.snag_step_problem(a, b), (a, b))

	def test_closed_is_final(self):
		self.assertIsNotNone(R.snag_step_problem("Closed", "Open"))
		self.assertIsNotNone(R.snag_step_problem("Closed", "Fixed"))

	def test_same_state_is_refused(self):
		self.assertIsNotNone(R.snag_step_problem("Open", "Open"))
