import frappe
from frappe.tests import IntegrationTestCase


class TestPhase7Install(IntegrationTestCase):
	def test_doctypes_report_and_print_format(self):
		for name in (
			"NXG Production Order", "NXG Production Opening", "NXG Cutting Plan", "NXG Cutting Summary", "NXG Cutting Bar",
			"NXG Cutting Piece", "NXG Glass Sheet", "NXG Glass Piece", "NXG Offcut",
		):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		self.assertTrue(frappe.db.exists("Report", "NXG Production Progress"))
		self.assertTrue(frappe.db.exists("Print Format", "NXG Cutting Plan"))

	def test_settings_and_glass_fields(self):
		settings = frappe.get_meta("NXG Aluworks Settings")
		for field in ("use_offcuts", "glass_sheet_width_mm", "glass_sheet_height_mm", "glass_edge_trim_mm", "glass_cut_gap_mm", "glass_allow_rotation"):
			self.assertTrue(settings.get_field(field), field)
		glass = frappe.get_meta("NXG Glass Specification")
		for field in ("sheet_width_mm", "sheet_height_mm"):
			self.assertTrue(glass.get_field(field), field)

	def test_custom_field_on_stock_entry(self):
		self.assertTrue(frappe.db.exists("Custom Field", {"dt": "Stock Entry", "fieldname": "nxg_production_order"}))

	def test_hooks_registered(self):
		events = frappe.get_hooks("doc_events")
		self.assertIn("thinknxg_aluworks.production.service.sales_order_cancelled", events.get("Sales Order", {}).get("on_cancel", []))
		self.assertIn("thinknxg_aluworks.production.service.stock_entry_submitted", events.get("Stock Entry", {}).get("on_submit", []))
		self.assertIn("thinknxg_aluworks.production.service.stock_entry_cancelled", events.get("Stock Entry", {}).get("on_cancel", []))

	def test_planner_edits_and_machine_operator_only_reads(self):
		perms = {(p.role, p.write) for p in frappe.get_meta("NXG Production Order").permissions if p.permlevel == 0}
		self.assertIn(("Production Planner", 1), perms)
		self.assertIn(("Production Supervisor", 1), perms)
		self.assertNotIn(("Machine Operator", 1), perms)
		self.assertIn(("Machine Operator", 0), perms)

	def test_reservation_can_be_consumed(self):
		options = frappe.get_meta("NXG Stock Reservation").get_field("status").options.split("\n")
		self.assertIn("Consumed", options)
