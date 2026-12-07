import frappe
from frappe.tests import IntegrationTestCase


class TestPhase4Install(IntegrationTestCase):
	def test_doctypes_reports_and_print_formats(self):
		for name in (
			"NXG Cost Sheet", "NXG Cost Sheet Rate", "NXG Cost Sheet Finish Rate", "NXG Cost Sheet Process Rate",
			"NXG Estimate", "NXG Estimate Opening", "NXG Estimate Material",
		):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		for name in ("NXG Estimate Versions", "NXG Estimate Bill of Materials"):
			self.assertTrue(frappe.db.exists("Report", name), name)
		for name in ("NXG Estimate Sheet", "NXG BOQ"):
			self.assertTrue(frappe.db.exists("Print Format", name), name)

	def test_cost_sheet_is_submittable_estimate_is_not(self):
		self.assertTrue(frappe.get_meta("NXG Cost Sheet").is_submittable)
		self.assertFalse(frappe.get_meta("NXG Estimate").is_submittable)

	def test_enquiry_links_to_active_estimate(self):
		self.assertEqual(frappe.get_meta("NXG Enquiry").get_field("active_estimate").options, "NXG Estimate")

	def test_cost_rates_are_not_editable_by_costing_manager(self):
		perms = [p for p in frappe.get_meta("NXG Cost Sheet").permissions if p.role == "Costing Manager"]
		self.assertTrue(perms and not any(p.write for p in perms))
		writers = {p.role for p in frappe.get_meta("NXG Cost Sheet").permissions if p.write}
		self.assertEqual(writers, {"System Manager", "thinkNXG Administrator", "Purchase Manager"})

	def test_estimate_approvers_can_write(self):
		writers = {p.role for p in frappe.get_meta("NXG Estimate").permissions if p.write}
		self.assertTrue({"Estimation Engineer", "Costing Manager"} <= writers)
		self.assertNotIn("Sales Executive", writers)

	def test_sample_cost_sheet_present(self):
		from thinknxg_aluworks.setup.sample_data import load_sample_masters

		load_sample_masters()
		self.assertTrue(frappe.db.exists("NXG Cost Sheet", {"sheet_name": "SAMPLE Rates", "docstatus": 1}))
