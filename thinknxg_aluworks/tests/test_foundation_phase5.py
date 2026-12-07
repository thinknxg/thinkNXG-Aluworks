import frappe
from frappe.tests import IntegrationTestCase


class TestPhase5Install(IntegrationTestCase):
	def test_doctypes_report_and_print_format(self):
		for name in ("NXG Quotation", "NXG Quotation Item", "NXG Quotation Tax"):
			self.assertTrue(frappe.db.exists("DocType", name), name)
		self.assertTrue(frappe.db.exists("Report", "NXG Quotation Register"))
		self.assertTrue(frappe.db.exists("Print Format", "NXG Quotation"))

	def test_custom_fields_on_erpnext_documents(self):
		for dt, field in (("Quotation", "nxg_quotation"), ("Sales Order", "nxg_quotation"), ("Quotation Item", "nxg_project_opening"), ("Sales Order Item", "nxg_configuration")):
			self.assertTrue(frappe.db.exists("Custom Field", {"dt": dt, "fieldname": field}), f"{dt}.{field}")

	def test_limits_in_settings(self):
		meta = frappe.get_meta("NXG Aluworks Settings")
		for field in ("quotation_validity_days", "max_discount_percent", "min_margin_percent", "auto_create_prospects"):
			self.assertTrue(meta.get_field(field), field)

	def test_sales_executive_cannot_see_cost(self):
		levels = {(p.role, p.permlevel) for p in frappe.get_meta("NXG Quotation").permissions if p.read}
		self.assertIn(("Sales Executive", 0), levels)
		self.assertNotIn(("Sales Executive", 1), levels)
		self.assertIn(("Sales Manager", 1), levels)

	def test_lead_hook_registered(self):
		hooks = frappe.get_hooks("doc_events")
		self.assertIn("thinknxg_aluworks.prospecting.service.lead_saved", hooks.get("Lead", {}).get("on_update", []))

	def test_daily_expiry_job_registered(self):
		hooks = frappe.get_hooks("scheduler_events")
		self.assertIn("thinknxg_aluworks.quotation.expiry.expire_quotations", hooks.get("daily", []))

	def test_opening_item_is_created_on_demand(self):
		from thinknxg_aluworks.quotation.service import ensure_opening_item

		self.assertEqual(ensure_opening_item(), "NXG-OPENING")
		self.assertEqual(frappe.db.get_value("Item", "NXG-OPENING", "is_stock_item"), 0)
