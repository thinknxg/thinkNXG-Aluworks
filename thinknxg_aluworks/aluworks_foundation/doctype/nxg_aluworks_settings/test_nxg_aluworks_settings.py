# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGAluworksSettings(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_defaults_and_negative_kerf(self):
		settings = frappe.get_doc("NXG Aluworks Settings")
		self.assertEqual(settings.display_length_unit, "mm")
		settings.default_kerf_mm = -1
		self.assertRaises(frappe.ValidationError, settings.save)

	def test_wastage_lookup(self):
		settings = frappe.get_doc("NXG Aluworks Settings")
		self.assertEqual(settings.get_wastage_percent("Wood"), settings.default_wastage_wood)
