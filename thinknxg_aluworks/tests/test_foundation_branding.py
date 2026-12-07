import frappe
from frappe.tests import IntegrationTestCase

from thinknxg_aluworks.setup import branding


class TestBranding(IntegrationTestCase):
	def test_is_stock(self):
		for value in (None, "", "  ", "Frappe", "ERPNext", "/assets/erpnext/images/erpnext-logo.svg", "Powered by Frappe"):
			self.assertTrue(branding.is_stock(value), value)
		for value in ("thinkNXG", "Acme Windows", branding.LOGO):
			self.assertFalse(branding.is_stock(value), value)

	def test_stock_names_are_replaced_and_it_is_idempotent(self):
		frappe.db.set_single_value("Website Settings", "app_name", "Frappe")
		frappe.db.set_single_value("System Settings", "app_name", "ERPNext")
		branding.apply()
		self.assertEqual(frappe.db.get_single_value("Website Settings", "app_name"), "thinkNXG")
		self.assertEqual(frappe.db.get_single_value("System Settings", "app_name"), "thinkNXG ERP")
		self.assertEqual(branding.apply(), [])

	def test_a_name_the_site_chose_is_kept(self):
		frappe.db.set_single_value("Website Settings", "app_name", "Acme Windows")
		branding.apply()
		self.assertEqual(frappe.db.get_single_value("Website Settings", "app_name"), "Acme Windows")

	def test_support_link_points_to_thinknxg(self):
		branding.apply()
		for row in frappe.get_all("Navbar Item", fields=["item_label", "route"]):
			self.assertNotIn("frappe", (row.item_label or "").lower())
			self.assertNotIn("frappe.io", (row.route or "").lower())
