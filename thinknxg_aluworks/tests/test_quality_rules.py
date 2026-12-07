import unittest

from thinknxg_aluworks.quality import rules as R


def pf(desc="Clean", mandatory=1, result=""):
	return {"description": desc, "check_type": "Pass/Fail", "mandatory": mandatory, "result": result}


def ms(desc="Diagonal", target=2000, tol=2, measured=None, mandatory=1):
	return {"description": desc, "check_type": "Measurement", "target_value": target, "tolerance": tol, "measured_value": measured, "mandatory": mandatory}


class TestMeasurement(unittest.TestCase):
	def test_inside_tolerance_passes(self):
		self.assertEqual(R.measurement_result(2001.5, 2000, 2), "Pass")

	def test_exactly_on_the_tolerance_passes(self):
		self.assertEqual(R.measurement_result(2002, 2000, 2), "Pass")
		self.assertEqual(R.measurement_result(1998, 2000, 2), "Pass")

	def test_outside_tolerance_fails(self):
		self.assertEqual(R.measurement_result(2002.5, 2000, 2), "Fail")
		self.assertEqual(R.measurement_result(1997, 2000, 2), "Fail")

	def test_float_edge_does_not_flip(self):
		self.assertEqual(R.measurement_result(0.3, 0.1, 0.2), "Pass")

	def test_zero_tolerance_needs_the_exact_value(self):
		self.assertEqual(R.measurement_result(5, 5, 0), "Pass")
		self.assertEqual(R.measurement_result(5.01, 5, 0), "Fail")

	def test_bad_input_counts_as_zero(self):
		self.assertEqual(R.measurement_result("x", 0, 1), "Pass")


class TestMeasured(unittest.TestCase):
	def test_blank_is_not_measured(self):
		self.assertFalse(R.is_measured(ms(measured=None)))
		self.assertFalse(R.is_measured(ms(measured="")))

	def test_zero_is_not_measured_unless_target_is_zero(self):
		self.assertFalse(R.is_measured(ms(measured=0)))
		self.assertTrue(R.is_measured(ms(target=0, tol=1, measured=0)))

	def test_a_value_is_measured(self):
		self.assertTrue(R.is_measured(ms(measured=1999)))


class TestEvaluate(unittest.TestCase):
	def test_all_pass(self):
		v = R.evaluate([pf(result="Pass"), ms(measured=2001)])
		self.assertEqual(v["status"], "Passed")
		self.assertEqual(v["results"], ["Pass", "Pass"])

	def test_one_fail_fails_the_inspection(self):
		v = R.evaluate([pf(result="Pass"), pf("Glazing bead", result="Fail")])
		self.assertEqual((v["status"], v["failed"]), ("Failed", ["Glazing bead"]))

	def test_measurement_out_of_tolerance_fails(self):
		v = R.evaluate([ms(measured=2010)])
		self.assertEqual((v["status"], v["failed"]), ("Failed", ["Diagonal"]))

	def test_missing_mandatory_check_leaves_it_open(self):
		v = R.evaluate([pf(result="Pass"), pf("Hinges")])
		self.assertIsNone(v["status"])
		self.assertEqual(v["missing"], ["Hinges"])

	def test_optional_check_may_stay_blank(self):
		v = R.evaluate([pf(result="Pass"), pf("Label", mandatory=0)])
		self.assertEqual(v["status"], "Passed")

	def test_a_failure_wins_over_a_missing_check_only_once_complete(self):
		v = R.evaluate([pf("A", result="Fail"), pf("B")])
		self.assertIsNone(v["status"])

	def test_no_lines_is_open(self):
		self.assertIsNone(R.evaluate([])["status"])

	def test_unknown_result_text_is_open(self):
		self.assertEqual(R.line_result(pf(result="Maybe")), "")


class TestTemplates(unittest.TestCase):
	T = [
		{"name": "ALL-F", "stage": "Fabrication", "product_system": None},
		{"name": "SLIDE-F", "stage": "Fabrication", "product_system": "Slider"},
		{"name": "ALL-FINAL", "stage": "Final", "product_system": ""},
		{"name": "OLD", "stage": "Final", "product_system": "Slider", "disabled": 1},
	]

	def test_exact_system_wins(self):
		self.assertEqual(R.pick_template(self.T, "Fabrication", "Slider")["name"], "SLIDE-F")

	def test_falls_back_to_the_general_template(self):
		self.assertEqual(R.pick_template(self.T, "Fabrication", "Casement")["name"], "ALL-F")

	def test_disabled_template_is_ignored(self):
		self.assertEqual(R.pick_template(self.T, "Final", "Slider")["name"], "ALL-FINAL")

	def test_none_when_nothing_matches(self):
		self.assertIsNone(R.pick_template([], "Final", "Slider"))
		self.assertIsNone(R.pick_template(self.T[:2], "Final", None))

	def test_no_system_uses_the_general_template(self):
		self.assertEqual(R.pick_template(self.T, "Fabrication", None)["name"], "ALL-F")


class TestLatestStatus(unittest.TestCase):
	def i(self, status, when, opening="O1", stage="Final"):
		return {"project_opening": opening, "stage": stage, "status": status, "inspected_on": when}

	def test_the_latest_completed_one_counts(self):
		rows = [self.i("Failed", "2026-01-01 10:00"), self.i("Passed", "2026-01-02 10:00")]
		self.assertEqual(R.latest_status(rows, "O1", "Final"), "Passed")

	def test_a_later_failure_overrides_an_earlier_pass(self):
		rows = [self.i("Passed", "2026-01-01 10:00"), self.i("Failed", "2026-01-02 10:00")]
		self.assertEqual(R.latest_status(rows, "O1", "Final"), "Failed")

	def test_open_inspections_are_ignored(self):
		self.assertIsNone(R.latest_status([self.i("Open", "2026-01-01")], "O1", "Final"))

	def test_other_opening_or_stage_is_ignored(self):
		rows = [self.i("Passed", "2026-01-01", opening="O2"), self.i("Passed", "2026-01-01", stage="Fabrication")]
		self.assertIsNone(R.latest_status(rows, "O1", "Final"))


class TestStageProblem(unittest.TestCase):
	def test_fabrication_needs_fabrication_or_later(self):
		self.assertIsNotNone(R.stage_problem("Fabrication", "Cutting"))
		self.assertIsNone(R.stage_problem("Fabrication", "Fabrication"))
		self.assertIsNone(R.stage_problem("Fabrication", "Ready"))

	def test_final_needs_ready(self):
		self.assertIsNotNone(R.stage_problem("Final", "Glazing"))
		self.assertIsNone(R.stage_problem("Final", "Ready"))

	def test_unknown_stage(self):
		self.assertIsNotNone(R.stage_problem("Paint", "Ready"))
