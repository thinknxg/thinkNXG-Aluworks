import frappe
from frappe.tests import IntegrationTestCase


class TestPhase3Install(IntegrationTestCase):
	def test_doctypes_report_and_print_format(self):
		for name in (
			"NXG Layout Template", "NXG Layout Panel", "NXG Calculation Rule", "NXG Calculation Rule Line", "NXG Calculation Rule Constant",
			"NXG Product Configuration", "NXG Configuration Division", "NXG Configuration Component",
		):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		self.assertTrue(frappe.db.exists("Report", "NXG Opening Configuration Status"))
		self.assertTrue(frappe.db.exists("Print Format", "NXG Configuration Sheet"))

	def test_seeded_layouts(self):
		for name in ("1 Panel Fixed", "2 Panel Sliding", "2 Panel Casement", "Single Door Leaf Right"):
			self.assertTrue(frappe.db.exists("NXG Layout Template", name), name)

	def test_opening_links_to_configuration(self):
		self.assertEqual(frappe.get_meta("NXG Project Opening").get_field("active_configuration").options, "NXG Product Configuration")

	def test_status_report_runs(self):
		from thinknxg_aluworks.aluworks_configurator.report.nxg_opening_configuration_status.nxg_opening_configuration_status import execute

		out = execute({"enquiry": "NONE"})
		self.assertTrue(out[0])
