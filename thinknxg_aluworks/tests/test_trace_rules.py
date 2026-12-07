import unittest

from thinknxg_aluworks.traceability import rules as R


def facts(**kw):
	base = {"enquiry": "ENQ-1", "enquiry_status": "Won", "configuration": "CFG-1", "configuration_status": "Approved", "quotation": "QTN-1", "quotation_status": "Accepted",
			"sales_order": "SO-1", "production_order": "PRD-1", "stage": "Ready", "fabrication_qc": "Passed", "final_qc": "Passed", "ordered": 2, "dispatched": 2, "delivered": 2,
			"install_status": "Installed", "install_job": "INS-1", "warranty": "WTY-1", "warranty_status": "Active"}
	base.update(kw)
	return base


def state(f, key):
	return R.step_states(f)[key][0]


class TestSteps(unittest.TestCase):
	def test_the_ten_steps_in_order(self):
		self.assertEqual([k for k, _ in R.STEPS], ["enquiry", "configuration", "quotation", "order", "production", "fabrication_qc", "final_qc", "dispatch", "installation", "warranty"])

	def test_a_finished_opening_is_all_done(self):
		steps = R.build_steps(facts())
		self.assertTrue(all(s["state"] == "Done" for s in steps))
		self.assertEqual(R.waiting_at(steps), "Complete")
		self.assertEqual(R.progress_percent(steps), 100.0)

	def test_a_new_opening_only_has_its_enquiry(self):
		steps = R.build_steps({"enquiry": "ENQ-1", "enquiry_status": "Open"})
		self.assertEqual([s["state"] for s in steps], ["Done"] + ["Pending"] * 9)
		self.assertEqual(R.waiting_at(steps), "Configuration")
		self.assertEqual(R.progress_percent(steps), 10.0)

	def test_empty_facts_are_all_pending(self):
		self.assertEqual(R.waiting_at(R.build_steps({})), "Enquiry")


class TestEachStep(unittest.TestCase):
	def test_configuration(self):
		self.assertEqual(state(facts(configuration_status="Draft"), "configuration"), "Active")
		self.assertEqual(state(facts(configuration=None, configuration_status=None), "configuration"), "Pending")

	def test_quotation(self):
		self.assertEqual(state(facts(quotation_status="Issued"), "quotation"), "Active")
		self.assertEqual(state(facts(quotation_status="Rejected"), "quotation"), "Failed")
		self.assertEqual(state(facts(quotation_status="Expired"), "quotation"), "Failed")
		self.assertEqual(state(facts(quotation=None, quotation_status=None), "quotation"), "Pending")

	def test_order(self):
		self.assertEqual(state(facts(sales_order=None), "order"), "Pending")

	def test_production(self):
		self.assertEqual(state(facts(stage="Cutting"), "production"), ("Active"))
		self.assertEqual(R.step_states(facts(stage="Cutting"))["production"][1], "Cutting")
		self.assertEqual(state(facts(production_order=None, stage=None), "production"), "Pending")

	def test_quality(self):
		self.assertEqual(state(facts(fabrication_qc="Failed"), "fabrication_qc"), "Failed")
		self.assertEqual(state(facts(final_qc=None), "final_qc"), "Pending")

	def test_dispatch(self):
		self.assertEqual(state(facts(delivered=1, dispatched=2), "dispatch"), "Active")
		self.assertEqual(state(facts(delivered=0, dispatched=0), "dispatch"), "Pending")
		self.assertEqual(state(facts(ordered=0, delivered=0, dispatched=0), "dispatch"), "Pending")

	def test_delivery_detail(self):
		self.assertEqual(R.step_states(facts(delivered=1, dispatched=2))["dispatch"][1], "1 delivered, 2 sent of 2")

	def test_installation(self):
		self.assertEqual(state(facts(install_status="In Progress"), "installation"), "Active")
		self.assertEqual(state(facts(install_status=None), "installation"), "Pending")

	def test_warranty(self):
		self.assertEqual(state(facts(warranty_status="Expired"), "warranty"), "Done")
		self.assertEqual(state(facts(warranty_status="Void"), "warranty"), "Failed")
		self.assertEqual(state(facts(warranty=None, warranty_status=None), "warranty"), "Pending")


class TestWaitingAt(unittest.TestCase):
	def test_first_unfinished_step(self):
		self.assertEqual(R.waiting_at(R.build_steps(facts(stage="Glazing", fabrication_qc=None, final_qc=None, install_status=None, delivered=0, dispatched=0, warranty=None, warranty_status=None))), "Production")

	def test_a_failure_is_named(self):
		self.assertEqual(R.waiting_at(R.build_steps(facts(final_qc="Failed"))), "Final inspection (failed)")

	def test_references_follow_the_steps(self):
		steps = {s["key"]: s for s in R.build_steps(facts(fabrication_qc_ref="QCI-1"))}
		self.assertEqual((steps["order"]["doctype"], steps["order"]["name"]), ("Sales Order", "SO-1"))
		self.assertEqual(steps["fabrication_qc"]["name"], "QCI-1")
		self.assertIsNone(steps["final_qc"]["doctype"])
