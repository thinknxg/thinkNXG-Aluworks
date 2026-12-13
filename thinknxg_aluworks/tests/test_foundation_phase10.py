import frappe
from frappe.tests import IntegrationTestCase


class TestPhase10Install(IntegrationTestCase):
	def test_dashboard_records_are_installed(self):
		for name in ("Open Enquiries", "Open Snags", "Active Warranties", "E-Invoices Not Ready"):
			self.assertTrue(frappe.db.exists("Number Card", name), name)
		for name in ("Enquiries by Status", "Production Orders by Status", "Enquiries Created per Month"):
			self.assertTrue(frappe.db.exists("Dashboard Chart", name), name)

	def test_workspace_shows_the_dashboard(self):
		ws = frappe.get_doc("Workspace", "thinkNXG Aluworks")
		self.assertEqual(len(ws.number_cards), 16)
		self.assertEqual(len(ws.charts), 10)

	def test_reports_exist(self):
		for name in ("NXG Opening Trace", "NXG Go-Live Check"):
			self.assertTrue(frappe.db.exists("Report", name), name)

	def test_every_number_card_filter_runs(self):
		import json as _json

		for name in frappe.get_all("Number Card", filters={"module": "Aluworks Foundation"}, pluck="name"):
			doc = frappe.get_doc("Number Card", name)
			if doc.type == "Report":
				self.assertTrue(frappe.db.exists("Report", doc.report_name), name)
				continue
			frappe.db.count(doc.document_type, [list(f) for f in _json.loads(doc.filters_json)])

	def test_go_live_check_runs_on_an_empty_site(self):
		from thinknxg_aluworks.golive import service

		out = service.run()
		self.assertIn("summary", out)
		self.assertGreater(len(out["results"]), 10)
