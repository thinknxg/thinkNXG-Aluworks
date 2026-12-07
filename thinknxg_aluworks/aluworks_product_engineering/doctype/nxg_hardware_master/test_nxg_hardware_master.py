# Copyright (c) 2026, Kreatao and contributors
# For license information, please see license.txt

import frappe
from frappe.tests import IntegrationTestCase


class TestNXGHardwareMaster(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_create_and_duplicate(self):
		values = {"doctype": "NXG Hardware Master", "hardware_code": "_TH-1", "hardware_type": "Handle"}
		doc = frappe.get_doc(values).insert()
		self.assertEqual(doc.unique_key, "_th-1|-")
		self.assertEqual(doc.usage_basis, "Per Sash")
		self.assertRaises(frappe.DuplicateEntryError, frappe.get_doc(values).insert)

	def test_cost_field_permlevel(self):
		self.assertEqual(frappe.get_meta("NXG Hardware Master").get_field("purchase_rate").permlevel, 1)
