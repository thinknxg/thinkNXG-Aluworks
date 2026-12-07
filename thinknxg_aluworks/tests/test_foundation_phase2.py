import frappe
from frappe.tests import IntegrationTestCase


class TestPhase2Install(IntegrationTestCase):
	def test_doctypes_and_reports_present(self):
		for name in ("NXG Enquiry", "NXG Enquiry Item", "NXG Enquiry Follow Up", "NXG Site Survey", "NXG Site Measurement", "NXG Project Opening"):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		for name in ("NXG Enquiry Conversion", "NXG Opening Schedule"):
			self.assertTrue(frappe.db.exists("Report", name), name)
		self.assertTrue(frappe.db.exists("Print Format", "NXG Measurement Sheet"))

	def test_cost_fields_not_on_phase2_doctypes(self):
		for dt in ("NXG Enquiry", "NXG Site Survey", "NXG Project Opening"):
			self.assertFalse([f for f in frappe.get_meta(dt).fields if f.permlevel])

	def test_enquiry_conversion_report_runs(self):
		from thinknxg_aluworks.aluworks_crm.report.nxg_enquiry_conversion.nxg_enquiry_conversion import execute

		columns, data, _note = execute({"group_by": "Month"})
		self.assertTrue(columns)
		self.assertIsInstance(data, list)
