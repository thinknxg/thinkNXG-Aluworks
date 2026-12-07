import frappe
from frappe.tests import IntegrationTestCase


class TestPhase6Install(IntegrationTestCase):
	def test_doctypes_report_and_print_format(self):
		for name in ("NXG Material Requirement", "NXG Requirement Line", "NXG Requirement Item", "NXG Stock Reservation"):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		self.assertTrue(frappe.db.exists("Report", "NXG Material Shortage"))
		self.assertTrue(frappe.db.exists("Print Format", "NXG Material Requirement"))

	def test_custom_field_on_material_request(self):
		self.assertTrue(frappe.db.exists("Custom Field", {"dt": "Material Request", "fieldname": "nxg_requirement"}))

	def test_settings(self):
		meta = frappe.get_meta("NXG Aluworks Settings")
		for field in ("default_source_warehouse", "procurement_lead_days"):
			self.assertTrue(meta.get_field(field), field)

	def test_hooks_registered(self):
		events = frappe.get_hooks("doc_events")
		self.assertIn("thinknxg_aluworks.procurement.service.sales_order_cancelled", events.get("Sales Order", {}).get("on_cancel", []))
		self.assertIn("thinknxg_aluworks.procurement.service.refresh_planned", frappe.get_hooks("scheduler_events").get("daily", []))

	def test_store_roles_can_plan_but_sales_executive_cannot(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Material Requirement").permissions if p.permlevel == 0}
		self.assertIn(("Store Manager", 1), perms)
		self.assertIn(("Purchase Manager", 1), perms)
		self.assertNotIn(("Sales Executive", 1), perms)
