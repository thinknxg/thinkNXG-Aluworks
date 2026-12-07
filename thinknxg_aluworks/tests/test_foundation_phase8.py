import frappe
from frappe.tests import IntegrationTestCase


class TestPhase8Install(IntegrationTestCase):
	def test_doctypes_reports_and_prints(self):
		for name in ("NXG QC Template", "NXG QC Check", "NXG QC Inspection", "NXG QC Result Line", "NXG Dispatch Note", "NXG Dispatch Line",
					 "NXG Installation Job", "NXG Installation Opening", "NXG Installation Crew", "NXG Snag"):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		for name in ("NXG Dispatch Status", "NXG Open Snags"):
			self.assertTrue(frappe.db.exists("Report", name), name)
		for name in ("NXG Dispatch Note", "NXG Handover Certificate", "NXG QC Inspection"):
			self.assertTrue(frappe.db.exists("Print Format", name), name)

	def test_settings_fields(self):
		meta = frappe.get_meta("NXG Aluworks Settings")
		for f in ("require_fabrication_qc", "require_final_qc"):
			self.assertTrue(meta.get_field(f), f)

	def test_inspector_edits_and_others_only_read(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG QC Inspection").permissions if p.permlevel == 0}
		self.assertIn(("Quality Inspector", 1), perms)
		self.assertNotIn(("Machine Operator", 1), perms)
		self.assertIn(("Machine Operator", 0), perms)

	def test_dispatch_roles(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Dispatch Note").permissions if p.permlevel == 0}
		self.assertIn(("Store Manager", 1), perms)
		self.assertNotIn(("Quality Inspector", 1), perms)

	def test_installation_roles(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Installation Job").permissions if p.permlevel == 0}
		self.assertIn(("Installation Supervisor", 1), perms)
