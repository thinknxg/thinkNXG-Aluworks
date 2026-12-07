import frappe
from frappe.tests import IntegrationTestCase


class TestPhase9Install(IntegrationTestCase):
	def test_doctypes_reports_and_prints(self):
		for name in ("NXG Warranty Terms", "NXG Warranty", "NXG Service Request", "NXG Service Visit", "NXG Tax Profile", "NXG EInvoice Record"):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		for name in ("NXG Warranty Expiry", "NXG Service Requests", "NXG E-Invoice Status"):
			self.assertTrue(frappe.db.exists("Report", name), name)
		self.assertTrue(frappe.db.exists("Print Format", "NXG Warranty Certificate"))

	def test_settings_fields(self):
		meta = frappe.get_meta("NXG Aluworks Settings")
		for f in ("auto_issue_warranty", "service_item"):
			self.assertTrue(meta.get_field(f), f)

	def test_custom_field_on_sales_invoice(self):
		self.assertTrue(frappe.db.exists("Custom Field", {"dt": "Sales Invoice", "fieldname": "nxg_service_request"}))

	def test_hooks_registered(self):
		events = frappe.get_hooks("doc_events")
		self.assertIn("thinknxg_aluworks.einvoice.service.invoice_cancelled", events.get("Sales Invoice", {}).get("on_cancel", []))
		self.assertIn("thinknxg_aluworks.aftersales.service.expire_warranties", frappe.get_hooks("scheduler_events").get("daily", []))

	def test_accounts_manager_runs_the_tax_set_up(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Tax Profile").permissions if p.permlevel == 0}
		self.assertIn(("Accounts Manager", 1), perms)

	def test_service_engineer_edits_requests(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Service Request").permissions if p.permlevel == 0}
		self.assertIn(("Service Engineer", 1), perms)
